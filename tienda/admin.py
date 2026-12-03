import csv
import io

from django.contrib import admin
from django.db.models import F
from django.http import HttpResponse
from django.utils.html import format_html

from .models import (
    Categoria, Producto, SuscripcionNewsletter, PerfilCliente,
    Pedido, ItemPedido, Cupon, ConfiguracionHeader, ImagenHero,
)


def _csv_response(nombre_archivo, encabezados, filas):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=';')
    writer.writerow(encabezados)
    for fila in filas:
        writer.writerow(fila)
    response = HttpResponse(
        buffer.getvalue().encode('utf-8-sig'),
        content_type='text/csv; charset=utf-8-sig',
    )
    response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}.csv"'
    return response


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'slug')
    search_fields = ('nombre',)
    prepopulated_fields = {'slug': ('nombre',)}


class AlertaStockFilter(admin.SimpleListFilter):
    title = 'estado de stock'
    parameter_name = 'alerta_stock'

    def lookups(self, request, model_admin):
        return [
            ('en_alerta', 'En alerta (Crítico / Agotado)'),
            ('agotado', 'Agotado (stock = 0)'),
            ('preventivo', 'Preventivo (<= 125% mínimo)'),
            ('ok', 'Stock saludable (> 125%)'),
        ]

    def queryset(self, request, queryset):
        val = self.value()
        if val == 'en_alerta':
            return queryset.filter(stock__lte=F('stock_minimo'))
        if val == 'agotado':
            return queryset.filter(stock__lte=0)
        if val == 'preventivo':
            return queryset.annotate(
                _stock_100=F('stock') * 100,
                _umbral_prev=F('stock_minimo') * 125,
            ).filter(
                stock__gt=F('stock_minimo'),
                _stock_100__lte=F('_umbral_prev'),
            )
        if val == 'ok':
            return queryset.annotate(
                _stock_100=F('stock') * 100,
                _umbral_prev=F('stock_minimo') * 125,
            ).filter(_stock_100__gt=F('_umbral_prev'))
        return queryset


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'preview_imagen', 'nombre', 'categoria', 'precio',
        'stock', 'stock_minimo', 'estado_stock', 'vendidos', 'badge', 'activo',
    )
    list_editable = ('precio', 'stock', 'stock_minimo', 'badge', 'activo')
    list_filter = (AlertaStockFilter, 'categoria', 'badge', 'activo')
    search_fields = ('nombre', 'descripcion', 'cat', 'categoria__nombre')
    readonly_fields = ('preview_imagen_detalle', 'estado_stock')
    ordering = ('id',)
    actions = ['exportar_a_csv']

    @admin.action(description='Exportar productos seleccionados a CSV (Excel)')
    def exportar_a_csv(self, request, queryset):
        filas = [
            [
                p.id, p.nombre, p.categoria.nombre if p.categoria else (p.cat or ''),
                p.precio, p.precio_ant or 0, p.stock, p.stock_minimo,
                p.nivel_alerta_stock.upper(), p.vendidos, p.talles, p.colores,
                p.badge or '', 'Sí' if p.activo else 'No',
            ]
            for p in queryset.select_related('categoria')
        ]
        return _csv_response(
            'productos_aromoda',
            [
                'ID', 'Nombre', 'Categoría', 'Precio ($)', 'Precio Anterior ($)',
                'Stock', 'Stock Mínimo', 'Estado Stock', 'Vendidos',
                'Talles', 'Colores', 'Etiqueta', 'Activo',
            ],
            filas,
        )

    @admin.display(description='Alerta Stock')
    def estado_stock(self, obj):
        nivel = obj.nivel_alerta_stock
        estilos = {
            'agotado': ('#b91c1c', '#fee2e2', 'AGOTADO'),
            'critico': ('#c2410c', '#ffedd5', 'CRÍTICO'),
            'preventivo': ('#a16207', '#fef9c3', 'PREVENTIVO'),
            'ok': ('#15803d', '#dcfce7', 'OK'),
        }
        color, bg, label = estilos[nivel]
        return format_html(
            '<span style="display:inline-block;padding:3px 8px;border-radius:12px;'
            'font-size:11px;font-weight:700;color:{};background:{};white-space:nowrap;">{}</span>',
            color, bg, label,
        )

    @admin.display(description='Imagen')
    def preview_imagen(self, obj):
        url = obj.imagen_principal_url
        if url:
            return format_html(
                '<img src="{}" style="width:42px;height:42px;object-fit:cover;border-radius:4px;" />',
                url,
            )
        return '-'

    @admin.display(description='Vista previa actual')
    def preview_imagen_detalle(self, obj):
        url = obj.imagen_principal_url
        if url:
            origen = 'Archivo local' if obj.imagen_archivo else 'URL externa'
            return format_html(
                '<div><img src="{}" style="max-width:180px;max-height:180px;object-fit:cover;border-radius:6px;border:1px solid #ddd;" />'
                '<p style="margin:6px 0 0;font-size:12px;color:#666;">Origen: {}</p></div>',
                url,
                origen,
            )
        return 'Sin imagen cargada'


@admin.register(SuscripcionNewsletter)
class SuscripcionNewsletterAdmin(admin.ModelAdmin):
    list_display = ('email', 'fecha')
    search_fields = ('email',)
    ordering = ('-fecha',)


