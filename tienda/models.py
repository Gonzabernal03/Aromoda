from datetime import date

from django.contrib.auth.models import User
from django.db import models
from django.utils.text import slugify


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Categoría")
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ['nombre']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    BADGE_CHOICES = [
        ('', 'Sin etiqueta'),
        ('NEW IN', 'NEW IN'),
        ('30% OFF', '30% OFF'),
        ('MÁS VENDIDO', 'MÁS VENDIDO'),
        ('AGOTADO', 'AGOTADO'),
    ]

    id = models.IntegerField(primary_key=True, verbose_name="ID Producto")
    nombre = models.CharField(max_length=200, verbose_name="Nombre")
    cat = models.CharField(max_length=100, verbose_name="Nombre Categoría (Texto)", default="Remeras")
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="productos",
        verbose_name="Categoría Relacionada"
    )
    precio = models.IntegerField(default=0, verbose_name="Precio ($)")
    precio_ant = models.IntegerField(default=0, blank=True, null=True, verbose_name="Precio Anterior ($)")
    badge = models.CharField(max_length=50, blank=True, null=True, verbose_name="Etiqueta / Badge")
    descripcion = models.TextField(blank=True, default='', verbose_name="Descripción")
    talles = models.CharField(
        max_length=150,
        default="S,M,L,XL",
        verbose_name="Talles",
        help_text="Separados por comas (ej: S,M,L,XL)"
    )
    colores = models.CharField(
        max_length=150,
        default="Único",
        verbose_name="Colores",
        help_text="Separados por comas (ej: Blanco,Negro,Verde)"
    )
    imagen_archivo = models.ImageField(
        upload_to='productos/',
        blank=True,
        null=True,
        verbose_name="Imagen Principal (Archivo local)"
    )
    imagen1 = models.URLField(max_length=600, blank=True, verbose_name="Imagen Principal (URL)")
    imagen2 = models.URLField(max_length=600, blank=True, verbose_name="Imagen Secundaria / Hover (URL)")
    stock = models.IntegerField(default=0, verbose_name="Stock disponible")
    stock_minimo = models.PositiveIntegerField(default=5, verbose_name="Stock mínimo de alerta")
    vendidos = models.IntegerField(default=0, verbose_name="Cantidad vendidos")
    activo = models.BooleanField(default=True, verbose_name="Activo en tienda")
    creado_el = models.DateTimeField(auto_now_add=True)
    actualizado_el = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ['id']

    def __str__(self):
        return f"#{self.id} {self.nombre} (${self.precio})"

    def save(self, *args, **kwargs):
        if self.categoria and not self.cat:
            self.cat = self.categoria.nombre
        elif self.categoria and self.cat != self.categoria.nombre:
            self.cat = self.categoria.nombre
        elif not self.categoria and self.cat:
            cat_obj = Categoria.objects.filter(nombre__iexact=self.cat).first()
            if cat_obj:
                self.categoria = cat_obj
        super().save(*args, **kwargs)

    @property
    def en_alerta(self):
        return self.stock <= self.stock_minimo

    @property
    def nivel_alerta_stock(self):
        if self.stock <= 0:
            return 'agotado'
        if self.stock <= self.stock_minimo:
            return 'critico'
        if self.stock_minimo > 0 and self.stock * 100 <= self.stock_minimo * 125:
            return 'preventivo'
        return 'ok'

    @property
    def imagen_principal_url(self):
        if self.imagen_archivo:
            try:
                return self.imagen_archivo.url
            except ValueError:
                pass
        return self.imagen1 or ""

    def to_dict(self):
        cat_slug = self.categoria.slug if self.categoria and self.categoria.slug else slugify(self.cat or "")
        imagen_principal = self.imagen_principal_url
        return {
            "id": self.id,
            "nombre": self.nombre,
            "cat": self.cat or (self.categoria.nombre if self.categoria else ""),
            "cat_slug": cat_slug,
            "categoria_slug": cat_slug,
            "categoria_id": self.categoria_id,
            "categoria_nombre": self.categoria.nombre if self.categoria else (self.cat or ""),
            "precio": self.precio,
            "precio_ant": self.precio_ant or 0,
            "badge": self.badge or "",
            "descripcion": self.descripcion,
            "talles": self.talles,
            "colores": self.colores,
            "imagen_archivo": self.imagen_archivo.url if self.imagen_archivo else "",
            "imagen1": imagen_principal,
            "imagen2": self.imagen2 or imagen_principal,
            "stock": self.stock,
            "stock_minimo": self.stock_minimo,
            "en_alerta": self.en_alerta,
            "nivel_alerta_stock": self.nivel_alerta_stock,
            "vendidos": self.vendidos,
        }


