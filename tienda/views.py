import csv
import io
import json
import os
import math
import base64
import logging
import urllib.request
import urllib.error
import ssl
import re
import requests
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import F
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import (
    Producto, Categoria, SuscripcionNewsletter, PerfilCliente, Pedido, ItemPedido, Cupon, calcular_edad
)


@ensure_csrf_cookie
def index_view(request):
    if hasattr(Categoria, 'activo'):
        categorias = Categoria.objects.filter(activo=True)
    else:
        categorias = Categoria.objects.all()
    return render(request, 'index.html', {'categorias': categorias})


def consejos_cuidado_view(request):
    return render(request, 'consejos-cuidado.html')


def guia_talle_view(request):
    return render(request, 'guia-talle.html')


def nuestra_historia_view(request):
    return render(request, 'nuestra-historia.html')


def politicas_devolucion_view(request):
    return render(request, 'politicas-devolucion.html')


def sobre_nosotros_view(request):
    return render(request, 'sobre-nosotros.html')


def api_categorias(request):
    """
    Retorna las categorías en formato JSON para consumo dinámico.
    """
    if hasattr(Categoria, 'activo'):
        categorias = Categoria.objects.filter(activo=True)
    else:
        categorias = Categoria.objects.all()
    data = [
        {
            'id': c.id,
            'nombre': c.nombre,
            'slug': c.slug,
        }
        for c in categorias
    ]
    return JsonResponse(data, safe=False)


def api_productos(request):
    """
    Retorna la lista de productos en formato JSON idéntico a la API externa
    para que el frontend funcione directamente con la base de datos de Django.
    """
    categoria_filtro = request.GET.get('cat', None)
    search_filtro = request.GET.get('q', None)

    productos = Producto.objects.filter(activo=True).select_related('categoria')

    if categoria_filtro and categoria_filtro != 'all':
        from django.db.models import Q
        productos = productos.filter(
            Q(cat__iexact=categoria_filtro) |
            Q(categoria__slug__iexact=categoria_filtro) |
            Q(categoria__nombre__iexact=categoria_filtro)
        )

    if search_filtro:
        productos = productos.filter(nombre__icontains=search_filtro)

    data = [p.to_dict() for p in productos]
    return JsonResponse(data, safe=False)


def api_alertas_stock(request):
    """
    Devuelve los productos activos cuyo stock se encuentra en nivel crítico/agotado
    (<= 100% del stock_minimo) o preventivo (<= 125% del stock_minimo).
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    productos = Producto.objects.filter(activo=True).select_related('categoria').order_by('stock', 'id')
    criticos = []
    preventivos = []

    for p in productos:
        nivel = p.nivel_alerta_stock
        if nivel == 'ok':
            continue
        porcentaje = round((p.stock / p.stock_minimo) * 100, 1) if p.stock_minimo > 0 else 0.0
        item = {
            'id': p.id,
            'nombre': p.nombre,
            'categoria': p.categoria.nombre if p.categoria else (p.cat or ''),
            'stock': p.stock,
            'stock_minimo': p.stock_minimo,
            'en_alerta': p.en_alerta,
            'nivel': nivel,
            'porcentaje_minimo': porcentaje,
        }
        if nivel in ('agotado', 'critico'):
            criticos.append(item)
        else:
            preventivos.append(item)

    return JsonResponse({
        'total_alertas': len(criticos) + len(preventivos),
        'total_criticos': len(criticos),
        'total_preventivos': len(preventivos),
        'criticos': criticos,
        'preventivos': preventivos,
        'alertas': criticos + preventivos,
    })


def api_exportar_productos(request):
    """
    GET /api/exportar-productos/
    Exporta el catálogo de productos a CSV (UTF-8 con BOM) compatible con Excel.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    productos = Producto.objects.select_related('categoria').order_by('id')
    if request.GET.get('solo_activos', '').lower() in ('true', '1', 'yes'):
        productos = productos.filter(activo=True)

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=';')
    writer.writerow([
        'ID', 'Nombre', 'Categoría', 'Precio ($)', 'Precio Anterior ($)',
        'Stock', 'Stock Mínimo', 'Estado Stock', 'Vendidos',
        'Talles', 'Colores', 'Etiqueta', 'Activo',
    ])
    for p in productos:
        writer.writerow([
            p.id,
            p.nombre,
            p.categoria.nombre if p.categoria else (p.cat or ''),
            p.precio,
            p.precio_ant or 0,
            p.stock,
            p.stock_minimo,
            p.nivel_alerta_stock.upper(),
            p.vendidos,
            p.talles,
            p.colores,
            p.badge or '',
            'Sí' if p.activo else 'No',
        ])
    response = HttpResponse(
        buffer.getvalue().encode('utf-8-sig'),
        content_type='text/csv; charset=utf-8-sig',
    )
    response['Content-Disposition'] = 'attachment; filename="productos_aromoda.csv"'
    return response


def api_exportar_pedidos(request):
    """
    GET /api/exportar-pedidos/
    Exporta el historial de pedidos a CSV (UTF-8 con BOM) compatible con Excel.
    """
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    pedidos = Pedido.objects.select_related('cliente').order_by('-fecha_pedido')
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=';')
    writer.writerow([
        'Pedido', 'Fecha', 'Clienta', 'Email', 'Prendas',
        'Subtotal', 'Descuento', 'Cupón', 'Envío', 'Total',
        'Método de envío', 'CP envío', 'Estado',
    ])
    for ped in pedidos:
        writer.writerow([
            ped.pk,
            ped.fecha_pedido.strftime('%d/%m/%Y %H:%M'),
            ped.cliente.nombre_completo if ped.cliente else 'Invitada',
            ped.cliente.email if ped.cliente else '',
            ped.resumen_items(),
            ped.subtotal,
            ped.descuento_aplicado,
            ped.cupon_codigo,
            ped.costo_envio,
            ped.total,
            ped.metodo_envio,
            ped.codigo_postal_envio,
            ped.estado,
        ])
    response = HttpResponse(
        buffer.getvalue().encode('utf-8-sig'),
        content_type='text/csv; charset=utf-8-sig',
    )
    response['Content-Disposition'] = 'attachment; filename="pedidos_aromoda.csv"'
    return response


def api_newsletter(request):
    """
    Registra el email de un suscriptor en la base de datos PostgreSQL.
    """
    if request.method == 'POST':
        try:
            body = json.loads(request.body.decode('utf-8'))
            email = body.get('email', '').strip()
        except Exception:
            email = request.POST.get('email', '').strip()

        if email and '@' in email:
            sub, created = SuscripcionNewsletter.objects.get_or_create(email=email)
            return JsonResponse({'status': 'ok', 'message': '¡Gracias por suscribirte!'})
        return JsonResponse({'status': 'error', 'message': 'Email inválido'}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)


# ==========================================================
# COTIZACIÓN DE ENVÍOS - CORREO ARGENTINO (MiCorreo)
# ==========================================================
logger = logging.getLogger(__name__)

MICORREO_BASE_URL = 'https://api.correoargentino.com.ar/micorreo/v1'
GEOREF_LOCALIDADES_URL = 'https://apis.datos.gob.ar/georef/api/localidades'
GEOREF_PROVINCIAS_URL = 'https://apis.datos.gob.ar/georef/api/provincias'
GEOREF_TIMEOUT = 3.5
ENVIO_GRATIS_DESDE = 80000
PESO_POR_PRENDA_KG = 0.45
PESO_EMPAQUE_KG = 0.15

