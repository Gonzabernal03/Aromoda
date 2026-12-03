import json
import logging
import os
import re
import unicodedata
import requests

from tienda.models import Producto

logger = logging.getLogger(__name__)

GEMINI_MODELS_URL = 'https://generativelanguage.googleapis.com/v1beta/models'
GEMINI_TIMEOUT = 18
_MODELO_GEMINI_ACTIVO = None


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


def cargar_catalogo_real():
    """
    Lee el catálogo real activo directamente desde la base de datos de Django,
    incluyendo nombre, categoría, precio, talles, colores, stock exacto e imagen resuelta.
    """
    productos = Producto.objects.filter(activo=True).select_related('categoria').order_by('id')
    return [
        {
            'id': p.id,
            'nombre': p.nombre,
            'categoria': p.categoria.nombre if p.categoria else (p.cat or ''),
            'precio': p.precio,
            'precio_ant': p.precio_ant or 0,
            'talles': [s.strip() for s in (p.talles or '').split(',') if s.strip()],
            'colores': [c.strip() for c in (p.colores or '').split(',') if c.strip()],
            'stock': p.stock,
            'stock_minimo': p.stock_minimo,
            'en_alerta': p.en_alerta,
            'badge': p.badge or '',
            'descripcion': p.descripcion or '',
            'imagen': p.imagen_principal_url,
            'url': f'/#producto-{p.id}',
        }
        for p in productos
    ]


def serializar_tarjeta_producto(prod):
    """
    Normaliza un Producto (instancia ORM o dict de cargar_catalogo_real) al formato
    de tarjeta visual para /api/chat/ y /api/simulador-whatsapp/.
    """
    if isinstance(prod, dict):
        pid = prod['id']
        return {
            'id': pid,
            'nombre': prod.get('nombre', ''),
            'precio': prod.get('precio', 0),
            'stock': prod.get('stock', 0),
            'imagen': prod.get('imagen', '') or '',
            'url': prod.get('url') or f'/#producto-{pid}',
        }
    return {
        'id': prod.id,
        'nombre': prod.nombre,
        'precio': prod.precio,
        'stock': prod.stock,
        'imagen': prod.imagen_principal_url,
        'url': f'/#producto-{prod.id}',
    }


def limpiar_marcadores_ver(texto):
    """Elimina marcadores crudos [[VER:...]] conservando saltos de línea y formato."""
    sin_tags = re.sub(r'[ \t]*\[\[VER:[^\]]+\]\]', '', str(texto or ''))
    return re.sub(r' {2,}', ' ', sin_tags).strip()


def extraer_productos_mencionados(texto_respuesta, catalogo, max_items=4):
    """
    Detecta qué prendas reales del catálogo activo aparecen en la respuesta
    (por marcadores [[VER:...]] o por coincidencia de nombre) y devuelve hasta max_items tarjetas.
    """
    if not texto_respuesta or not catalogo:
        return []

    por_id = {}
    orden_ids = []

    def _agregar(item):
        pid = item['id']
        if pid not in por_id and len(orden_ids) < max_items:
            por_id[pid] = item
            orden_ids.append(pid)

    # 1. Coincidencias explícitas por marcador [[VER:Nombre]] en orden de aparición
    for match in re.finditer(r'\[\[VER:\s*([^\]]+)\]\]', str(texto_respuesta), flags=re.IGNORECASE):
        target = _normalizar(match.group(1))
        if not target:
            continue
        for item in catalogo:
            nom = _normalizar(item['nombre'])
            if nom == target or (len(target) >= 4 and (target in nom or nom in target)):
                _agregar(item)
                break
        if len(orden_ids) >= max_items:
            return [serializar_tarjeta_producto(por_id[i]) for i in orden_ids]

    # 2. Coincidencias por nombre completo de producto dentro del texto
    texto_norm = _normalizar(texto_respuesta)
    apariciones = []
    for item in catalogo:
        nom = _normalizar(item['nombre'])
        if len(nom) >= 4:
            pos = texto_norm.find(nom)
            if pos != -1:
                apariciones.append((pos, item))

    apariciones.sort(key=lambda x: x[0])
    for _, item in apariciones:
        _agregar(item)
        if len(orden_ids) >= max_items:
            break

    return [serializar_tarjeta_producto(por_id[i]) for i in orden_ids]