class MesCumpleanosFilter(admin.SimpleListFilter):
    title = 'mes de cumpleaños'
    parameter_name = 'mes_cumple'

    MESES = [
        (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
        (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
        (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
    ]

    def lookups(self, request, model_admin):
        return self.MESES

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(fecha_cumpleanos__month=self.value())
        return queryset


class PedidoClienteInline(admin.TabularInline):
    model = Pedido
    extra = 0
    fields = ('fecha_pedido', 'detalle', 'subtotal', 'descuento_aplicado', 'costo_envio', 'total', 'metodo_envio', 'estado')
    readonly_fields = ('fecha_pedido', 'detalle')
    show_change_link = True

    @admin.display(description='Prendas')
    def detalle(self, obj):
        return obj.resumen_items() if obj.pk else '-'


@admin.register(PerfilCliente)
class PerfilClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'email', 'telefono', 'codigo_postal', 'fecha_cumpleanos', 'edad',
                    'descuento_primera_compra_usado', 'fecha_registro')
    search_fields = ('nombre_completo', 'email', 'telefono', 'codigo_postal')
    list_filter = (MesCumpleanosFilter, 'codigo_postal', 'descuento_primera_compra_usado')
    readonly_fields = ('edad', 'fecha_registro')
    inlines = [PedidoClienteInline]
    actions = ['exportar_a_csv']

    @admin.action(description='Exportar seleccionadas a CSV (Excel)')
    def exportar_a_csv(self, request, queryset):
        filas = [
            [p.nombre_completo, p.email, p.telefono, p.codigo_postal, p.fecha_cumpleanos.strftime('%d/%m/%Y'),
             p.edad, 'Sí' if p.descuento_primera_compra_usado else 'No',
             p.fecha_registro.strftime('%d/%m/%Y %H:%M')]
            for p in queryset
        ]
        return _csv_response(
            'clientas_aromoda',
            ['Nombre completo', 'Email', 'Teléfono', 'Código postal', 'Cumpleaños', 'Edad',
             '10% OFF usado', 'Fecha de registro'],
            filas,
        )


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    fields = ('producto', 'nombre_producto', 'talle', 'color', 'cantidad', 'precio_unitario', 'subtotal_item')
    readonly_fields = ('subtotal_item',)
    autocomplete_fields = ('producto',)

    @admin.display(description='Subtotal')
    def subtotal_item(self, obj):
        return f"${obj.subtotal:,.0f}".replace(',', '.') if obj.pk else '-'


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'porcentaje', 'activo', 'fecha_vencimiento', 'usos_actuales', 'usos_maximos')
    list_editable = ('porcentaje', 'activo', 'fecha_vencimiento', 'usos_maximos')
    list_filter = ('activo',)
    search_fields = ('codigo',)
    readonly_fields = ('usos_actuales',)


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'fecha_pedido', 'total', 'cupon_codigo', 'metodo_envio', 'codigo_postal_envio', 'estado')
    list_editable = ('estado',)
    search_fields = ('id', 'cliente__nombre_completo', 'cliente__email', 'codigo_postal_envio', 'cupon_codigo')
    list_filter = ('estado', 'codigo_postal_envio', 'fecha_pedido')
    inlines = [ItemPedidoInline]
    actions = ['exportar_a_csv']

    @admin.action(description='Exportar seleccionados a CSV (Excel)')
    def exportar_a_csv(self, request, queryset):
        filas = [
            [p.pk, p.fecha_pedido.strftime('%d/%m/%Y %H:%M'),
             p.cliente.nombre_completo if p.cliente else 'Invitada',
             p.cliente.email if p.cliente else '',
             p.resumen_items(), p.subtotal, p.descuento_aplicado, p.costo_envio, p.total,
             p.metodo_envio, p.codigo_postal_envio, p.estado]
            for p in queryset.select_related('cliente')
        ]
        return _csv_response(
            'pedidos_aromoda',
            ['Pedido', 'Fecha', 'Clienta', 'Email', 'Prendas', 'Subtotal', 'Descuento', 'Envío', 'Total',
             'Método de envío', 'CP envío', 'Estado'],
            filas,
        )


class ImagenHeroInline(admin.TabularInline):
    model = ImagenHero
    extra = 1
    fields = ('preview_miniatura', 'imagen', 'texto_alternativo', 'orden', 'activo')
    readonly_fields = ('preview_miniatura',)

    @admin.display(description='Vista previa')
    def preview_miniatura(self, obj):
        if obj.pk and obj.imagen:
            try:
                return format_html(
                    '<img src="{}" style="width:90px;height:54px;object-fit:cover;border-radius:4px;border:1px solid #ddd;" />',
                    obj.imagen.url,
                )
            except ValueError:
                pass
        return '-'


@admin.register(ConfiguracionHeader)
class ConfiguracionHeaderAdmin(admin.ModelAdmin):
    list_display = ('id', 'titulo_hero', 'etiqueta_hero', 'cantidad_imagenes_activas', 'activo', 'actualizado_el')
    list_editable = ('activo',)
    list_filter = ('activo',)
    search_fields = ('barra_anuncio', 'etiqueta_hero', 'titulo_hero', 'subtitulo_hero')
    readonly_fields = ('actualizado_el',)
    inlines = [ImagenHeroInline]
    fieldsets = (
        ('Barra Superior de Anuncios', {
            'fields': ('barra_anuncio',),
        }),
        ('Portada Principal (Hero)', {
            'fields': (
                'etiqueta_hero',
                'titulo_hero',
                'subtitulo_hero',
                ('texto_boton_primario', 'texto_boton_secundario'),
            ),
        }),
        ('Estado', {
            'fields': ('activo', 'actualizado_el'),
        }),
    )

    @admin.display(description='Imágenes activas')
    def cantidad_imagenes_activas(self, obj):
        return obj.imagenes.filter(activo=True).count()