# Escalones de peso (kg máx.) -> tarifa base "a Sucursal" por zona (ARS, desde CP 6720)
ESCALONES_PESO = [0.5, 1, 2, 3, 5, 10, 15, 20, 25]
TARIFAS_SUCURSAL = {
    # zona: [precio por escalón...]
    1: [5400, 5900, 6700, 7500, 8800, 11500, 14200, 16900, 19600],      # Local/cercano (BA interior cercano)
    2: [6100, 6800, 7800, 8800, 10400, 13600, 16800, 20000, 23200],     # Buenos Aires / AMBA
    3: [6900, 7700, 8900, 10100, 12000, 15800, 19600, 23400, 27200],    # Litoral / Centro / La Pampa
    4: [7800, 8800, 10300, 11800, 14000, 18500, 23000, 27500, 32000],   # Cuyo / NOA / NEA
    5: [8900, 10100, 11900, 13700, 16300, 21500, 26700, 31900, 37100],  # Patagonia / extremos
}
FACTOR_DOMICILIO_CLASICO = 1.38
FACTOR_DOMICILIO_EXPRESO = 1.85

PLAZOS = {
    1: (1, 3), 2: (2, 4), 3: (3, 5), 4: (4, 7), 5: (5, 9),
}

ZONA_NOMBRES = {
    1: 'Zona Local / Cercana',
    2: 'AMBA / Buenos Aires',
    3: 'Centro / Litoral',
    4: 'Interior (NOA / NEA / Cuyo)',
    5: 'Patagonia',
}

# Referencias de localidades frecuentes para enriquecer la búsqueda en Georef por CP
_CP_LOCALIDADES = {
    '6720': ('San Andrés de Giles', 'Buenos Aires'),
    '6700': ('Luján', 'Buenos Aires'),
    '6600': ('Mercedes', 'Buenos Aires'),
    '6620': ('Chivilcoy', 'Buenos Aires'),
    '6740': ('Chacabuco', 'Buenos Aires'),
    '6000': ('Junín', 'Buenos Aires'),
    '2760': ('San Antonio de Areco', 'Buenos Aires'),
    '2700': ('Pergamino', 'Buenos Aires'),
    '1900': ('La Plata', 'Buenos Aires'),
    '7600': ('Mar del Plata', 'Buenos Aires'),
    '8000': ('Bahía Blanca', 'Buenos Aires'),
    '2000': ('Rosario', 'Santa Fe'),
    '3000': ('Santa Fe', 'Santa Fe'),
    '5000': ('Córdoba', 'Córdoba'),
    '5500': ('Mendoza', 'Mendoza'),
    '5400': ('San Juan', 'San Juan'),
    '5700': ('San Luis', 'San Luis'),
    '4000': ('San Miguel de Tucumán', 'Tucumán'),
    '4400': ('Salta', 'Salta'),
    '4600': ('San Salvador de Jujuy', 'Jujuy'),
    '3100': ('Paraná', 'Entre Ríos'),
    '3300': ('Posadas', 'Misiones'),
    '3400': ('Corrientes', 'Corrientes'),
    '3500': ('Resistencia', 'Chaco'),
    '3600': ('Formosa', 'Formosa'),
    '6300': ('Santa Rosa', 'La Pampa'),
    '8300': ('Neuquén', 'Neuquén'),
    '8400': ('San Carlos de Bariloche', 'Río Negro'),
    '8500': ('Viedma', 'Río Negro'),
    '9100': ('Trelew', 'Chubut'),
    '9000': ('Comodoro Rivadavia', 'Chubut'),
    '9400': ('Río Gallegos', 'Santa Cruz'),
    '9410': ('Ushuaia', 'Tierra del Fuego'),
}


def _inferir_provincia_por_cp(cp):
    """Mapea un código postal argentino de 4 dígitos a su provincia aproximada."""
    n = int(cp)
    if 1000 <= n <= 1499:
        return 'Ciudad Autónoma de Buenos Aires'
    if (1600 <= n <= 1999) or (2700 <= n <= 2999) or (6000 <= n <= 6299) or (6400 <= n <= 8199):
        return 'Buenos Aires'
    if (2000 <= n <= 2699) or (3000 <= n <= 3099) or (3560 <= n <= 3599):
        return 'Santa Fe'
    if 3100 <= n <= 3299:
        return 'Entre Ríos'
    if 3300 <= n <= 3399:
        return 'Misiones'
    if 3400 <= n <= 3499:
        return 'Corrientes'
    if 3500 <= n <= 3559 or 3700 <= n <= 3799:
        return 'Chaco'
    if 3600 <= n <= 3699:
        return 'Formosa'
    if 4000 <= n <= 4199:
        return 'Tucumán'
    if 4200 <= n <= 4399:
        return 'Santiago del Estero'
    if 4400 <= n <= 4599:
        return 'Salta'
    if 4600 <= n <= 4699:
        return 'Jujuy'
    if 4700 <= n <= 4799:
        return 'Catamarca'
    if 5000 <= n <= 5299 or 5800 <= n <= 5999:
        return 'Córdoba'
    if 5300 <= n <= 5399:
        return 'La Rioja'
    if 5400 <= n <= 5499:
        return 'San Juan'
    if 5500 <= n <= 5699:
        return 'Mendoza'
    if 5700 <= n <= 5799:
        return 'San Luis'
    if 6300 <= n <= 6399:
        return 'La Pampa'
    if 8200 <= n <= 8399:
        return 'Neuquén'
    if 8400 <= n <= 8599:
        return 'Río Negro'
    if 9000 <= n <= 9299:
        return 'Chubut'
    if 9300 <= n <= 9409:
        return 'Santa Cruz'
    if 9410 <= n <= 9499:
        return 'Tierra del Fuego'
    return 'Buenos Aires'


def _zona_por_cp(cp):
    """Zona tarifaria aproximada según CP de destino (origen 6720)."""
    n = int(cp)
    if 6700 <= n <= 6799 or 6600 <= n <= 6699 or 6500 <= n <= 6599:
        return 1
    if 1000 <= n <= 1999 or 6000 <= n <= 7999 or 2700 <= n <= 2999:
        return 2
    if 2000 <= n <= 3299 or 5000 <= n <= 5999 or 6300 <= n <= 6399:
        return 3
    if 8000 <= n <= 9999:
        return 5
    return 4


def _zona_por_provincia(provincia, cp):
    """Determina la zona tarifaria (1..5) combinando la provincia validada y el CP."""
    n = int(cp)
    prov = (provincia or '').lower()
    if 'buenos aires' in prov and 'autónoma' not in prov and 'autonoma' not in prov:
        if 6500 <= n <= 6799:
            return 1
        return 2
    if 'autónoma' in prov or 'autonoma' in prov or 'caba' in prov:
        return 2
    if any(k in prov for k in ('santa fe', 'córdoba', 'cordoba', 'entre ríos', 'entre rios', 'la pampa')):
        return 3
    if any(k in prov for k in ('neuquén', 'neuquen', 'río negro', 'rio negro', 'chubut', 'santa cruz', 'tierra del fuego')):
        return 5
    if prov:
        return 4
    return _zona_por_cp(cp)