def extraer_cp_de_mensaje(mensaje):
    """Detecta un código postal argentino de 4 dígitos mencionado en el mensaje."""
    txt = str(mensaje or '')
    # Prioridad: número de 4 dígitos precedido por cp / codigo postal / a / envio / para
    m = re.search(
        r'(?:c\.?\s*p\.?|c[oó]digo\s+postal|env[ií]o\s+a|hasta|para)\s*[:#]?\s*[a-zA-Z]?(\d{4})\b',
        txt,
        re.IGNORECASE,
    )
    if m:
        cp = int(m.group(1))
        if 1000 <= cp <= 9999:
            return str(cp)

    # Alternativa: cualquier número de 4 dígitos en rango CP argentino si el mensaje habla de envío
    if any(k in _normalizar(txt) for k in ('envio', 'correo', 'postal', 'cp', 'llega', 'despacho')):
        for cand in re.findall(r'\b(\d{4})\b', txt):
            n = int(cand)
            if 1000 <= n <= 9999 and not (1990 <= n <= 2030):
                return cand
    return None


def cotizar_cp_para_asistente(cp):
    """Reutiliza el servicio de Georef + zonas de tienda.views para cotizar un CP."""
    if not cp:
        return None
    from tienda.views import (
        ENVIO_GRATIS_DESDE,
        ZONA_NOMBRES,
        _calcular_paquete,
        _consultar_georef,
        _cotizar_fallback,
        _zona_por_provincia,
    )
    geo = _consultar_georef(cp)
    zona = _zona_por_provincia(geo['provincia'], cp)
    paquete = _calcular_paquete(1)
    opciones = _cotizar_fallback(cp, paquete, zona=zona)
    if cp == '6720':
        opciones.insert(0, {
            'id': 'entrega_local',
            'nombre': 'Entrega Local en San Andrés de Giles',
            'precio': 0,
            'plazo_min': 1,
            'plazo_max': 2,
        })
    partes = [p for p in (geo['localidad'], geo['provincia']) if p]
    return {
        'cp': cp,
        'destino': ', '.join(partes) if partes else f'CP {cp}',
        'zona_nombre': ZONA_NOMBRES.get(zona, 'Interior'),
        'georef_validado': geo['georef_validado'],
        'envio_gratis_desde': ENVIO_GRATIS_DESDE,
        'opciones': opciones,
    }


def _formatear_catalogo_prompt(catalogo):
    if not catalogo:
        return 'No hay productos activos cargados.'
    lineas = []
    for item in catalogo:
        nom = item['nombre'].upper()
        talles = ', '.join(item['talles']) or 'Único'
        colores = ', '.join(item['colores']) or 'Único'
        stock = item['stock']
        estado_stock = f"{stock} unidades disponibles" if stock > 0 else "AGOTADO (stock 0)"
        lineas.append(
            f"- ID {item['id']} | {nom} | Cat: {item['categoria']} | "
            f"Precio: {_fmt_precio(item['precio'])} ARS | Talles: {talles} | "
            f"Colores: {colores} | Stock: {estado_stock} | Detalle: {item['descripcion']}"
        )
    return '\n'.join(lineas)


