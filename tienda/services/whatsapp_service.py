import re
import unicodedata
from datetime import datetime

from tienda.models import Pedido, Producto
from tienda.services.ai_service import (
    cotizar_cp_para_asistente,
    responder_consulta,
    serializar_tarjeta_producto,
)


def _normalizar(texto):
    txt = str(texto or '').lower().strip()
    return ''.join(
        ch for ch in unicodedata.normalize('NFD', txt)
        if unicodedata.category(ch) != 'Mn'
    )


def _fmt_precio(valor):
    try:
        return f"${int(round(float(valor))):,}".replace(',', '.')
    except (TypeError, ValueError):
        return f"${valor}"


def _limpiar_para_whatsapp(texto):
    """Adapta marcadores web [[VER:...]] y markdown doble a formato nativo de WhatsApp."""
    limpio = re.sub(r'\s*\[\[VER:[^\]]+\]\]', '', str(texto or ''))
    limpio = re.sub(r'\*\*([^*]+)\*\*', r'*\1*', limpio)
    return limpio.strip()


def extraer_mensaje_meta(payload):
    """
    Extrae (telefono, texto) tanto desde el formato oficial de Meta Cloud API
    (entry -> changes -> value -> messages) como desde un JSON simple {from, message}.
    """
    if not isinstance(payload, dict):
        return '', ''

    entries = payload.get('entry')
    if isinstance(entries, list) and entries:
        for entry in entries:
            for change in (entry.get('changes') or []):
                value = change.get('value') or {}
                messages = value.get('messages') or []
                for msg in messages:
                    telefono = str(msg.get('from') or '').strip()
                    msg_type = msg.get('type', 'text')
                    if msg_type == 'text':
                        texto = str((msg.get('text') or {}).get('body') or '').strip()
                        return telefono, texto
                    if msg_type == 'interactive':
                        inter = msg.get('interactive') or {}
                        btn = inter.get('button_reply') or inter.get('list_reply') or {}
                        texto = str(btn.get('title') or btn.get('id') or '').strip()
                        return telefono, texto

    telefono = str(payload.get('from') or payload.get('telefono') or '5492325000000').strip()
    texto = str(payload.get('message') or payload.get('text') or payload.get('body') or '').strip()
    return telefono, texto


def _consultar_producto_bd(termino, talle=None):
    """Busca productos activos y formatea una respuesta clara y comercial para WhatsApp."""
    productos = list(Producto.objects.filter(activo=True).select_related('categoria').order_by('id'))
    norm_term = _normalizar(termino)
    stopwords = {'de', 'del', 'la', 'las', 'el', 'los', 'en', 'con', 'disponible', 'disponibles', 'stock', 'talle'}
    tokens = [t for t in re.findall(r'[a-z0-9]+', norm_term) if len(t) >= 2 and t not in stopwords]

    coincidencias = []
    for p in productos:
        nom_norm = _normalizar(p.nombre)
        cat_norm = _normalizar(p.categoria.nombre if p.categoria else (p.cat or ''))
        haystack = _normalizar(f"{p.nombre} {cat_norm} {p.colores} {p.descripcion}")
        score = 0
        for tok in tokens:
            raiz = tok[:-1] if len(tok) > 4 and tok.endswith('s') else tok
            if tok in nom_norm or raiz in nom_norm:
                score += 4
            elif tok in cat_norm or raiz in cat_norm:
                score += 3
            elif tok in haystack or raiz in haystack:
                score += 1
        if score > 0:
            coincidencias.append((score, p))

    coincidencias.sort(key=lambda x: (-x[0], -x[1].stock, x[1].id))
    top = [p for _, p in coincidencias[:4]]

    if not top:
        return (
            f"Por el momento no encontré prendas que coincidan con *\"{termino}\"*.\n"
            "Podés consultarme por remeras, musculosas, buzos, pantalones o shorts.",
            [],
        )

    talle_up = talle.upper() if talle else None
    etiqueta = ' '.join(tokens).upper() or termino.upper()
    lineas = [f"*Opciones disponibles en AROMODA ({etiqueta}{f' · Talle {talle_up}' if talle_up else ''}):*"]
    for p in top:
        talles_list = [s.strip().upper() for s in (p.talles or '').split(',') if s.strip()]
        estado_stock = f"{p.stock} u. disponibles" if p.stock > 0 else "Sin stock"
        nota_talle = ''
        if talle_up:
            nota_talle = f" | Talle {talle_up}: {'SÍ' if talle_up in talles_list else 'NO'}"
        lineas.append(
            f"• *{p.nombre}* — {_fmt_precio(p.precio)} | Stock: {estado_stock}{nota_talle}\n"
            f"  Talles: {p.talles} · Colores: {p.colores}"
        )
    lineas.append("\nSi querés calcular el envío, indicame tu código postal (por ejemplo: *CP 6720*).")
    tarjetas = [serializar_tarjeta_producto(p) for p in top]
    return '\n'.join(lineas), tarjetas


