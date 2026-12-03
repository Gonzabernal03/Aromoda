import io
import json
import os
import tempfile
from unittest.mock import MagicMock, patch

import requests
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from tienda.models import (
    Categoria, ConfiguracionHeader, Cupon, ImagenHero, ItemPedido, Pedido, Producto,
)


class BaseTiendaTestCase(TestCase):
    """Datos base compartidos para las pruebas de integración de AROMODA."""

    def setUp(self):
        self.cat_remeras = Categoria.objects.create(nombre='Remeras', slug='remeras')
        self.cat_buzos = Categoria.objects.create(nombre='Buzos', slug='buzos')
        self.cat_musculosas = Categoria.objects.create(nombre='Musculosas', slug='musculosas')

        self.prod_remera = Producto.objects.create(
            id=101,
            nombre='Remera Básica Escote V',
            cat='Remeras',
            categoria=self.cat_remeras,
            precio=12000,
            precio_ant=15000,
            talles='S,M,L,XL',
            colores='Blanco,Negro',
            stock=15,
            stock_minimo=5,
            activo=True,
        )
        self.prod_buzo = Producto.objects.create(
            id=102,
            nombre='Buzo Canguro Oversize',
            cat='Buzos',
            categoria=self.cat_buzos,
            precio=32000,
            talles='S,M,L',
            colores='Negro,Gris',
            stock=6,  # 120% de stock_minimo=5 -> nivel preventivo
            stock_minimo=5,
            activo=True,
        )
        self.prod_musculosa_critica = Producto.objects.create(
            id=103,
            nombre='Musculosa Rib Verano',
            cat='Musculosas',
            categoria=self.cat_musculosas,
            precio=14500,
            talles='S,M',
            colores='Blanco,Beige',
            stock=3,  # <= stock_minimo=5 -> nivel crítico
            stock_minimo=5,
            activo=True,
        )
        self.prod_agotado = Producto.objects.create(
            id=104,
            nombre='Musculosa Tejida Hilo',
            cat='Musculosas',
            categoria=self.cat_musculosas,
            precio=16000,
            talles='S,M',
            colores='Crudo',
            stock=0,  # Agotado
            stock_minimo=5,
            activo=True,
        )
        self.prod_inactivo = Producto.objects.create(
            id=105,
            nombre='Prenda Oculta Test',
            cat='Remeras',
            categoria=self.cat_remeras,
            precio=9999,
            stock=10,
            stock_minimo=5,
            activo=False,
        )

        self.cupon_ok, _ = Cupon.objects.get_or_create(
            codigo='AROMODA10',
            defaults={'porcentaje': 10, 'activo': True},
        )
        self.cupon_inactivo, _ = Cupon.objects.get_or_create(
            codigo='INACTIVO10',
            defaults={'porcentaje': 10, 'activo': False},
        )