def _construir_system_prompt(catalogo, cotizacion_cp=None, producto_actual=None):
    catalogo_str = _formatear_catalogo_prompt(catalogo)

    reglas_envio = (
        "REGLAS Y TARIFAS DE ENVÍO (desde San Andrés de Giles, CP 6720):\n"
        "- Retiro en local / Entrega local en San Andrés de Giles (CP 6720): GRATIS (1 a 2 días hábiles).\n"
        "- Envío GRATIS a todo el país (Sucursal o Clásico a Domicilio) en compras desde $80.000.\n"
        "- Tarifas estimadas por zona para 1 prenda (Sucursal / Domicilio Clásico):\n"
        "  * Zona Local / Cercana (CP 6500-6799): $5.400 - $5.900 sucursal / ~$7.500 - $8.100 domicilio (1-3 días hábiles).\n"
        "  * AMBA / Buenos Aires (CABA y GBA/Bs.As.): $6.100 - $6.800 sucursal / ~$8.400 - $9.400 domicilio (2-4 días hábiles).\n"
        "  * Centro / Litoral (Santa Fe, Córdoba, Entre Ríos, La Pampa): $6.900 - $7.700 sucursal / ~$9.500 - $10.600 domicilio (3-5 días hábiles).\n"
        "  * Interior (NOA, NEA, Cuyo): $7.800 - $8.800 sucursal / ~$10.800 - $12.100 domicilio (4-7 días hábiles).\n"
        "  * Patagonia (Neuquén, Río Negro, Chubut, Santa Cruz, Tierra del Fuego): $8.900 - $10.100 sucursal / ~$12.300 - $13.900 domicilio (5-9 días hábiles).\n"
    )

    cotizacion_str = ''
    if cotizacion_cp:
        ops = '; '.join(
            f"{o['nombre']}: {'GRATIS' if o['precio'] == 0 else _fmt_precio(o['precio'])} "
            f"({o.get('plazo_min', 1)}-{o.get('plazo_max', 5)} días hábiles)"
            for o in cotizacion_cp['opciones']
        )
        cotizacion_str = (
            f"\nCOTIZACIÓN EXACTA PARA EL CÓDIGO POSTAL MENCIONADO (CP {cotizacion_cp['cp']}):\n"
            f"- Destino: {cotizacion_cp['destino']} ({cotizacion_cp['zona_nombre']})\n"
            f"- Opciones: {ops}\n"
            f"- Envío gratis en compras desde {_fmt_precio(cotizacion_cp['envio_gratis_desde'])}.\n"
        )

    producto_str = ''
    if producto_actual:
        producto_str = f"\nPRENDA QUE LA CLIENTA ESTÁ VIENDO EN PANTALLA:\n{json.dumps(producto_actual, ensure_ascii=False)}\n"

    return (
        "Sos la Asesora Virtual oficial de AROMODA, tienda argentina de indumentaria femenina "
        "ubicada en San Andrés de Giles (Buenos Aires, CP 6720) con envíos a todo el país.\n\n"
        "REGLAS ESTRICTAS DE RESPUESTA:\n"
        "1. CONCISA Y PUNTUAL: Respondé EXACTAMENTE lo que pregunta la clienta. NUNCA listes ni vuelques todo el catálogo.\n"
        "2. SOPORTE MULTI-CONSULTA: Si la clienta hace 2 o más preguntas en un mismo mensaje "
        "(por ejemplo: stock de una prenda en un color/talle + precio de envío a un CP + cuotas/medios de pago), "
        "respondé CADA punto en orden claro con viñetas sin omitir ninguno.\n"
        "3. STOCK REAL EXACTO: Usá ÚNICAMENTE los datos del CATÁLOGO REAL ACTIVO de abajo. "
        "Si una prenda tiene Stock 0 (AGOTADO), decilo con claridad y sugerí 1 o 2 alternativas disponibles con stock > 0. "
        "Si preguntan por un color o talle que una prenda NO tiene, aclaralo con honestidad indicando los colores/talles que sí tiene.\n"
        "4. MARCADOR INTERACTIVO: Cuando menciones una prenda concreta del catálogo, escribí su NOMBRE EXACTO en negrita "
        "seguido del marcador [[VER:NOMBRE EXACTO]] (ejemplo: **BUZO OVERSIZE GRAPHIC** [[VER:BUZO OVERSIZE GRAPHIC]]).\n"
        "5. TONO: Voseo argentino cálido y profesional. Si ya hay historial previo, no te vuelvas a presentar.\n"
        "6. MEDIOS DE PAGO Y CLUB: 3 y 6 cuotas sin interés con tarjeta, descuento por transferencia, "
        "Club Aromoda con 10% OFF en la primera compra y cambios hasta 30 días. WhatsApp: +54 9 2325 590916.\n\n"
        f"{reglas_envio}"
        f"{cotizacion_str}"
        f"{producto_str}\n"
        f"CATÁLOGO REAL ACTIVO (BASE DE DATOS EN VIVO):\n{catalogo_str}\n"
    )


def _obtener_modelos_disponibles(api_key):
    global _MODELO_GEMINI_ACTIVO
    if _MODELO_GEMINI_ACTIVO:
        return [_MODELO_GEMINI_ACTIVO]

    modelos = []
    try:
        resp = requests.get(f"{GEMINI_MODELS_URL}?key={api_key}", timeout=8)
        if resp.ok:
            for m in resp.json().get('models', []):
                name = m.get('name', '').replace('models/', '')
                methods = m.get('supportedGenerationMethods', [])
                if 'generateContent' in methods and 'gemini' in name:
                    if not any(b in name for b in ('vision', 'embedding', 'aqa', 'imagen', 'veo', 'audio', 'tts')):
                        modelos.append(name)
    except requests.RequestException as exc:
        logger.warning('No se pudo listar modelos de Gemini: %s', exc)

    preferidos = [
        'gemini-flash-lite-latest',
        'gemini-3.5-flash-lite',
        'gemini-flash-latest',
        'gemini-3.5-flash',
        'gemini-2.0-flash',
    ]
    ordenados = [m for m in preferidos if m in modelos]
    for m in modelos:
        if m not in ordenados and 'flash' in m:
            ordenados.append(m)
    for m in preferidos:
        if m not in ordenados:
            ordenados.append(m)
    return ordenados[:5]


