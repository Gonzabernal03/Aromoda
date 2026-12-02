from django.db import migrations


class Migration(migrations.Migration):
    """Renombra PedidoCliente -> Pedido conservando la tabla y los datos existentes."""

    dependencies = [
        ('tienda', '0004_producto_stock_minimo'),
    ]

    operations = [
        migrations.RenameModel(old_name='PedidoCliente', new_name='Pedido'),
    ]