def _consultar_georef(cp, localidad_param=''):
    """
    Consulta en vivo la API oficial Argentina Georef (datos.gob.ar) con timeout corto.
    Si la API externa demora o falla, devuelve un fallback limpio sin romper la cotización.
    """
    loc_hint, prov_hint = _CP_LOCALIDADES.get(cp, ('', _inferir_provincia_por_cp(cp)))
    loc_busqueda = (localidad_param or loc_hint).strip()

    try:
        if loc_busqueda:
            params = {'nombre': loc_busqueda, 'max': 1}
            if not localidad_param and prov_hint:
                params['provincia'] = prov_hint
            resp = requests.get(GEOREF_LOCALIDADES_URL, params=params, timeout=GEOREF_TIMEOUT)
            resp.raise_for_status()
            locs = resp.json().get('localidades') or []
            if locs:
                item = locs[0]
                return {
                    'localidad': item.get('nombre', loc_busqueda),
                    'provincia': (item.get('provincia') or {}).get('nombre', prov_hint),
                    'georef_id': item.get('id'),
                    'georef_validado': True,
                    'fuente_geo': 'georef',
                }

        # Si no hay localidad puntual para ese CP, validamos la provincia oficial en Georef
        resp = requests.get(
            GEOREF_PROVINCIAS_URL,
            params={'nombre': prov_hint, 'max': 1},
            timeout=GEOREF_TIMEOUT,
        )
        resp.raise_for_status()
        provs = resp.json().get('provincias') or []
        if provs:
            item = provs[0]
            return {
                'localidad': loc_busqueda or '',
                'provincia': item.get('nombre', prov_hint),
                'georef_id': item.get('id'),
                'georef_validado': True,
                'fuente_geo': 'georef',
            }
    except (requests.RequestException, ValueError, KeyError) as exc:
        logger.warning('Georef no disponible para CP %s, usando fallback local: %s', cp, exc)

    return {
        'localidad': loc_busqueda or '',
        'provincia': prov_hint,
        'georef_id': None,
        'georef_validado': False,
        'fuente_geo': 'fallback_cp',
    }


def _calcular_paquete(cantidad):
    """Peso (kg) y dimensiones (cm) según cantidad de prendas."""
    cantidad = max(1, cantidad)
    peso = round(cantidad * PESO_POR_PRENDA_KG + PESO_EMPAQUE_KG, 2)
    largo, ancho, alto = 30, 25, 8
    # Volumen base 6000 cm3 admite ~2 prendas; se escala la altura por volumen
    extra = max(0, cantidad - 2)
    alto = min(60, alto + math.ceil(extra / 2) * 4)
    return {'peso_kg': peso, 'largo': largo, 'ancho': ancho, 'alto': alto}


def _tarifa_fallback(zona, peso_kg):
    escalones = TARIFAS_SUCURSAL[zona]
    idx = len(ESCALONES_PESO) - 1
    for i, tope in enumerate(ESCALONES_PESO):
        if peso_kg <= tope:
            idx = i
            break
    base = escalones[idx]
    # Exceso sobre 25 kg: adicional proporcional
    if peso_kg > ESCALONES_PESO[-1]:
        base += math.ceil(peso_kg - ESCALONES_PESO[-1]) * 1500
    return base


def _cotizar_fallback(cp, paquete, zona=None):
    zona = zona or _zona_por_cp(cp)
    base = _tarifa_fallback(zona, paquete['peso_kg'])
    dmin, dmax = PLAZOS[zona]
    return [
        {'id': 'sucursal', 'nombre': 'Envío a Sucursal', 'precio': int(round(base)),
         'plazo_min': dmin, 'plazo_max': dmax + 1},
        {'id': 'clasico_domicilio', 'nombre': 'Clásico a Domicilio',
         'precio': int(round(base * FACTOR_DOMICILIO_CLASICO)),
         'plazo_min': dmin, 'plazo_max': dmax + 1},
        {'id': 'expreso_domicilio', 'nombre': 'Expreso a Domicilio',
         'precio': int(round(base * FACTOR_DOMICILIO_EXPRESO)),
         'plazo_min': max(1, dmin - 1), 'plazo_max': max(2, dmax - 1)},
    ]


def _micorreo_request(url, payload=None, headers=None, timeout=6):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _cotizar_micorreo(cp, paquete):
    """Consulta la API MiCorreo. Devuelve lista de opciones o None si no está configurada / falla."""
    user = os.environ.get('MICORREO_USER', '').strip()
    password = os.environ.get('MICORREO_PASSWORD', '').strip()
    customer_id = os.environ.get('MICORREO_CUSTOMER_ID', '').strip()
    cp_origen = (os.environ.get('MICORREO_CP_ORIGEN') or os.environ.get('CP_ORIGEN') or '6720').strip()
    if not (user and password and customer_id):
        return None

    try:
        basic = base64.b64encode(f'{user}:{password}'.encode()).decode()
        token_data = _micorreo_request(f'{MICORREO_BASE_URL}/token', headers={'Authorization': f'Basic {basic}'})
        token = token_data.get('token')
        if not token:
            return None

        opciones = []
        for tipo in ('S', 'D'):
            payload = {
                'customerId': customer_id,
                'postalCodeOrigin': cp_origen,
                'postalCodeDestination': cp,
                'deliveredType': tipo,
                'dimensions': {
                    'weight': int(paquete['peso_kg'] * 1000),
                    'height': paquete['alto'],
                    'width': paquete['ancho'],
                    'length': paquete['largo'],
                },
            }
            res = _micorreo_request(f'{MICORREO_BASE_URL}/rates', payload,
                                    headers={'Authorization': f'Bearer {token}'})
            for r in res.get('rates', []):
                prod = (r.get('productType') or '').upper()
                if tipo == 'S':
                    oid, nombre = 'sucursal', 'Envío a Sucursal'
                elif prod == 'EP':
                    oid, nombre = 'expreso_domicilio', 'Expreso a Domicilio'
                else:
                    oid, nombre = 'clasico_domicilio', 'Clásico a Domicilio'
                if any(o['id'] == oid for o in opciones):
                    continue
                opciones.append({
                    'id': oid, 'nombre': nombre,
                    'precio': int(round(float(r.get('price', 0)))),
                    'plazo_min': int(r.get('deliveryTimeMin') or 0) or None,
                    'plazo_max': int(r.get('deliveryTimeMax') or 0) or None,
                })
        return opciones or None
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, OSError, KeyError) as exc:
        logger.warning('MiCorreo no disponible, usando tarifario local: %s', exc)
        return None
    except Exception as exc:  # noqa
        logger.warning('Error inesperado en MiCorreo: %s', exc)
        return None


