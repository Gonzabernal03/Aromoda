import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('tienda', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='PerfilCliente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre_completo', models.CharField(max_length=150, verbose_name='Nombre completo')),
                ('email', models.EmailField(max_length=254, unique=True, verbose_name='Email')),
                ('telefono', models.CharField(blank=True, max_length=30, verbose_name='Teléfono / WhatsApp')),
                ('codigo_postal', models.CharField(max_length=4, verbose_name='Código postal')),
                ('fecha_cumpleanos', models.DateField(verbose_name='Fecha de cumpleaños')),
                ('edad', models.IntegerField(default=0, editable=False, verbose_name='Edad')),
                ('descuento_primera_compra_usado', models.BooleanField(default=False, verbose_name='10% OFF primera compra usado')),
                ('fecha_registro', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='perfil_cliente', to=settings.AUTH_USER_MODEL, verbose_name='Usuario')),
            ],
            options={
                'verbose_name': 'Clienta',
                'verbose_name_plural': 'Clientas (Club Aromoda)',
                'ordering': ['-fecha_registro'],
            },
        ),
        migrations.CreateModel(
            name='PedidoCliente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('items_json', models.JSONField(blank=True, default=list, verbose_name='Detalle de prendas')),
                ('subtotal', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('descuento_aplicado', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('costo_envio', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('total', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('metodo_envio', models.CharField(blank=True, max_length=100)),
                ('codigo_postal_envio', models.CharField(blank=True, max_length=8)),
                ('estado', models.CharField(choices=[('Pendiente WhatsApp', 'Pendiente WhatsApp'), ('Pagado', 'Pagado'), ('Enviado', 'Enviado'), ('Cancelado', 'Cancelado')], default='Pendiente WhatsApp', max_length=30)),
                ('fecha_pedido', models.DateTimeField(auto_now_add=True)),
                ('cliente', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pedidos', to='tienda.perfilcliente', verbose_name='Clienta')),
            ],
            options={
                'verbose_name': 'Pedido',
                'verbose_name_plural': 'Pedidos de clientas',
                'ordering': ['-fecha_pedido'],
            },
        ),
    ]
