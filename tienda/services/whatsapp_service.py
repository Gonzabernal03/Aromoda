import re
import unicodedata
from datetime import datetime

from tienda.models import Pedido, Producto
from tienda.services.ai_service import (
    cotizar_cp_para_asistente,
    extraer_cp_de_mensaje,
    responder_consulta,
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

    # 1. Formato oficial Meta WhatsApp Cloud API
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

    # 2. Formato simplificado para pruebas / integraciones directas
    telefono = str(payload.get('from') or payload.get('telefono') or '5492325000000').strip()
    texto = str(payload.get('message') or payload.get('text') or payload.get('body') or '').strip()
    return telefono, texto


def _consultar_producto_bd(termino, talle=None):
    """Busca productos activos en BD y formatea respuesta concisa para WhatsApp."""
    productos = list(Producto.objects.filter(activo=True).select_related('categoria').order_by('id'))
    norm_term = _normalizar(termino)
    tokens = [t for t in re.findall(r'[a-z0-9]+', norm_term) if len(t) >= 2]

    coincidencias = []
    for p in productos:
        cat_nom = p.categoria.nombre if p.categoria else (p.cat or '')
        haystack = _normalizar(f"{p.nombre} {cat_nom} {p.colores} {p.descripcion}")
        score = 0
        for tok in tokens:
            raiz = tok[:-1] if len(tok) > 4 and tok.endswith('s') else tok
            if tok in haystack or raiz in haystack:
                score += 2 if tok in _normalizar(p.nombre) else 1
        if score > 0:
            coincidencias.append((score, p))

    coincidencias.sort(key=lambda x: (-x[0], -x[1].stock, x[1].id))
    top = [p for _, p in coincidencias[:4]]

    if not top:
        return (
            f"No encontré prendas que coincidan con *\"{termino}\"* en el catálogo activo.\n"
            "Probá con: *CONSULTA REMERA M*, *CONSULTA BUZO*, *CONSULTA SHORT* o *MENU*."
        )

    talle_up = talle.upper() if talle else None
    lineas = [f"*Resultados de stock en AROMODA ({termino.upper()}{f' · Talle {talle_up}' if talle_up else ''}):*"]
    for p in top:
        talles_list = [s.strip().upper() for s in (p.talles or '').split(',') if s.strip()]
        estado_stock = f"{p.stock} u. disponibles" if p.stock > 0 else "AGOTADO"
        nota_talle = ''
        if talle_up:
            nota_talle = f" | Talle {talle_up}: {'SÍ' if talle_up in talles_list else 'NO'}"
        lineas.append(
            f"• *{p.nombre}* — {_fmt_precio(p.precio)} | Stock: {estado_stock}{nota_talle}\n"
            f"  Talles: {p.talles} · Colores: {p.colores}"
        )
    lineas.append("\n¿Querés cotizar el envío? Escribí *ENVIO <CP>* (ej: *ENVIO 6720*).")
    return '\n'.join(lineas)


def _consultar_pedido_bd(pedido_id):
    """Consulta el estado real de un pedido por ID en la base de datos."""
    pedido = Pedido.objects.select_related('cliente').filter(pk=pedido_id).first()
    if not pedido:
        return (
            f"No encontramos el *Pedido #{pedido_id}*.\n"
            "Verificá el número de comprobante o escribí *MENU* para ver otras opciones."
        )
    resumen = pedido.resumen_items() or 'Sin detalle de prendas'
    fecha = pedido.fecha_pedido.strftime('%d/%m/%Y %H:%M')
    return (
        f"*Estado de Pedido #{pedido.pk}*\n"
        f"• Estado: *{pedido.estado}*\n"
        f"• Fecha: {fecha}\n"
        f"• Prendas: {resumen}\n"
        f"• Total: *{_fmt_precio(pedido.total)}*"
        + (f" (Cupón: {pedido.cupon_codigo})" if pedido.cupon_codigo else '')
        + (f"\n• Envío: {pedido.metodo_envio}" if pedido.metodo_envio else '')
    )


def procesar_mensaje_whatsapp(texto, telefono=''):
    """
    Procesa un mensaje entrante de WhatsApp (webhook real o simulador web):
    - MENU / AYUDA
    - CONSULTA <prenda> [talle] / STOCK <prenda> / PRECIO <prenda>
    - PEDIDO #<id> / ESTADO <id>
    - ENVIO <cp>
    - Consulta libre -> delega en ai_service (Gemini + fallback determinístico).
    """
    msg = str(texto or '').strip()
    norm = _normalizar(msg)
    ts = datetime.now().strftime('%H:%M')

    if not msg:
        return {
            'intent': 'vacio',
            'telefono': telefono,
            'timestamp': ts,
            'reply': 'Hola! Escribí *MENU* para ver los comandos disponibles o haceme tu consulta.',
        }

    # 1. Menú de ayuda
    if norm in ('menu', 'ayuda', 'help', 'hola', 'buenas', 'info'):
        return {
            'intent': 'menu',
            'telefono': telefono,
            'timestamp': ts,
            'reply': (
                "¡Hola! Bienvenida al canal automático de *AROMODA* ✨\n"
                "Podés usar estos comandos rápidos o escribirme tu consulta libre:\n\n"
                "• *CONSULTA REMERA M* — Ver precio y stock por prenda y talle\n"
                "• *STOCK BUZO* — Consultar stock real en base de datos\n"
                "• *ENVIO 6720* — Cotizar envío con validación Georef\n"
                "• *PEDIDO #1* — Consultar el estado de tu pedido\n"
                "• O preguntame lo que necesites (ej: _\"¿Tienen buzo oversize negro talle M y envío a 8400?\"_)"
            ),
        }

    # 2. Estado de pedido: "PEDIDO #1", "PEDIDO 1", "ESTADO 1"
    m_ped = re.match(r'^(?:pedido|estado(?:\s+de\s+pedido)?)\s*#?\s*(\d+)\b', norm)
    if m_ped:
        return {
            'intent': 'estado_pedido',
            'telefono': telefono,
            'timestamp': ts,
            'reply': _consultar_pedido_bd(int(m_ped.group(1))),
        }

    # 3. Comando explícito de envío: "ENVIO 6720"
    m_env = re.match(r'^(?:envio|cotizar|cp)\s*#?\s*[a-z]?(\d{4})\b', norm)
    if m_env:
        cot = cotizar_cp_para_asistente(m_env.group(1))
        if cot:
            ops = '\n'.join(
                f"• {o['nombre']}: *{'GRATIS' if o['precio'] == 0 else _fmt_precio(o['precio'])}* "
                f"({o.get('plazo_min', 1)}-{o.get('plazo_max', 5)} días hábiles)"
                for o in cot['opciones']
            )
            badge = ' (Georef ✓)' if cot['georef_validado'] else ''
            return {
                'intent': 'cotizar_envio',
                'telefono': telefono,
                'timestamp': ts,
                'reply': (
                    f"*Cotización de envío — CP {cot['cp']}*\n"
                    f"Destino: *{cot['destino']}* · {cot['zona_nombre']}{badge}\n\n"
                    f"{ops}\n\n"
                    f"_Envío gratis en compras desde {_fmt_precio(cot['envio_gratis_desde'])}._"
                ),
            }

    # 4. Comando explícito de consulta de producto/stock: "CONSULTA REMERA M", "STOCK BUZO", "PRECIO SHORT"
    m_cons = re.match(r'^(?:consulta|stock|precio)\s+(.+)$', norm)
    if m_cons:
        resto = m_cons.group(1).strip()
        # Si el último token es un talle válido (XS, S, M, L, XL, XXL o 36-44), separarlo
        partes = resto.split()
        talle = None
        if len(partes) >= 2 and re.match(r'^(?:xs|s|m|l|xl|xxl|36|38|40|42|44)$', partes[-1]):
            talle = partes.pop()
        termino = ' '.join(partes)
        return {
            'intent': 'consulta_producto',
            'telefono': telefono,
            'timestamp': ts,
            'reply': _consultar_producto_bd(termino, talle=talle),
        }

    # 5. Consulta libre -> reutiliza ai_service (Gemini + fallback determinístico)
    res_ia = responder_consulta(msg)
    return {
        'intent': f"consulta_libre_{res_ia.get('fuente', 'ia')}",
        'telefono': telefono,
        'timestamp': ts,
        'reply': _limpiar_para_whatsapp(res_ia.get('reply', '')),
    }