def _consultar_pedido_bd(pedido_id):
    """Consulta el estado real de un pedido por número de comprobante."""
    pedido = Pedido.objects.select_related('cliente').filter(pk=pedido_id).first()
    if not pedido:
        return (
            f"No encontramos un pedido registrado con el número *#{pedido_id}*.\n"
            "Verificá el número de tu comprobante o escribinos tu consulta para ayudarte."
        )
    resumen = pedido.resumen_items() or 'Sin detalle de prendas'
    fecha = pedido.fecha_pedido.strftime('%d/%m/%Y %H:%M')
    return (
        f"*Estado de tu Pedido #{pedido.pk}*\n"
        f"• Estado: *{pedido.estado}*\n"
        f"• Fecha: {fecha}\n"
        f"• Prendas: {resumen}\n"
        f"• Total: *{_fmt_precio(pedido.total)}*"
        + (f" (Beneficio: {pedido.cupon_codigo})" if pedido.cupon_codigo else '')
        + (f"\n• Entrega: {pedido.metodo_envio}" if pedido.metodo_envio else '')
    )


def procesar_mensaje_whatsapp(texto, telefono=''):
    """
    Procesa un mensaje entrante de WhatsApp:
    - Opciones de ayuda / saludo inicial
    - Consulta de productos, talles y stock (comandos o frases naturales)
    - Estado de pedido (#ID)
    - Cotización de envío por código postal
    - Consulta libre / multi-consulta -> delega en ai_service.
    """
    msg = str(texto or '').strip()
    norm = _normalizar(msg)
    norm_clean = re.sub(r'[¿?¡!.,;:]+', '', norm).strip()
    ts = datetime.now().strftime('%H:%M')

    if not msg:
        return {
            'intent': 'vacio',
            'telefono': telefono,
            'timestamp': ts,
            'reply': '¡Hola! Escribime qué prenda, talle o envío querés consultar y te ayudo enseguida.',
            'productos': [],
        }

    # 1. Menú / Opciones de ayuda
    if norm_clean in (
        'menu', 'ayuda', 'help', 'hola', 'buenas', 'info',
        'ver opciones de ayuda', 'opciones de ayuda',
    ):
        return {
            'intent': 'menu',
            'telefono': telefono,
            'timestamp': ts,
            'reply': (
                "¡Hola! Qué lindo recibirte en *AROMODA* ✨\n"
                "Puedo ayudarte al instante con cualquiera de estas consultas:\n\n"
                "• *Prendas y talles* — ej: _\"¿Tienen remeras en talle M?\"_\n"
                "• *Disponibilidad* — ej: _\"Stock de buzos disponibles\"_\n"
                "• *Costo de envío* — ej: _\"Costo de envío a CP 6720\"_\n"
                "• *Seguimiento de compra* — ej: _\"Consultar estado del pedido #1\"_\n"
                "• *Asesoría combinada* — ej: _\"¿Tienen buzo oversize y cuánto sale el envío a Bariloche?\"_"
            ),
            'productos': [],
        }

    # 2. Estado de pedido: "PEDIDO #1", "Consultar estado del pedido #1", etc.
    m_ped = re.match(
        r'^(?:consultar\s+)?(?:el\s+)?(?:estado\s+de[l]?\s+pedido|pedido|estado)\s*#?\s*(\d+)\b',
        norm_clean,
    )
    if m_ped:
        return {
            'intent': 'estado_pedido',
            'telefono': telefono,
            'timestamp': ts,
            'reply': _consultar_pedido_bd(int(m_ped.group(1))),
            'productos': [],
        }

    # 3. Cotización directa de envío por CP: "ENVIO 6720", "Costo de envío a CP 6720"
    m_env = re.match(
        r'^(?:costo\s+de\s+envio(?:\s+a)?|envio(?:\s+a)?|cotizar(?:\s+envio)?(?:\s+a)?|cp)\s*(?:cp\s*)?#?\s*[a-z]?(\d{4})$',
        norm_clean,
    )
    if m_env:
        cot = cotizar_cp_para_asistente(m_env.group(1))
        if cot:
            ops = '\n'.join(
                f"• {o['nombre']}: *{'GRATIS' if o['precio'] == 0 else _fmt_precio(o['precio'])}* "
                f"({o.get('plazo_min', 1)} a {o.get('plazo_max', 5)} días hábiles)"
                for o in cot['opciones']
            )
            return {
                'intent': 'cotizar_envio',
                'telefono': telefono,
                'timestamp': ts,
                'reply': (
                    f"*Opciones de envío a CP {cot['cp']}*\n"
                    f"Destino: *{cot['destino']}* ({cot['zona_nombre']})\n\n"
                    f"{ops}\n\n"
                    f"_Recordá que tenés envío gratis en compras superiores a {_fmt_precio(cot['envio_gratis_desde'])}._"
                ),
                'productos': [],
            }

    # 4. Consulta directa de producto/stock ("CONSULTA REMERA M", "Stock de buzos disponibles", "¿Tienen remeras en talle M?")
    m_cons = re.match(r'^(?:consulta|stock|precio)\s+(.+)$', norm_clean)
    if not m_cons and ' y ' not in norm_clean and 'envio' not in norm_clean:
        m_cons = re.match(r'^(?:tienen|hay|tenes|busco)\s+(.+)$', norm_clean)

    if m_cons:
        resto = m_cons.group(1).strip()
        m_talle_frase = re.search(r'\b(?:en\s+)?talle\s+(xs|s|m|l|xl|xxl|36|38|40|42|44)\b', resto)
        talle = None
        if m_talle_frase:
            talle = m_talle_frase.group(1)
            resto = (resto[:m_talle_frase.start()] + ' ' + resto[m_talle_frase.end():]).strip()
        else:
            partes = resto.split()
            if len(partes) >= 2 and re.match(r'^(?:xs|s|m|l|xl|xxl|36|38|40|42|44)$', partes[-1]):
                talle = partes.pop()
                resto = ' '.join(partes)

        reply_txt, tarjetas = _consultar_producto_bd(resto, talle=talle)
        return {
            'intent': 'consulta_producto',
            'telefono': telefono,
            'timestamp': ts,
            'reply': reply_txt,
            'productos': tarjetas[:4],
        }

    # 5. Consulta libre o combinada -> reutiliza ai_service
    res_ia = responder_consulta(msg)
    return {
        'intent': f"consulta_libre_{res_ia.get('fuente', 'ia')}",
        'telefono': telefono,
        'timestamp': ts,
        'reply': _limpiar_para_whatsapp(res_ia.get('reply', '')),
        'productos': (res_ia.get('productos') or [])[:4],
    }


procesar_mensaje = procesar_mensaje_whatsapp