def api_cotizar_envio(request):
    """
    Cotiza el envío desde CP 6720. Parámetros (GET o POST JSON/form):
    cp_destino, cantidad_prendas, subtotal_carrito.
    """
    if request.method not in ('GET', 'POST'):
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    params = request.GET.dict()
    if request.method == 'POST':
        try:
            params = json.loads(request.body.decode('utf-8'))
        except Exception:
            params = request.POST.dict()

    cp_raw = params.get('cp') or params.get('cp_destino') or ''
    cp = ''.join(ch for ch in str(cp_raw) if ch.isdigit())
    # Soporta CPA (ej: B6720ABC) tomando solo los 4 dígitos
    cp = cp[:4]
    if len(cp) != 4:
        return JsonResponse({'status': 'error', 'message': 'Código postal inválido (4 dígitos).'}, status=400)

    localidad_param = str(params.get('localidad', '') or '').strip()

    try:
        cantidad = max(1, int(float(params.get('cantidad_prendas', 1))))
        subtotal = float(params.get('subtotal_carrito', 0) or 0)
    except (TypeError, ValueError):
        return JsonResponse({'status': 'error', 'message': 'Parámetros inválidos.'}, status=400)

    geo = _consultar_georef(cp, localidad_param)
    zona = _zona_por_provincia(geo['provincia'], cp)
    zona_nombre = ZONA_NOMBRES.get(zona, 'Interior')

    paquete = _calcular_paquete(cantidad)
    opciones = _cotizar_micorreo(cp, paquete)
    fuente = 'micorreo'
    if not opciones:
        opciones = _cotizar_fallback(cp, paquete, zona=zona)
        fuente = 'georef_tarifario' if geo['georef_validado'] else 'tarifario'

    gratis = subtotal >= ENVIO_GRATIS_DESDE
    for o in opciones:
        o['precio_original'] = o['precio']
        o['gratis'] = False
        if gratis and o['id'] in ('sucursal', 'clasico_domicilio'):
            o['precio'] = 0
            o['gratis'] = True

    if cp == '6720':
        opciones.insert(0, {
            'id': 'entrega_local', 'nombre': 'Entrega Local en San Andrés de Giles',
            'precio': 0, 'precio_original': 0, 'gratis': True,
            'plazo_min': 1, 'plazo_max': 2,
        })

    destino_partes = [p for p in (geo['localidad'], geo['provincia']) if p]
    destino_texto = ', '.join(destino_partes) if destino_partes else f'CP {cp}'

    return JsonResponse({
        'status': 'ok',
        'fuente': fuente,
        'cp': cp,
        'cp_destino': cp,
        'localidad': geo['localidad'],
        'provincia': geo['provincia'],
        'destino_texto': destino_texto,
        'zona': zona,
        'zona_nombre': zona_nombre,
        'georef_validado': geo['georef_validado'],
        'georef_id': geo['georef_id'],
        'paquete': paquete,
        'envio_gratis': gratis,
        'opciones': opciones,
    })


