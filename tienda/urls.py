from django.urls import path
from . import views

urlpatterns = [
    # Páginas principales
    path('', views.index_view, name='home'),
    path('index.html', views.index_view, name='index_html'),

    path('consejos-cuidado/', views.consejos_cuidado_view, name='consejos_cuidado'),
    path('consejos-cuidado.html', views.consejos_cuidado_view, name='consejos_cuidado_html'),

    path('guia-talle/', views.guia_talle_view, name='guia_talle'),
    path('guia-talle.html', views.guia_talle_view, name='guia_talle_html'),

    path('nuestra-historia/', views.nuestra_historia_view, name='nuestra_historia'),
    path('nuestra-historia.html', views.nuestra_historia_view, name='nuestra_historia_html'),

    path('politicas-devolucion/', views.politicas_devolucion_view, name='politicas_devolucion'),
    path('politicas-devolucion.html', views.politicas_devolucion_view, name='politicas_devolucion_html'),

    path('sobre-nosotros/', views.sobre_nosotros_view, name='sobre_nosotros'),
    path('sobre-nosotros.html', views.sobre_nosotros_view, name='sobre_nosotros_html'),
    path('simulador-whatsapp/', views.simulador_whatsapp_view, name='simulador_whatsapp'),

    # API endpoints
    path('api/productos/', views.api_productos, name='api_productos'),
    path('api/categorias/', views.api_categorias, name='api_categorias'),
    path('api/alertas-stock/', views.api_alertas_stock, name='api_alertas_stock'),
    path('api/cupones/validar/', views.api_cupones_validar, name='api_cupones_validar'),
    path('api/pedidos/', views.api_pedidos, name='api_pedidos'),
    path('api/exportar-productos/', views.api_exportar_productos, name='api_exportar_productos'),
    path('api/exportar-pedidos/', views.api_exportar_pedidos, name='api_exportar_pedidos'),
    path('api/newsletter/', views.api_newsletter, name='api_newsletter'),
    path('api/cotizar-envio/', views.api_cotizar_envio, name='api_cotizar_envio'),
    path('api/chat/', views.api_chat, name='api_chat'),
    path('api/asistente-ia/', views.api_asistente_ia, name='api_asistente_ia'),
    path('api/webhook/whatsapp/', views.api_webhook_whatsapp, name='api_webhook_whatsapp'),
    path('api/simulador-whatsapp/', views.api_simulador_whatsapp, name='api_simulador_whatsapp'),

    # Club Aromoda
    path('api/auth/registro/', views.api_auth_registro, name='api_auth_registro'),
    path('api/auth/login/', views.api_auth_login, name='api_auth_login'),
    path('api/auth/logout/', views.api_auth_logout, name='api_auth_logout'),
    path('api/auth/perfil/', views.api_auth_perfil, name='api_auth_perfil'),
    path('api/pedidos/registrar/', views.api_pedidos_registrar, name='api_pedidos_registrar'),
]