class CatalogoAPITests(BaseTiendaTestCase):
    """1) Carga del catálogo, categorías dinámicas y filtrado en /api/productos/."""

    def test_home_renderiza_categorias_dinamicas(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')
        self.assertIn('data-category="musculosas"', html)
        self.assertIn('data-category="buzos"', html)
        self.assertIn('data-category="remeras"', html)

    def test_api_productos_lista_solo_activos(self):
        res = self.client.get('/api/productos/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        ids = {p['id'] for p in data}
        self.assertIn(self.prod_remera.id, ids)
        self.assertNotIn(self.prod_inactivo.id, ids)
        self.assertEqual(len(data), 4)

    def test_api_productos_filtra_por_categoria_y_busqueda(self):
        res_cat = self.client.get('/api/productos/?cat=musculosas')
        self.assertEqual(res_cat.status_code, 200)
        ids_cat = {p['id'] for p in res_cat.json()}
        self.assertEqual(ids_cat, {self.prod_musculosa_critica.id, self.prod_agotado.id})

        res_q = self.client.get('/api/productos/?q=oversize')
        self.assertEqual(res_q.status_code, 200)
        data_q = res_q.json()
        self.assertEqual(len(data_q), 1)
        self.assertEqual(data_q[0]['id'], self.prod_buzo.id)


class PedidosTransaccionalesTests(BaseTiendaTestCase):
    """2) Validación transaccional, rechazo por stock insuficiente y cupones en servidor."""

    def test_pedido_rechaza_stock_insuficiente_con_400_y_rollback(self):
        stock_inicial = self.prod_musculosa_critica.stock
        res = self.client.post(
            '/api/pedidos/',
            data=json.dumps({
                'items': [{'id': self.prod_musculosa_critica.id, 'qty': stock_inicial + 2, 'size': 'M', 'color': 'Blanco'}],
            }),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn('Stock insuficiente', res.json()['message'])

        self.prod_musculosa_critica.refresh_from_db()
        self.assertEqual(self.prod_musculosa_critica.stock, stock_inicial)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(ItemPedido.objects.count(), 0)

    def test_pedido_valido_descuenta_stock_e_ignora_precio_manipulado(self):
        stock_inicial = self.prod_remera.stock
        res = self.client.post(
            '/api/pedidos/',
            data=json.dumps({
                'items': [{
                    'id': self.prod_remera.id,
                    'qty': 2,
                    'size': 'M',
                    'color': 'Blanco',
                    'price': 1,  # Precio manipulado desde el cliente: debe ignorarse
                }],
                'cupon': 'AROMODA10',
                'costo_envio': 0,
            }),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertEqual(body['subtotal'], 24000.0)
        self.assertEqual(body['descuento_aplicado'], 2400.0)
        self.assertEqual(body['total'], 21600.0)
        self.assertEqual(body['cupon'], 'AROMODA10')

        self.prod_remera.refresh_from_db()
        self.assertEqual(self.prod_remera.stock, stock_inicial - 2)
        self.assertEqual(self.prod_remera.vendidos, 2)

        pedido = Pedido.objects.get(pk=body['pedido_id'])
        self.assertEqual(pedido.items.count(), 1)
        item = pedido.items.first()
        self.assertEqual(item.precio_unitario, 12000)
        self.assertEqual(item.cantidad, 2)

    def test_pedido_rechaza_cupon_invalido_con_400(self):
        stock_inicial = self.prod_remera.stock
        res = self.client.post(
            '/api/pedidos/',
            data=json.dumps({
                'items': [{'id': self.prod_remera.id, 'qty': 1}],
                'cupon': 'INACTIVO10',
            }),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 400)
        self.prod_remera.refresh_from_db()
        self.assertEqual(self.prod_remera.stock, stock_inicial)

    def test_api_validar_cupon(self):
        r_ok = self.client.get('/api/cupones/validar/?codigo=AROMODA10')
        self.assertEqual(r_ok.status_code, 200)
        self.assertTrue(r_ok.json()['valido'])

        r_bad = self.client.get('/api/cupones/validar/?codigo=XX10')
        self.assertEqual(r_bad.status_code, 400)
        self.assertFalse(r_bad.json()['valido'])


class AlertasStockTests(BaseTiendaTestCase):
    """3) Propiedades de alerta y endpoint GET /api/alertas-stock/."""

    def test_propiedades_alerta_en_modelo(self):
        self.assertFalse(self.prod_remera.en_alerta)
        self.assertEqual(self.prod_remera.nivel_alerta_stock, 'ok')
        self.assertFalse(self.prod_buzo.en_alerta)
        self.assertEqual(self.prod_buzo.nivel_alerta_stock, 'preventivo')
        self.assertTrue(self.prod_musculosa_critica.en_alerta)
        self.assertEqual(self.prod_musculosa_critica.nivel_alerta_stock, 'critico')
        self.assertTrue(self.prod_agotado.en_alerta)
        self.assertEqual(self.prod_agotado.nivel_alerta_stock, 'agotado')

    def test_api_alertas_stock_clasifica_criticos_y_preventivos(self):
        res = self.client.get('/api/alertas-stock/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['total_criticos'], 2)      # prod_agotado + prod_musculosa_critica
        self.assertEqual(data['total_preventivos'], 1)   # prod_buzo (6 <= 125% de 5)
        self.assertEqual(data['total_alertas'], 3)
        ids_alerta = {a['id'] for a in data['alertas']}
        self.assertNotIn(self.prod_remera.id, ids_alerta)


class ExportacionCSVTests(BaseTiendaTestCase):
    """4) Descarga de CSV con BOM UTF-8 compatible con Excel."""

    def test_exportar_productos_csv_con_bom_utf8(self):
        res = self.client.get('/api/exportar-productos/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('text/csv', res['Content-Type'])
        self.assertIn('utf-8-sig', res['Content-Type'])
        self.assertIn('productos_aromoda.csv', res['Content-Disposition'])

        raw = res.content
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(raw.count(b'\xef\xbb\xbf'), 1)

        texto = raw.decode('utf-8-sig')
        lineas = texto.splitlines()
        self.assertEqual(len(lineas), 6)  # 1 encabezado + 5 productos
        self.assertIn('Categoría', lineas[0])
        self.assertIn('Remera Básica Escote V', texto)


class CotizadorEnvioGeorefTests(BaseTiendaTestCase):
    """5) Cotizador de envíos /api/cotizar-envio/ con mock de Georef y fallback."""

    @patch('tienda.views.requests.get')
    def test_cotizar_envio_con_mock_georef(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            'localidades': [{
                'id': '62007040',
                'nombre': 'San Carlos de Bariloche',
                'provincia': {'nombre': 'Río Negro'},
            }]
        }
        mock_get.return_value = mock_resp

        res = self.client.get('/api/cotizar-envio/?cp=8400')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['georef_validado'])
        self.assertEqual(data['localidad'], 'San Carlos de Bariloche')
        self.assertEqual(data['provincia'], 'Río Negro')
        self.assertEqual(data['zona'], 5)
        self.assertEqual(data['zona_nombre'], 'Patagonia')
        self.assertGreater(len(data['opciones']), 0)

    @patch('tienda.views.requests.get', side_effect=requests.Timeout('timeout simulado'))
    def test_cotizar_envio_fallback_si_georef_falla(self, _mock_get):
        res = self.client.get('/api/cotizar-envio/?cp=6720')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertFalse(data['georef_validado'])
        self.assertEqual(data['fuente'], 'tarifario')
        ids_opciones = [o['id'] for o in data['opciones']]
        self.assertIn('entrega_local', ids_opciones)

    def test_cotizar_envio_cp_invalido_devuelve_400(self):
        res = self.client.get('/api/cotizar-envio/?cp=99')
        self.assertEqual(res.status_code, 400)


class AsistenteIAChatTests(BaseTiendaTestCase):
    """6) Chat IA /api/chat/ con fallback determinístico y multi-consulta."""

    @patch('tienda.views.requests.get', side_effect=requests.Timeout('sin red en test'))
    @patch.dict(os.environ, {'GEMINI_API_KEY': ''})
    def test_chat_fallback_deterministico_multiconsulta(self, _mock_get):
        res = self.client.post(
            '/api/chat/',
            data=json.dumps({
                'message': '¿Tienen buzo oversize en negro talle M y cuánto sale el envío a código postal 6720?'
            }),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['fuente'], 'fallback_local')
        self.assertIn('BUZO CANGURO OVERSIZE', data['reply'])
        self.assertNotIn('[[VER:', data['reply'])
        self.assertIn('6720', data['reply'])
        self.assertIn('GRATIS', data['reply'])
        self.assertGreaterEqual(len(data['productos']), 1)
        self.assertLessEqual(len(data['productos']), 4)

    @patch.dict(os.environ, {'GEMINI_API_KEY': ''})
    def test_chat_devuelve_tarjetas_productos_con_imagen_y_url(self):
        self.prod_remera.imagen_archivo = 'productos/remera_local.jpg'
        self.prod_remera.save(update_fields=['imagen_archivo'])

        res = self.client.post(
            '/api/chat/',
            data=json.dumps({'message': '¿Tienen remera básica escote v?'}),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn('productos', data)
        self.assertGreaterEqual(len(data['productos']), 1)
        self.assertLessEqual(len(data['productos']), 4)

        tarjeta = next((p for p in data['productos'] if p['id'] == self.prod_remera.id), None)
        self.assertIsNotNone(tarjeta)
        self.assertEqual(tarjeta['nombre'], 'Remera Básica Escote V')
        self.assertEqual(tarjeta['precio'], 12000)
        self.assertEqual(tarjeta['stock'], 15)
        self.assertEqual(tarjeta['imagen'], '/media/productos/remera_local.jpg')
        self.assertEqual(tarjeta['url'], f'/#producto-{self.prod_remera.id}')


class WhatsAppWebhookYSimuladorTests(BaseTiendaTestCase):
    """7) Webhook WhatsApp Meta Cloud API (GET/POST) y simulador web."""

    @patch.dict(os.environ, {'WHATSAPP_VERIFY_TOKEN': 'token_test_meta_2026'})
    def test_webhook_get_verificacion_meta(self):
        r_ok = self.client.get(
            '/api/webhook/whatsapp/?hub.mode=subscribe&hub.verify_token=token_test_meta_2026&hub.challenge=CHAL_999'
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.content.decode('utf-8'), 'CHAL_999')

        r_bad = self.client.get(
            '/api/webhook/whatsapp/?hub.mode=subscribe&hub.verify_token=INCORRECTO&hub.challenge=CHAL_999'
        )
        self.assertEqual(r_bad.status_code, 403)

    def test_webhook_post_consulta_stock_y_precio(self):
        meta_payload = {
            'object': 'whatsapp_business_account',
            'entry': [{
                'changes': [{
                    'value': {
                        'messages': [{
                            'from': '5492325590916',
                            'type': 'text',
                            'text': {'body': 'CONSULTA REMERA M'},
                        }]
                    }
                }]
            }],
        }
        res = self.client.post(
            '/api/webhook/whatsapp/',
            data=json.dumps(meta_payload),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['intent'], 'consulta_producto')
        self.assertIn('Remera Básica Escote V', data['reply'])
        self.assertIn('15 u. disponibles', data['reply'])

    def test_webhook_post_estado_pedido(self):
        pedido = Pedido.objects.create(subtotal=12000, total=12000, estado='Pagado')
        res = self.client.post(
            '/api/webhook/whatsapp/',
            data=json.dumps({'from': '5492325590916', 'message': f'PEDIDO #{pedido.pk}'}),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['intent'], 'estado_pedido')
        self.assertIn('Pagado', data['reply'])

    def test_simulador_whatsapp_devuelve_tarjetas_productos(self):
        self.prod_buzo.imagen1 = 'https://example.com/buzo.jpg'
        self.prod_buzo.save(update_fields=['imagen1'])

        csrf_client = Client(enforce_csrf_checks=True)
        r_page = csrf_client.get('/simulador-whatsapp/')
        self.assertEqual(r_page.status_code, 200)
        tok = csrf_client.cookies['csrftoken'].value

        res = csrf_client.post(
            '/api/simulador-whatsapp/',
            data=json.dumps({'message': 'Stock de buzos disponibles'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=tok,
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertNotIn('[[VER:', data['reply'])
        self.assertIn('productos', data)
        self.assertGreaterEqual(len(data['productos']), 1)
        self.assertLessEqual(len(data['productos']), 4)

        tarjeta = data['productos'][0]
        self.assertEqual(tarjeta['id'], self.prod_buzo.id)
        self.assertEqual(tarjeta['nombre'], 'Buzo Canguro Oversize')
        self.assertEqual(tarjeta['precio'], 32000)
        self.assertEqual(tarjeta['imagen'], 'https://example.com/buzo.jpg')
        self.assertEqual(tarjeta['url'], f'/#producto-{self.prod_buzo.id}')


class SeguridadCSRFYClubTests(BaseTiendaTestCase):
    """8) Verificación de protección CSRF en endpoints POST y flujo Club Aromoda."""

    def test_csrf_obligatorio_en_endpoints_post(self):
        csrf_client = Client(enforce_csrf_checks=True)
        r_home = csrf_client.get('/')
        self.assertEqual(r_home.status_code, 200)
        self.assertIn('csrftoken', csrf_client.cookies)
        token = csrf_client.cookies['csrftoken'].value

        # Sin X-CSRFToken deben ser rechazados con 403
        for url, payload in [
            ('/api/newsletter/', {'email': 'test@aromoda.com'}),
            ('/api/pedidos/', {'items': [{'id': self.prod_remera.id, 'qty': 1}]}),
            ('/api/chat/', {'message': 'Hola'}),
            ('/api/simulador-whatsapp/', {'message': 'MENU'}),
        ]:
            r_forb = csrf_client.post(url, data=json.dumps(payload), content_type='application/json')
            self.assertEqual(r_forb.status_code, 403, f'{url} debería exigir CSRF')

        # Con X-CSRFToken válido debe responder 200
        r_ok = csrf_client.post(
            '/api/newsletter/',
            data=json.dumps({'email': 'csrf_ok@aromoda.com'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(r_ok.status_code, 200)

    def test_flujo_club_aromoda_con_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.get('/')

        # Registro
        r_reg = csrf_client.post(
            '/api/auth/registro/',
            data=json.dumps({
                'nombre': 'Lucía Gómez',
                'email': 'lucia@aromoda.test',
                'password': 'Password123',
                'telefono': '2325123456',
                'codigo_postal': '6720',
                'fecha_cumpleanos': '1996-08-20',
            }),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_client.cookies['csrftoken'].value,
        )
        self.assertEqual(r_reg.status_code, 200)

        # Perfil autenticado
        r_perf = csrf_client.get('/api/auth/perfil/')
        self.assertTrue(r_perf.json()['autenticado'])

        # Logout (usa token rotado tras login)
        r_out = csrf_client.post(
            '/api/auth/logout/',
            HTTP_X_CSRFTOKEN=csrf_client.cookies['csrftoken'].value,
        )
        self.assertEqual(r_out.status_code, 200)
        self.assertFalse(csrf_client.get('/api/auth/perfil/').json()['autenticado'])

        # Login nuevamente
        r_in = csrf_client.post(
            '/api/auth/login/',
            data=json.dumps({'email': 'lucia@aromoda.test', 'password': 'Password123'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_client.cookies['csrftoken'].value,
        )
        self.assertEqual(r_in.status_code, 200)
        self.assertEqual(r_in.json()['cliente']['email'], 'lucia@aromoda.test')


class ConfiguracionHeaderHeroTests(BaseTiendaTestCase):
    """9) Portada Hero y barra de anuncios editables desde Django Admin con fallback."""

    def test_home_renderiza_fallback_por_defecto_sin_configuracion(self):
        self.assertEqual(ConfiguracionHeader.objects.count(), 0)
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')
        self.assertIn('3 Y 6 CUOTAS SIN INTERÉS', html)
        self.assertIn('Nueva Temporada SS27', html)
        self.assertIn('Tu dosis diaria de estilo', html)
        self.assertIn('https://i.postimg.cc/6QqmqFpG/of.jpg', html)

    def test_home_renderiza_configuracion_header_e_imagen_hero_activa(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                buf = io.BytesIO()
                Image.new('RGB', (16, 10), color=(30, 30, 30)).save(buf, format='JPEG')
                archivo_img = SimpleUploadedFile(
                    'portada_invierno.jpg',
                    buf.getvalue(),
                    content_type='image/jpeg',
                )

                cfg = ConfiguracionHeader.objects.create(
                    barra_anuncio='HOT SALE AROMODA 20% OFF | ENVÍO SIN CARGO HOY',
                    etiqueta_hero='COLECCIÓN INVIERNO 2027',
                    titulo_hero='Elegancia urbana para todos tus días.',
                    subtitulo_hero='Descubrí los nuevos abrigos y tejidos seleccionados.',
                    texto_boton_primario='VER ABRIGOS',
                    texto_boton_secundario='FILTRAR PRENDAS',
                    activo=True,
                )
                img_hero = ImagenHero.objects.create(
                    configuracion=cfg,
                    imagen=archivo_img,
                    texto_alternativo='Portada Invierno Aromoda',
                    orden=1,
                    activo=True,
                )

                res = self.client.get('/')
                self.assertEqual(res.status_code, 200)
                html = res.content.decode('utf-8')

                self.assertIn('HOT SALE AROMODA 20% OFF', html)
                self.assertIn('ENVÍO SIN CARGO HOY', html)
                self.assertIn('COLECCIÓN INVIERNO 2027', html)
                self.assertIn('Elegancia urbana para todos tus días.', html)
                self.assertIn('Descubrí los nuevos abrigos y tejidos seleccionados.', html)
                self.assertIn('VER ABRIGOS', html)
                self.assertIn('FILTRAR PRENDAS', html)
                self.assertIn(img_hero.imagen.url, html)
                self.assertNotIn('https://i.postimg.cc/6QqmqFpG/of.jpg', html)