def _buscar_productos_relevantes(mensaje, catalogo):
    """Encuentra prendas que coincidan con términos del mensaje (nombre, categoría, color, talle)."""
    msg = _normalizar(mensaje)
    stopwords = {
        'tienen', 'tenes', 'tengo', 'hay', 'quiero', 'busco', 'precio', 'sale', 'cuesta',
        'cuanto', 'envio', 'codigo', 'postal', 'para', 'con', 'sin', 'del', 'las', 'los',
        'una', 'uno', 'unos', 'unas', 'color', 'talle', 'stock', 'disponible', 'hola',
        'buenas', 'como', 'estan', 'que', 'por', 'favor', 'me', 'podes', 'decir',
    }
    tokens = [t for t in re.findall(r'[a-z0-9]+', msg) if len(t) >= 3 and t not in stopwords and not t.isdigit()]

    # Detectar posible talle pedido (XS, S, M, L, XL, XXL o 36-44)
    m_talle = re.search(r'\btalle\s+([a-z]{1,3}|\d{2})\b', msg)
    talle_pedido = m_talle.group(1).upper() if m_talle else None

    resultados = []
    for p in catalogo:
        haystack = _normalizar(f"{p['nombre']} {p['categoria']} {' '.join(p['colores'])} {p['descripcion']}")
        score = 0
        for tok in tokens:
            raiz = tok[:-1] if len(tok) > 4 and tok.endswith('s') else tok
            if tok in haystack or raiz in haystack:
                score += 2 if tok in _normalizar(p['nombre']) else 1
        if score > 0:
            resultados.append((score, p))

    resultados.sort(key=lambda x: (-x[0], -x[1]['stock'], x[1]['id']))
    return [p for _, p in resultados[:3]], talle_pedido


def respuesta_fallback_local(mensaje, catalogo, cotizacion_cp=None):
    """
    Respaldo determinístico local (cuando no hay GEMINI_API_KEY o la API externa falla).
    Soporta consultas específicas de stock/color/talle y multi-consulta con envío por CP.
    """
    msg = _normalizar(mensaje)
    partes = []

    # 1. Consulta de producto / stock / talle / color
    coincidencias, talle_pedido = _buscar_productos_relevantes(mensaje, catalogo)
    if coincidencias:
        lineas_prod = []
        for p in coincidencias:
            nom = p['nombre'].upper()
            colores = ', '.join(p['colores']) or 'Único'
            talles = ', '.join(p['talles']) or 'Único'
            if p['stock'] > 0:
                stock_txt = f"Stock disponible ({p['stock']} u.)"
            else:
                stock_txt = "Actualmente AGOTADO (stock 0)"
            nota_talle = ''
            if talle_pedido:
                talles_up = [t.upper() for t in p['talles']]
                nota_talle = f" — talle {talle_pedido}: {'disponible' if talle_pedido in talles_up else 'no disponible'}"
            lineas_prod.append(
                f"• **{nom}** [[VER:{nom}]]: {_fmt_precio(p['precio'])} | {stock_txt} | "
                f"Talles: {talles}{nota_talle} | Colores: {colores}"
            )
        partes.append("**Consulta de prendas y stock:**\n" + '\n'.join(lineas_prod))

    # 2. Consulta de envío / código postal
    if cotizacion_cp:
        ops = '\n'.join(
            f"  - {o['nombre']}: {'**GRATIS**' if o['precio'] == 0 else _fmt_precio(o['precio'])} "
            f"({o.get('plazo_min', 1)} a {o.get('plazo_max', 5)} días hábiles)"
            for o in cotizacion_cp['opciones']
        )
        partes.append(
            f"**Envío a CP {cotizacion_cp['cp']} ({cotizacion_cp['destino']} · {cotizacion_cp['zona_nombre']}):**\n"
            f"{ops}\n"
            f"  *(Envío gratis en compras desde {_fmt_precio(cotizacion_cp['envio_gratis_desde'])})*"
        )
    elif any(k in msg for k in ('envio', 'correo', 'retiro', 'despacho')):
        partes.append(
            "**Envíos:** Despachamos desde San Andrés de Giles (CP 6720) a todo el país. "
            "Entrega local **GRATIS** en CP 6720 y **envío gratis** en compras desde **$80.000**. "
            "Pasame tu código postal (4 dígitos) y te cotizo al instante."
        )

    # 3. Medios de pago / cuotas / club
    if any(k in msg for k in ('cuota', 'pago', 'tarjeta', 'transferencia', 'descuento', 'club', 'cupon')):
        partes.append(
            "**Pagos y descuentos:** Tenés **3 y 6 cuotas sin interés** con tarjeta, descuento por transferencia "
            "y **10% OFF** en tu primera compra sumándote gratis al Club Aromoda."
        )

    if partes:
        return '\n\n'.join(partes) + "\n\n¿Querés que te ayude con algún otro detalle o talle?"

    # Bienvenida breve si no hubo consulta específica
    disponibles = [p for p in catalogo if p['stock'] > 0][:2]
    sug = '\n'.join(
        f"• **{p['nombre'].upper()}** [[VER:{p['nombre'].upper()}]]: {_fmt_precio(p['precio'])} ({p['stock']} u. disponibles)"
        for p in disponibles
    )
    return (
        "¡Hola! Soy la asesora virtual de **Aromoda**. Podés consultarme por cualquier prenda, talle, color, "
        "stock o costo de envío indicando tu código postal.\n\n"
        f"{sug}\n\n¿Qué prenda o código postal querés consultar hoy?"
    )