# ==========================================================
# CLUB AROMODA: REGISTRO / LOGIN / PERFIL / PEDIDOS
# ==========================================================
def _json_body(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception:
        return request.POST.dict()


def _perfil_de(request):
    user = request.user
    if user.is_authenticated:
        return PerfilCliente.objects.filter(user=user).first()
    return None


def _serializar_pedido(p):
    return {
        'id': p.pk,
        'fecha': p.fecha_pedido.strftime('%d/%m/%Y'),
        'items': p.items_json or [],
        'resumen': p.resumen_items(),
        'subtotal': float(p.subtotal),
        'descuento': float(p.descuento_aplicado),
        'envio': float(p.costo_envio),
        'total': float(p.total),
        'estado': p.estado,
    }


def _serializar_cliente(perfil):
    pedidos = perfil.pedidos.all()[:30]
    return {
        'nombre_completo': perfil.nombre_completo,
        'email': perfil.email,
        'telefono': perfil.telefono,
        'codigo_postal': perfil.codigo_postal,
        'fecha_cumpleanos': perfil.fecha_cumpleanos.strftime('%Y-%m-%d'),
        'fecha_cumpleanos_texto': perfil.fecha_cumpleanos.strftime('%d/%m/%Y'),
        'edad': perfil.edad,
        'descuento_primera_compra_disponible': not perfil.descuento_primera_compra_usado,
        'descuento_porcentaje': 10,
        'pedidos': [_serializar_pedido(p) for p in pedidos],
    }


def api_auth_registro(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    d = _json_body(request)
    nombre = str(d.get('nombre', '')).strip()
    email = str(d.get('email', '')).strip().lower()
    password = str(d.get('password', ''))
    telefono = str(d.get('telefono', '')).strip()
    cp = ''.join(ch for ch in str(d.get('codigo_postal', '')) if ch.isdigit())
    cumple_txt = str(d.get('fecha_cumpleanos', '')).strip()

    if len(nombre) < 3:
        return JsonResponse({'status': 'error', 'message': 'Ingresá tu nombre y apellido.'}, status=400)
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        return JsonResponse({'status': 'error', 'message': 'Email inválido.'}, status=400)
    if len(password) < 6:
        return JsonResponse({'status': 'error', 'message': 'La contraseña debe tener al menos 6 caracteres.'}, status=400)
    if len(cp) != 4:
        return JsonResponse({'status': 'error', 'message': 'El código postal debe tener 4 dígitos.'}, status=400)
    try:
        cumple = datetime.strptime(cumple_txt, '%Y-%m-%d').date()
        if cumple > date.today() or calcular_edad(cumple) > 120:
            raise ValueError
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Fecha de cumpleaños inválida.'}, status=400)

    if User.objects.filter(username__iexact=email).exists() or PerfilCliente.objects.filter(email__iexact=email).exists():
        return JsonResponse({'status': 'error', 'message': 'Ya existe una cuenta con ese email. Iniciá sesión.'}, status=409)

    with transaction.atomic():
        partes = nombre.split(' ', 1)
        user = User.objects.create_user(
            username=email, email=email, password=password,
            first_name=partes[0][:150], last_name=(partes[1] if len(partes) > 1 else '')[:150],
        )
        perfil = PerfilCliente.objects.create(
            user=user, nombre_completo=nombre, email=email, telefono=telefono,
            codigo_postal=cp, fecha_cumpleanos=cumple,
        )
        SuscripcionNewsletter.objects.get_or_create(email=email)

    login(request, user)
    return JsonResponse({'status': 'ok', 'message': '¡Bienvenida al Club Aromoda! Tenés 10% OFF en tu primera compra.',
                         'cliente': _serializar_cliente(perfil)})


def api_auth_login(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    d = _json_body(request)
    email = str(d.get('email', '')).strip().lower()
    password = str(d.get('password', ''))
    user = authenticate(request, username=email, password=password)
    perfil = PerfilCliente.objects.filter(user=user).first() if user else None
    if not user or not perfil:
        return JsonResponse({'status': 'error', 'message': 'Email o contraseña incorrectos.'}, status=401)

    login(request, user)
    return JsonResponse({'status': 'ok', 'cliente': _serializar_cliente(perfil)})


def api_auth_logout(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)
    logout(request)
    return JsonResponse({'status': 'ok'})


def api_auth_perfil(request):
    perfil = _perfil_de(request)
    if not perfil:
        return JsonResponse({'status': 'ok', 'autenticado': False})
    return JsonResponse({'status': 'ok', 'autenticado': True, 'cliente': _serializar_cliente(perfil)})


class PedidoInvalido(Exception):
    """Error de negocio que aborta la transacción y se devuelve como HTTP 400."""

    def __init__(self, mensaje, **extra):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.extra = extra


def _buscar_cupon(codigo):
    """Devuelve (cupon, None) si es válido o (None, mensaje_error)."""
    codigo = (codigo or '').strip().upper()
    if not codigo:
        return None, None
    cupon = Cupon.objects.filter(codigo=codigo).first()
    if not cupon:
        return None, 'Código de cupón inexistente.'
    motivo = cupon.motivo_invalido()
    if motivo:
        return None, motivo
    return cupon, None


def api_cupones_validar(request):
    """GET /api/cupones/validar/?codigo=XXX -> valida el cupón del lado del servidor."""
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)
    codigo = request.GET.get('codigo', '')
    if not codigo.strip():
        return JsonResponse({'status': 'error', 'valido': False, 'message': 'Ingresá un código para aplicar.'}, status=400)
    cupon, error = _buscar_cupon(codigo)
    if error:
        return JsonResponse({'status': 'error', 'valido': False, 'message': error}, status=400)
    return JsonResponse({
        'status': 'ok', 'valido': True, 'codigo': cupon.codigo, 'porcentaje': cupon.porcentaje,
        'message': f'¡Código {cupon.codigo} aplicado! Tenés {cupon.porcentaje}% OFF en tu compra.',
    })


@transaction.atomic
def _crear_pedido_transaccional(perfil, d):
    """
    Crea el pedido de forma atómica:
    1. Bloquea las filas de producto (select_for_update) para evitar sobreventa concurrente.
    2. Valida existencia, estado activo y stock suficiente de cada prenda.
    3. Toma el precio REAL desde la base de datos (nunca el enviado por el navegador).
    4. Valida cupón / beneficio Club en el servidor.
    5. Descuenta stock, suma vendidos y registra Pedido + ItemPedido.
    Cualquier PedidoInvalido revierte todo (rollback).
    """
    items = d.get('items') or []
    if not isinstance(items, list) or not items:
        raise PedidoInvalido('El carrito está vacío.')

    # Agrupar cantidades por producto (el mismo producto puede venir en distintos talles/colores)
    lineas = []
    cantidades_por_producto = {}
    for it in items:
        try:
            prod_id = int(it.get('id'))
            qty = int(it.get('qty', 1))
        except (TypeError, ValueError):
            raise PedidoInvalido('Datos del pedido inválidos.')
        if qty < 1:
            raise PedidoInvalido('La cantidad de cada prenda debe ser al menos 1.')
        lineas.append((prod_id, qty, str(it.get('size', ''))[:30], str(it.get('color', ''))[:50]))
        cantidades_por_producto[prod_id] = cantidades_por_producto.get(prod_id, 0) + qty

    productos = {
        p.id: p for p in Producto.objects.select_for_update().filter(id__in=cantidades_por_producto.keys())
    }

    for prod_id, cantidad in cantidades_por_producto.items():
        prod = productos.get(prod_id)
        if not prod or not prod.activo:
            raise PedidoInvalido(f'El producto #{prod_id} ya no está disponible.', producto_id=prod_id)
        if prod.stock < cantidad:
            raise PedidoInvalido(
                f'Stock insuficiente para "{prod.nombre}": pediste {cantidad} y hay {max(prod.stock, 0)} disponible(s).',
                producto_id=prod.id, stock_disponible=max(prod.stock, 0), cantidad_solicitada=cantidad,
            )

    subtotal = sum(Decimal(productos[pid].precio) * qty for pid, qty, _, _ in lineas)

    # Descuentos validados en el servidor (no acumulables: se aplica el mayor)
    descuento = Decimal('0')
    cupon_aplicado = None
    usa_beneficio_club = False

    codigo_cupon = str(d.get('cupon', '') or '').strip()
    if codigo_cupon:
        cupon_aplicado, error = _buscar_cupon(codigo_cupon)
        if error:
            raise PedidoInvalido(error)
        cupon_aplicado = Cupon.objects.select_for_update().get(pk=cupon_aplicado.pk)
        descuento = (subtotal * Decimal(cupon_aplicado.porcentaje) / Decimal('100')).quantize(Decimal('1'))

    if perfil and not perfil.descuento_primera_compra_usado and d.get('usa_descuento'):
        desc_club = (subtotal * Decimal('0.10')).quantize(Decimal('1'))
        if desc_club > descuento:
            descuento = desc_club
            cupon_aplicado = None
            usa_beneficio_club = True

    try:
        costo_envio = max(Decimal(str(d.get('costo_envio', 0) or 0)), Decimal('0'))
    except (InvalidOperation, TypeError, ValueError):
        raise PedidoInvalido('Costo de envío inválido.')

    items_snapshot = [
        {'id': pid, 'name': productos[pid].nombre, 'size': size, 'color': color,
         'qty': qty, 'price': float(productos[pid].precio)}
        for pid, qty, size, color in lineas
    ]

    pedido = Pedido.objects.create(
        cliente=perfil, items_json=items_snapshot, subtotal=subtotal,
        descuento_aplicado=descuento, costo_envio=costo_envio,
        total=subtotal - descuento + costo_envio,
        metodo_envio=str(d.get('metodo_envio', ''))[:100],
        codigo_postal_envio=str(d.get('codigo_postal_envio', ''))[:8],
        cupon_codigo=cupon_aplicado.codigo if cupon_aplicado else ('CLUB AROMODA' if usa_beneficio_club else ''),
        estado='Pendiente WhatsApp',
    )
    ItemPedido.objects.bulk_create([
        ItemPedido(
            pedido=pedido, producto=productos[pid], nombre_producto=productos[pid].nombre,
            talle=size, color=color, cantidad=qty, precio_unitario=productos[pid].precio,
        )
        for pid, qty, size, color in lineas
    ])

    # Descuento real de stock con expresiones F (seguro ante concurrencia)
    for prod_id, cantidad in cantidades_por_producto.items():
        Producto.objects.filter(pk=prod_id).update(
            stock=F('stock') - cantidad, vendidos=F('vendidos') + cantidad
        )

    if cupon_aplicado:
        Cupon.objects.filter(pk=cupon_aplicado.pk).update(usos_actuales=F('usos_actuales') + 1)
    if usa_beneficio_club:
        perfil.descuento_primera_compra_usado = True
        perfil.save(update_fields=['descuento_primera_compra_usado'])

    return pedido


def api_pedidos(request):
    """
    POST /api/pedidos/  (alias compatible: /api/pedidos/registrar/)
    Registra un pedido validando stock, precios y cupones en el servidor.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    try:
        pedido = _crear_pedido_transaccional(_perfil_de(request), _json_body(request))
    except PedidoInvalido as e:
        return JsonResponse({'status': 'error', 'message': e.mensaje, **e.extra}, status=400)

    return JsonResponse({
        'status': 'ok', 'pedido_id': pedido.pk,
        'subtotal': float(pedido.subtotal),
        'descuento_aplicado': float(pedido.descuento_aplicado),
        'costo_envio': float(pedido.costo_envio),
        'total': float(pedido.total),
        'cupon': pedido.cupon_codigo,
    }, status=201)


# Alias retrocompatible usado por el frontend existente
api_pedidos_registrar = api_pedidos


_MODELO_GEMINI_ACTIVO = None


def _obtener_modelos_disponibles(api_key, ssl_context):
    """
    Consulta dinámica de modelos a Google AI Studio (/v1beta/models) para
    obtener la lista de modelos activos para esta clave que admitan 'generateContent',
    filtrando los incompatibles y priorizando 'flash-lite' y 'flash'.
    """
    global _MODELO_GEMINI_ACTIVO
    if _MODELO_GEMINI_ACTIVO:
        return [_MODELO_GEMINI_ACTIVO]

    modelos_encontrados = []
    url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    req = urllib.request.Request(
        url_models,
        headers={
            'Content-Type': 'application/json',
            'x-goog-api-key': api_key
        },
        method='GET'
    )
    try:
        with urllib.request.urlopen(req, context=ssl_context, timeout=12) as resp:
            data = json.loads(resp.read().decode('utf-8', errors='ignore'))
            models = data.get('models', [])
            for m in models:
                methods = m.get('supportedGenerationMethods', [])
                name = m.get('name', '').lower()
                if 'generateContent' not in methods:
                    continue
                if 'gemini' not in name:
                    continue
                # Excluir no compatibles o restringidos para cuentas nuevas
                if any(x in name for x in ['embedding', 'imagen', 'veo', 'vision', '2.5-pro']):
                    continue

                model_id = m.get('name', '').replace('models/', '').strip()
                if model_id and model_id not in modelos_encontrados:
                    modelos_encontrados.append(model_id)

    except Exception as exc:
        print("ERROR AL CONSULTAR /v1beta/models:", str(exc))

    # Ordenar dando prioridad a flash-lite, luego flash, luego el resto
    def _prioridad_modelo(mid):
        mid_low = mid.lower()
        if 'flash-lite' in mid_low:
            return 1
        if 'flash' in mid_low:
            return 2
        return 3

    modelos_ordenados = sorted(modelos_encontrados, key=_prioridad_modelo)

    # Fallbacks garantizados si la llamada externa a /models fallara
    if not modelos_ordenados:
        modelos_ordenados = [
            'gemini-1.5-flash',
            'gemini-1.5-flash-latest',
            'gemini-1.5-flash-8b',
            'gemini-2.0-flash-lite-preview-02-05',
            'gemini-2.0-flash'
        ]

    print(f"MODELOS GEMINI DISPONIBLES EN ORDEN: {modelos_ordenados}")
    return modelos_ordenados


def asesor_local_aromoda(mensaje_usuario, catalog_context=None):
    """
    Motor local de asesoría y estilismo de Aromoda.
    Analiza el catálogo real activo y atiende a la clienta con voseo argentino natural
    garantizando 0% de mensajes de error técnicos en pantalla.
    """
    q = (mensaje_usuario or "").lower()

    # Si no se recibió catálogo desde el cliente, leer los productos activos de la BD
    productos = catalog_context or []
    if not productos:
        try:
            db_prods = Producto.objects.filter(activo=True)
            productos = [
                {
                    'nombre': p.nombre,
                    'categoria': p.cat or (p.categoria.nombre if p.categoria else ''),
                    'precio': p.precio,
                    'talles': [s.strip() for s in (p.talles or '').split(',') if s.strip()],
                    'colores': [c.strip() for c in (p.colores or '').split(',') if c.strip()],
                    'descripcion': p.descripcion or ''
                }
                for p in db_prods
            ]
        except Exception:
            productos = []

    def _fmt_precio(val):
        try:
            return f"${int(val):,}".replace(",", ".")
        except Exception:
            return f"${val}"

    def _cuota_fmt(val):
        try:
            return f"${int(round(val / 3)):,}".replace(",", ".")
        except Exception:
            return ""

    # 1. Fiesta, noche, salida, evento, cena, gala
    if any(k in q for k in ['fiesta', 'noche', 'salida', 'evento', 'gala', 'cena', 'cumple', 'boda', 'elegante', 'look']):
        candidatos = [
            p for p in productos
            if any(c in p.get('categoria', '').lower() or c in p.get('nombre', '').lower()
                   for c in ['vestido', 'camisa', 'blusa', 'top', 'pantalon', 'pantalón', 'wide leg', 'sastrero'])
        ]
        if not candidatos:
            candidatos = list(productos)

        seleccion = candidatos[:3]
        if len(seleccion) < 2 and len(productos) >= 2:
            for p in productos:
                if p not in seleccion:
                    seleccion.append(p)
                if len(seleccion) >= 2:
                    break

        lineas = []
        for p in seleccion:
            nom = p.get('nombre', '').upper()
            pr = p.get('precio', 0)
            colores = ", ".join(p.get('colores', [])) if isinstance(p.get('colores'), list) else str(p.get('colores', ''))
            talles = ", ".join(p.get('talles', [])) if isinstance(p.get('talles'), list) else str(p.get('talles', ''))
            c3 = _cuota_fmt(pr)
            lineas.append(f"• **{nom}** en {_fmt_precio(pr)} (o 3 cuotas de {c3}) en color {colores} (talles {talles}) [[VER:{nom}]]")

        texto_prendas = "\n".join(lineas)
        return (
            "¡Hola, hermosa! Mirá, para esa ocasión te preparé al menos 2 opciones ideales de nuestra tienda para que puedas elegir y comparar:\n\n"
            f"{texto_prendas}\n\n"
            "Podés hacer clic en el botón de cada prenda para ver sus fotos y elegir talle. "
            "¡Además tenés **3 y 6 cuotas sin interés**! ¿Cuál de estas opciones te gusta más?"
        )

    # 2. Talles, medidas, cómo saber mi talle
    if any(k in q for k in ['talle', 'talles', 'medida', 'medidas', 'como saber', 'busto', 'cintura', 'cadera']):
        return (
            "¡Te ayudo a elegir el talle perfecto! En Aromoda organizamos los talles según la zona del cuerpo:\n\n"
            "• **Parte Superior y Vestidos** (remeras, tops, buzos, camperas, vestidos): Vienen en talles **S, M, L y XL**, guiados principalmente por contorno de busto.\n"
            "• **Parte Inferior** (pantalones, shorts, polleras, calzas, jeans): Usan talles numéricos del **36 al 44**, guiados por cintura y cadera.\n\n"
            "Contame: ¿para qué prenda estás buscando talle y cómo te gusta que te quede (al cuerpo o más holgada/oversize)? Así te digo tu talle ideal."
        )

    # 3. Envíos, costo de envío, retiro, San Andrés de Giles
    if any(k in q for k in ['envio', 'envío', 'envios', 'envíos', 'correo', 'giles', 'donde estan', 'dónde están', 'local', 'sucursal', 'demora', 'cuanto tarda']):
        return (
            "🚚 ¡Hacemos **envíos a todo el país** por Correo Argentino! Si tu compra supera los **$130.000 el envío es 100% GRATIS** a tu domicilio o sucursal.\n\n"
            "Si estás cerca de **San Andrés de Giles (Buenos Aires)**, ¡el retiro en nuestro punto de entrega es sin costo! "
            "¿A qué localidad o código postal sería tu envío así te cuento los plazos de entrega?"
        )

    # 4. Pagos, cuotas, transferencias, club aromoda
    if any(k in q for k in ['pago', 'pagos', 'cuota', 'cuotas', 'tarjeta', 'tarjetas', 'transferencia', 'descuento', 'promocion', 'promoción', 'club']):
        return (
            "💳 ¡Tenemos facilidades de pago pensadas para vos!\n\n"
            "• **3 y 6 cuotas sin interés** con todas las tarjetas de crédito bancarias.\n"
            "• **Descuento extra** pagando por **Transferencia Bancaria directa**.\n"
            "• **10% OFF en tu primera compra** uniéndote gratis al **Club Aromoda** desde el botón 'Ingresar' arriba a la derecha de la web.\n\n"
            "¿Tenías alguna prenda en vista para consultar el valor en cuotas?"
        )

    # 5. Cambios y devoluciones
    if any(k in q for k in ['cambio', 'cambios', 'devolucion', 'devolución', 'probar']):
        return (
            "¡Comprá con total tranquilidad! Tenés hasta **30 días corridos** después de recibir tu pedido para realizar cambios de forma súper ágil. "
            "La prenda debe estar sin uso y conservar su etiqueta original. ¡Cualquier duda te coordinamos todo por nuestro WhatsApp oficial!"
        )

    # 6. Categorías específicas de prendas (remeras, buzos, pantalones, etc.)
    palabras_cat = {
        'remera': 'remeras', 'remeras': 'remeras', 'top': 'tops', 'tops': 'tops',
        'buzo': 'buzos', 'buzos': 'buzos', 'hoodie': 'buzos',
        'campera': 'camperas', 'camperas': 'camperas',
        'pantalon': 'pantalones', 'pantalón': 'pantalones', 'pantalones': 'pantalones', 'jean': 'pantalones', 'jeans': 'pantalones',
        'short': 'shorts', 'shorts': 'shorts', 'pollera': 'polleras', 'polleras': 'polleras', 'falda': 'polleras',
        'vestido': 'vestidos', 'vestidos': 'vestidos'
    }
    cat_detectada = None
    for token, cat_nombre in palabras_cat.items():
        if token in q:
            cat_detectada = cat_nombre
            break

    if cat_detectada:
        coincidencias = [
            p for p in productos
            if cat_detectada in p.get('categoria', '').lower() or any(token in p.get('nombre', '').lower() for token in palabras_cat if palabras_cat[token] == cat_detectada)
        ]
        if not coincidencias:
            coincidencias = list(productos)

        seleccion = coincidencias[:3]
        if len(seleccion) < 2 and len(productos) >= 2:
            for p in productos:
                if p not in seleccion:
                    seleccion.append(p)
                if len(seleccion) >= 2:
                    break

        lineas = []
        for p in seleccion:
            nom = p.get('nombre', '').upper()
            pr = p.get('precio', 0)
            colores = ", ".join(p.get('colores', [])) if isinstance(p.get('colores'), list) else str(p.get('colores', ''))
            talles = ", ".join(p.get('talles', [])) if isinstance(p.get('talles'), list) else str(p.get('talles', ''))
            c3 = _cuota_fmt(pr)
            lineas.append(f"• **{nom}**: {_fmt_precio(pr)} (o 3 cuotas de {c3}) | Colores: {colores} | Talles: {talles} [[VER:{nom}]]")

        texto = "\n".join(lineas)
        return (
            f"¡Mirá qué hermosas opciones te seleccioné en {cat_detectada.upper()} para comparar:\n\n"
            f"{texto}\n\n"
            "Podés hacer clic en el botón de cada una para ver sus fotos y detalles. "
            "¿Buscabas algún color o estilo en particular?"
        )

    # 7. Respuesta general de bienvenida y orientación
    destacados = productos[:3]
    if len(destacados) < 2 and len(productos) >= 2:
        destacados = productos[:2]

    if destacados:
        lineas = []
        for p in destacados:
            nom = p.get('nombre', '').upper()
            pr = p.get('precio', 0)
            c3 = _cuota_fmt(pr)
            lineas.append(f"• **{nom}**: {_fmt_precio(pr)} (o 3 cuotas de {c3}) [[VER:{nom}]]")
        texto_destacados = "\n".join(lineas)
        return (
            "¡Hola! Qué lindo tenerte en Aromoda ✨ Soy tu asesora de moda y acá te preparé opciones destacadas de nuestra colección para comparar:\n\n"
            f"{texto_destacados}\n\n"
            "Haciendo clic en el botón podés ver cada prenda en detalle. "
            "Acordate que tenés **3 y 6 cuotas sin interés** y **envío gratis desde $130.000**. "
            "Contame: ¿para qué ocasión estás buscando vestirte hoy?"
        )

    return (
        "¡Bienvenida a Aromoda! Te asesoro con todo gusto. Tenemos prendas pensadas para que te sientas cómoda y elegante, "
        "con **3 y 6 cuotas sin interés** y **envío gratis desde $130.000**. Contame: ¿estás buscando armar un look para una salida o para el día a día?"
    )


def api_asistente_ia(request):
    """
    Endpoint del Agente de IA Asistente Aromoda impulsado por Gemini REST API
    con auto-descubrimiento dinámico de modelos y motor de respaldo local inteligente.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

    d = _json_body(request)
    mensaje_usuario = str(d.get('message', '')).strip()
    if not mensaje_usuario:
        return JsonResponse({'status': 'error', 'message': 'Mensaje vacío'}, status=400)

    historial = d.get('history') or []
    catalog_context = d.get('catalog_context') or d.get('catalogo_resumen') or []
    producto_actual = d.get('producto_actual') or None

    # Si el catálogo no vino cargado desde el cliente, se extrae directamente de la base de datos
    if not catalog_context:
        try:
            db_prods = Producto.objects.filter(activo=True)
            catalog_context = [
                {
                    'id': p.id,
                    'nombre': p.nombre,
                    'categoria': p.cat or (p.categoria.nombre if p.categoria else ''),
                    'precio': p.precio,
                    'talles': [s.strip() for s in (p.talles or '').split(',') if s.strip()],
                    'colores': [c.strip() for c in (p.colores or '').split(',') if c.strip()],
                    'descripcion': p.descripcion or ''
                }
                for p in db_prods
            ]
        except Exception as e_db:
            print("ERROR AL LEER PRODUCTOS DE BD:", str(e_db))

    # Formatear el catálogo en texto estructurado y legible para Gemini
    lineas_catalogo = []
    if isinstance(catalog_context, list):
        for item in catalog_context:
            pid = item.get('id', '')
            nom = str(item.get('nombre', '')).strip().upper()
            cat = str(item.get('categoria', '')).strip()
            prec = item.get('precio', 0)
            try:
                prec_fmt = f"${int(prec):,}".replace(",", ".")
            except Exception:
                prec_fmt = f"${prec}"
            talles = ", ".join(item.get('talles', [])) if isinstance(item.get('talles'), list) else str(item.get('talles', ''))
            colores = ", ".join(item.get('colores', [])) if isinstance(item.get('colores'), list) else str(item.get('colores', ''))
            desc = str(item.get('descripcion', '')).strip()
            lineas_catalogo.append(f"- ID: {pid} | {nom} | Categoría: {cat} | Precio: {prec_fmt} ARS | Talles: {talles} | Colores: {colores} | Detalle: {desc}")
    catalogo_str = "\n".join(lineas_catalogo) if lineas_catalogo else "Catálogo no disponible."

    # Prompt maestro: Asesora de Ventas y Estilista de Imagen presencial en Aromoda
    system_instruction = (
        "Sos la Asesora de Ventas y Estilista de Imagen presencial oficial de AROMODA, una exclusiva tienda de "
        "indumentaria femenina ubicada en San Andrés de Giles (Buenos Aires, Argentina) con envíos a todo el país.\n\n"
        "TU PERSONALIDAD Y FORMA DE ATENDER:\n"
        "- Actitud: Muy cálida, atenta, apasionada por la moda, empática y proactiva. Atendé a la clienta exactamente como si "
        "acabara de entrar al local de Aromoda y la recibieras con una sonrisa para acompañarla en toda su compra.\n"
        "- Lenguaje: Voseo argentino natural, elegante y cercano ('mirá', 'te recomiendo', 'te va a quedar divino', 'contame', '¿qué te parece?').\n"
        "- Cada una de tus respuestas debe cerrar con una pregunta amable o una sugerencia tentadora para seguir guiando la compra con entusiasmo.\n"
        "- Si en el historial ya hubo conversación previa, NO vuelvas a presentarte; dale continuidad inmediata y fluida al diálogo.\n\n"
        "REGLA OBLIGATORIA: SIEMPRE SUGERIR AL MENOS 2 OPCIONES DISTINTAS CON BOTÓN INTERACTIVO [[VER:Nombre]]:\n"
        "- Siempre que la clienta pida una recomendación (remeras, buzos, pantalones, shorts, vestidos, ropa para fiesta, salida o uso diario), "
        "es ESTRICTAMENTE OBLIGATORIO sugerir AL MENOS 2 PRENDAS DISTINTAS (2 o 3 opciones concretas) del listado CATÁLOGO REAL DISPONIBLE para que pueda elegir y comparar.\n"
        "- Por CADA prenda recomendada:\n"
        "  1. Mencioná el NOMBRE EXACTO de la prenda en negrita (ej: **BUZO OVERSIZE GRAPHIC**).\n"
        "  2. Justo al lado del nombre de cada prenda, agregá obligatoriamente el marcador interactivo: [[VER:Nombre Exacto de la Prenda]] "
        "(ejemplo: [[VER:BUZO OVERSIZE GRAPHIC]]).\n"
        "  3. Indicá su precio real en pesos argentinos, los colores disponibles y los talles en los que viene.\n"
        "  4. Comentá brevemente su estilo, calce y por qué la va a hacer lucir elegante y cómoda.\n"
        "- Si la clienta pide ropa para una fiesta importante o gala de noche y no hay vestidos de alta fiesta en el catálogo, "
        "sugerile con sinceridad y estilo al menos 2 opciones chic y sofisticadas disponibles en la tienda (por ejemplo, blusa elegante [[VER:...]] y pantalón de tiro alto [[VER:...]]).\n\n"
        "GUÍA DE TALLES INTELIGENTE:\n"
        "- Parte Superior y Vestidos (remeras, blusas, tops, buzos, camperas, vestidos): Talles S, M, L, XL (guiados por contorno de busto y calce).\n"
        "- Parte Inferior (pantalones, shorts, polleras, calzas, jeans): Talles numéricos del 36 al 44 (guiados por contorno de cintura y cadera).\n"
        "- Si la clienta duda sobre qué talle elegir, preguntale sus medidas aproximadas o cómo le gusta usar la prenda (al cuerpo o más suelta/oversize) e indicale el talle exacto.\n\n"
        "INFORMACIÓN Y BENEFICIOS DE LA TIENDA:\n"
        "- Ubicación: San Andrés de Giles, Buenos Aires. Retiro 100% GRATIS en nuestro local.\n"
        "- Envíos: A todo el país por Correo Argentino. ¡Envío GRATIS en compras superiores a $130.000!\n"
        "- Medios de pago: 3 y 6 cuotas sin interés con todas las tarjetas; descuento extra abonando por Transferencia Bancaria directa.\n"
        "- Club Aromoda: 10% OFF extra en la primera compra uniéndose gratis desde el botón 'Ingresar' del encabezado de la web.\n"
        "- Cambios: Hasta 30 días corridos después de la compra de forma ágil y simple.\n"
        "- WhatsApp oficial: +54 9 2325 590916 (si la clienta prefiere hablar con el staff, pedir fotos en vivo o cerrar el pedido por WhatsApp).\n\n"
        f"CATÁLOGO REAL DISPONIBLE EN LA TIENDA:\n{catalogo_str}\n"
    )


    if producto_actual:
        system_instruction += f"\nPRENDA QUE LA CLIENTA ESTÁ VIENDO ACTUALMENTE EN PANTALLA:\n{json.dumps(producto_actual, ensure_ascii=False)}\n"

    # Normalizar historial en texto plano
    historial_lineas = []
    if isinstance(historial, list):
        for h in historial[-8:]:
            rol = "Asistente" if h.get('role') in ('model', 'assistant', 'bot') else "Cliente"
            texto = str(h.get('text') or h.get('content') or '').strip()
            if texto:
                historial_lineas.append(f"{rol}: {texto}")

    historial_contexto = ""
    if historial_lineas:
        historial_contexto = "HISTORIAL PREVIO DE LA CONVERSACIÓN:\n" + "\n".join(historial_lineas) + "\n\n"

    producto_contexto = ""
    if producto_actual:
        producto_contexto = f"PRENDA QUE LA CLIENTA ESTÁ VIENDO ACTUALMENTE:\n{json.dumps(producto_actual, ensure_ascii=False)}\n\n"

    # Payload universal 100% compatible con todos los modelos Gemini (sin system_instruction separado)
    prompt_completo = (
        f"INSTRUCCIONES DE IDENTIDAD Y ASESORÍA DE MODA:\n{system_instruction}\n\n"
        f"{historial_contexto}"
        f"{producto_contexto}"
        f"CONSULTA ACTUAL DE LA CLIENTA:\n{mensaje_usuario}"
    )

    contents = [
        {
            "role": "user",
            "parts": [{"text": prompt_completo}]
        }
    ]

    payload = {
        'contents': contents,
        'generationConfig': {
            'temperature': 0.7,
            'maxOutputTokens': 800
        }
    }

    ssl_context = ssl._create_unverified_context()
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()

    respuesta_texto = None

    if api_key:
        modelos_disponibles = _obtener_modelos_disponibles(api_key, ssl_context)
        global _MODELO_GEMINI_ACTIVO

        for modelo_nombre in modelos_disponibles:
            gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo_nombre}:generateContent?key={api_key}"
            req = urllib.request.Request(
                gemini_url,
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'x-goog-api-key': api_key
                },
                method='POST'
            )
            try:
                with urllib.request.urlopen(req, context=ssl_context, timeout=18) as resp:
                    resp_data = json.loads(resp.read().decode('utf-8'))
                    candidates = resp_data.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        for p in parts:
                            txt = p.get('text', '').strip()
                            if txt:
                                _MODELO_GEMINI_ACTIVO = modelo_nombre
                                respuesta_texto = txt
                                break
                    if respuesta_texto:
                        break
            except urllib.error.HTTPError as e:
                err_body = e.read().decode('utf-8', errors='ignore')
                print(f"ERROR GEMINI con {modelo_nombre}: HTTP {e.code} - {e.reason} | {err_body}")
                continue
            except Exception as exc:
                print(f"ERROR GEMINI con {modelo_nombre}: {str(exc)}")
                continue

    # Si Gemini respondió exitosamente, devolver la respuesta de la IA
    if respuesta_texto:
        return JsonResponse({'reply': respuesta_texto}, status=200)

    # Si Google no estuviera disponible, activar el motor asesor de ventas local inteligente
    print("ACTIVANDO ASESOR LOCAL INTELIGENTE DE AROMODA")
    respuesta_local = asesor_local_aromoda(mensaje_usuario, catalog_context)
    return JsonResponse({'reply': respuesta_local}, status=200)




