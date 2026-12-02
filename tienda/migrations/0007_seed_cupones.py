from django.db import migrations

CUPONES_INICIALES = [
    ('AROMODA10', 10),
    ('CLUB10', 10),
    ('BIENVENIDA', 10),
    ('MARKOVA10', 10),
    ('DESCUENTO10', 10),
    ('SS27', 10),
]


def cargar_cupones(apps, schema_editor):
    Cupon = apps.get_model('tienda', 'Cupon')
    for codigo, porcentaje in CUPONES_INICIALES:
        Cupon.objects.get_or_create(
            codigo=codigo,
            defaults={'porcentaje': porcentaje, 'activo': True},
        )


def revertir_cupones(apps, schema_editor):
    Cupon = apps.get_model('tienda', 'Cupon')
    Cupon.objects.filter(codigo__in=[c for c, _ in CUPONES_INICIALES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('tienda', '0006_cupon_pedido_cupon_codigo_itempedido'),
    ]

    operations = [
        migrations.RunPython(cargar_cupones, revertir_cupones),
    ]