class SuscripcionNewsletter(models.Model):
    email = models.EmailField(unique=True, verbose_name="Email")
    fecha = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de suscripción")

    class Meta:
        verbose_name = "Suscripción a Newsletter"
        verbose_name_plural = "Suscripciones a Newsletter"
        ordering = ['-fecha']

    def __str__(self):
        return self.email


def calcular_edad(fecha_nacimiento, hoy=None):
    hoy = hoy or date.today()
    return hoy.year - fecha_nacimiento.year - (
        (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day)
    )


class PerfilCliente(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil_cliente', verbose_name="Usuario")
    nombre_completo = models.CharField(max_length=150, verbose_name="Nombre completo")
    email = models.EmailField(unique=True, verbose_name="Email")
    telefono = models.CharField(max_length=30, blank=True, verbose_name="Teléfono / WhatsApp")
    codigo_postal = models.CharField(max_length=4, verbose_name="Código postal")
    fecha_cumpleanos = models.DateField(verbose_name="Fecha de cumpleaños")
    edad = models.IntegerField(default=0, editable=False, verbose_name="Edad")
    descuento_primera_compra_usado = models.BooleanField(default=False, verbose_name="10% OFF primera compra usado")
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de registro")

    class Meta:
        verbose_name = "Clienta"
        verbose_name_plural = "Clientas (Club Aromoda)"
        ordering = ['-fecha_registro']

    def save(self, *args, **kwargs):
        if self.fecha_cumpleanos:
            self.edad = calcular_edad(self.fecha_cumpleanos)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre_completo} <{self.email}>"


class Cupon(models.Model):
    codigo = models.CharField(max_length=40, unique=True, verbose_name="Código")
    porcentaje = models.PositiveIntegerField(default=10, verbose_name="Descuento (%)")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    fecha_vencimiento = models.DateField(null=True, blank=True, verbose_name="Vence el")
    usos_maximos = models.PositiveIntegerField(
        null=True, blank=True, verbose_name="Usos máximos",
        help_text="Vacío = usos ilimitados"
    )
    usos_actuales = models.PositiveIntegerField(default=0, verbose_name="Usos registrados")

    class Meta:
        verbose_name = "Cupón"
        verbose_name_plural = "Cupones"
        ordering = ['codigo']

    def save(self, *args, **kwargs):
        self.codigo = (self.codigo or '').strip().upper()
        super().save(*args, **kwargs)

    def motivo_invalido(self, hoy=None):
        """Devuelve None si el cupón es usable, o un mensaje explicando por qué no."""
        hoy = hoy or date.today()
        if not self.activo:
            return 'El cupón no está activo.'
        if self.fecha_vencimiento and self.fecha_vencimiento < hoy:
            return 'El cupón está vencido.'
        if self.usos_maximos is not None and self.usos_actuales >= self.usos_maximos:
            return 'El cupón alcanzó su límite de usos.'
        return None

    def __str__(self):
        return f"{self.codigo} ({self.porcentaje}% OFF)"