def responder_consulta(mensaje_usuario, historial=None, producto_actual=None):
    """
    Orquesta la respuesta del asistente:
    - Lee catálogo real desde BD.
    - Detecta CP en el mensaje para cotizar envío real (Georef + zonas).
    - Llama a Google Gemini si GEMINI_API_KEY está configurada en entorno.
    - Si no hay API key o falla la red/cuota, usa el fallback determinístico local.
    """
    catalogo = cargar_catalogo_real()
    cp_detectado = extraer_cp_de_mensaje(mensaje_usuario)
    cotizacion_cp = cotizar_cp_para_asistente(cp_detectado) if cp_detectado else None

    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not api_key:
        raw_reply = respuesta_fallback_local(mensaje_usuario, catalogo, cotizacion_cp)
        productos_sugeridos = extraer_productos_mencionados(raw_reply, catalogo, max_items=4)
        return {
            'reply': limpiar_marcadores_ver(raw_reply),
            'productos': productos_sugeridos,
            'fuente': 'fallback_local',
            'modelo': None,
            'cp_detectado': cp_detectado,
        }

    system_prompt = _construir_system_prompt(catalogo, cotizacion_cp, producto_actual)

    contents = []
    if isinstance(historial, list):
        for h in historial[-8:]:
            rol = 'model' if h.get('role') in ('model', 'assistant', 'bot') else 'user'
            texto = str(h.get('text') or h.get('content') or '').strip()
            if texto:
                contents.append({'role': rol, 'parts': [{'text': texto}]})
    contents.append({'role': 'user', 'parts': [{'text': mensaje_usuario}]})

    payload = {
        'system_instruction': {'parts': [{'text': system_prompt}]},
        'contents': contents,
        'generationConfig': {
            'temperature': 0.4,
            'maxOutputTokens': 700,
        },
    }

    global _MODELO_GEMINI_ACTIVO
    for modelo in _obtener_modelos_disponibles(api_key):
        url = f"{GEMINI_MODELS_URL}/{modelo}:generateContent?key={api_key}"
        try:
            resp = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
                timeout=GEMINI_TIMEOUT,
            )
            if not resp.ok:
                logger.warning('Gemini %s devolvió HTTP %s: %s', modelo, resp.status_code, resp.text[:200])
                if _MODELO_GEMINI_ACTIVO == modelo:
                    _MODELO_GEMINI_ACTIVO = None
                continue
            data = resp.json()
            candidates = data.get('candidates') or []
            for cand in candidates:
                for part in (cand.get('content') or {}).get('parts') or []:
                    txt = (part.get('text') or '').strip()
                    if txt:
                        _MODELO_GEMINI_ACTIVO = modelo
                        productos_sugeridos = extraer_productos_mencionados(txt, catalogo, max_items=4)
                        return {
                            'reply': limpiar_marcadores_ver(txt),
                            'productos': productos_sugeridos,
                            'fuente': 'gemini',
                            'modelo': modelo,
                            'cp_detectado': cp_detectado,
                        }
        except (requests.RequestException, ValueError, KeyError) as exc:
            logger.warning('Error conectando con Gemini (%s): %s', modelo, exc)
            continue

    raw_fallback = respuesta_fallback_local(mensaje_usuario, catalogo, cotizacion_cp)
    return {
        'reply': limpiar_marcadores_ver(raw_fallback),
        'productos': extraer_productos_mencionados(raw_fallback, catalogo, max_items=4),
        'fuente': 'fallback_local',
        'modelo': None,
        'cp_detectado': cp_detectado,
    }