class Pedido(models.Model):
    ESTADOS = [
        ('Pendiente WhatsApp', 'Pendiente WhatsApp'),
        ('Pagado', 'Pagado'),
        ('Enviado', 'Enviado'),
        ('Cancelado', 'Cancelado'),
    ]

    cliente = models.ForeignKey(
        PerfilCliente, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='pedidos', verbose_name="Clienta"
    )
    items_json = models.JSONField(default=list, blank=True, verbose_name="Detalle de prendas")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    descuento_aplicado = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_envio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    metodo_envio = models.CharField(max_length=100, blank=True)
    codigo_postal_envio = models.CharField(max_length=8, blank=True)
    estado = models.CharField(max_length=30, choices=ESTADOS, default='Pendiente WhatsApp')
    cupon_codigo = models.CharField(max_length=40, blank=True, verbose_name="Cupón aplicado")
    fecha_pedido = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos de clientas"
        ordering = ['-fecha_pedido']

    def resumen_items(self):
        partes = []
        for it in (self.items_json or []):
            partes.append(
                f"{it.get('qty', 1)}x {it.get('name', '')} ({it.get('size', '')}/{it.get('color', '')})"
            )
        return ", ".join(partes)

    def __str__(self):
        return f"Pedido #{self.pk} - ${self.total}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='items', verbose_name="Pedido")
    producto = models.ForeignKey(
        Producto, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='items_pedido', verbose_name="Producto"
    )
    nombre_producto = models.CharField(max_length=200, verbose_name="Producto (al momento de la compra)")
    talle = models.CharField(max_length=30, blank=True, verbose_name="Talle")
    color = models.CharField(max_length=50, blank=True, verbose_name="Color")
    cantidad = models.PositiveIntegerField(default=1, verbose_name="Cantidad")
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Precio unitario")

    class Meta:
        verbose_name = "\u00cdtem de pedido"
        verbose_name_plural = "\u00cdtems del pedido"

    @property
    def subtotal(self):
        return (self.precio_unitario or 0) * self.cantidad

    def __str__(self):
        return f"{self.cantidad}x {self.nombre_producto}"


class ConfiguracionHeader(models.Model):
    barra_anuncio = models.CharField(
        max_length=400,
        default=(
            '3 Y 6 CUOTAS SIN INTERÉS | ENVÍOS A TODO EL PAÍS | '
            'ENVÍO GRATIS EN COMPRAS A PARTIR DE $80.000 | '
            '¡SUMATE AL CLUB AROMODA Y RECIBÍ 10% OFF EN TU PRIMERA COMPRA!'
        ),
        verbose_name='Barra de anuncios superior',
        help_text='Podés escribir un anuncio o varios separados por "|" para que roten automáticamente.',
    )
    etiqueta_hero = models.CharField(
        max_length=120,
        default='Nueva Temporada SS27',
        verbose_name='Etiqueta superior (Hero)',
    )
    titulo_hero = models.CharField(
        max_length=200,
        default='Tu dosis diaria de estilo empieza aquí.',
        verbose_name='Título principal (Hero)',
    )
    subtitulo_hero = models.TextField(
        blank=True,
        default='Prendas con diseño, calce perfecto y la calidad que buscás para tu día a día.',
        verbose_name='Subtítulo (Hero)',
    )
    texto_boton_primario = models.CharField(
        max_length=80,
        default='Ver Colección SS27',
        verbose_name='Texto botón primario',
    )
    texto_boton_secundario = models.CharField(
        max_length=80,
        blank=True,
        default='Explorar Categorías',
        verbose_name='Texto botón secundario',
    )
    activo = models.BooleanField(default=True, verbose_name='Configuración activa')
    actualizado_el = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Configuración de Portada y Header'
        verbose_name_plural = 'Configuración de Portada y Header'
        ordering = ['-actualizado_el', '-id']

    @property
    def anuncios_lista(self):
        return [a.strip() for a in (self.barra_anuncio or '').split('|') if a.strip()]

    def __str__(self):
        estado = 'Activa' if self.activo else 'Inactiva'
        return f"Portada: {self.titulo_hero[:45]} ({estado})"


class ImagenHero(models.Model):
    configuracion = models.ForeignKey(
        ConfiguracionHeader,
        on_delete=models.CASCADE,
        related_name='imagenes',
        verbose_name='Configuración de portada',
    )
    imagen = models.ImageField(
        upload_to='hero/',
        verbose_name='Imagen de portada',
    )
    texto_alternativo = models.CharField(
        max_length=180,
        blank=True,
        default='',
        verbose_name='Texto alternativo (opcional)',
    )
    orden = models.PositiveIntegerField(default=0, verbose_name='Orden')
    activo = models.BooleanField(default=True, verbose_name='Activo')

    class Meta:
        verbose_name = 'Imagen de Portada (Hero)'
        verbose_name_plural = 'Imágenes de Portada (Hero)'
        ordering = ['orden', 'id']

    def __str__(self):
        return f"Imagen Hero #{self.pk or 'nueva'} (orden {self.orden})"
