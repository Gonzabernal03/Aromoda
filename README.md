# 👗 AROMODA — Plataforma E-Commerce Full-Stack
### Trabajo Final Individual (TF)

---

## 🌐 Demo en Producción (Render)

* **Tienda Oficial en vivo:** [https://aromoda.onrender.com](https://aromoda.onrender.com)
* **WhatsApp Bot Interactivo:** [https://aromoda.onrender.com/simulador-whatsapp/](https://aromoda.onrender.com/simulador-whatsapp/)
* **Panel de Administración (Django Admin):** [https://aromoda.onrender.com/admin/](https://aromoda.onrender.com/admin/)

> **Nota sobre el tiempo de carga inicial:** La demo está alojada en el **plan gratuito de Render**, el cual suspende la instancia tras unos minutos de inactividad. Si el servicio estuvo en reposo, la primera visita puede demorar **~45 segundos** en despertar; una vez activo, la navegación responde de inmediato.

---

## 📌 Información Institucional

* **Proyecto:** Plataforma Web de Comercio Electrónico y Gestión de Catálogo — *AROMODA*
* **Tipo de Entrega:** Trabajo Final Individual (TF)
* **Autor:** Gonzalo Bernal
* **Stack Principal:** Python · Django · PostgreSQL 16 (Render / Docker) / SQLite (Local) · `dj-database-url` · WhiteNoise · Gunicorn · Pillow · HTML5 / CSS3 / JavaScript (ES6+)
* **Año:** 2026

---

## 📖 Descripción del Proyecto y Arquitectura

**AROMODA** es una plataforma de comercio electrónico full-stack desarrollada para un emprendimiento real de indumentaria femenina con base en San Andrés de Giles (Buenos Aires, Argentina, CP `6720`). El sistema digitaliza el catálogo de prendas, permite administrar la portada y las fotos desde Django Admin sin tocar código, controla el inventario con alertas proactivas y validación transaccional de stock, cotiza envíos con validación geográfica en vivo y ofrece atención automatizada omnicanal mediante Inteligencia Artificial y WhatsApp Business.

### Arquitectura (Django MVT + Capa de Servicios)

```text
┌──────────────────────────────────────────────────────────────────────┐
│                         CLIENTE / NAVEGADOR                          │
│     Templates Django · static/css/style.css · static/js/script.js    │
│      (Grilla responsive · Tarjetas clicables · CSRF X-CSRFToken)     │
└──────────────────────────────────▲───────────────────────────────────┘
                                   │ HTTP / JSON / CSV
┌──────────────────────────────────▼───────────────────────────────────┐
│                  BACKEND DJANGO (aromoda_web / tienda)               │
│  ┌──────────────┐  ┌──────────────────────────┐  ┌────────────────┐  │
│  │  views.py    │─▶│   tienda/services/       │  │   admin.py     │  │
│  │  urls.py     │  │   • ai_service.py        │  │  Django Admin  │  │
│  │  (API + MVT) │  │   • whatsapp_service.py  │  │  personalizado │  │
│  └──────┬───────┘  └────────────┬─────────────┘  └───────┬────────┘  │
│         └───────────────────────┼────────────────────────┘           │
│                                 ▼                                    │
│            ORM Django (models.py) · @transaction.atomic              │
└──────────────────────────────────▲───────────────────────────────────┘
                                   │
        ┌──────────────────────────┴──────────────────────────┐
        ▼                                                     ▼
┌──────────────────────┐                          ┌───────────────────────┐
│  BASES DE DATOS      │                          │  APIs EXTERNAS        │
│  • PostgreSQL        │                          │  • Argentina Georef   │
│    (Render / Docker) │                          │  • Google Gemini API  │
│  • SQLite 3 (Local)  │                          │  • Meta WhatsApp API  │
└──────────────────────┘                          │  • MiCorreo (opcional)│
                                                  └───────────────────────┘
```

### Estructura Real del Repositorio

```text
aromoda-web/
├── aromoda_web/
│   ├── settings.py               # Entorno, DATABASE_URL (Render), DB híbrida, WhiteNoise y MEDIA
│   ├── urls.py                   # Enrutamiento (/admin/, favicon, tienda.urls, static/media)
│   └── wsgi.py                   # Punto de entrada WSGI (Gunicorn)
├── tienda/
│   ├── management/commands/
│   │   └── cargar_productos.py   # Seed inicial desde products_seed.json
│   ├── migrations/               # 0001_initial a 0008_configuracionheader_imagenhero
│   ├── services/
│   │   ├── ai_service.py         # Asistente IA (Gemini + catálogo real + tarjetas + fallback)
│   │   └── whatsapp_service.py   # Motor WhatsApp (Meta Cloud API + comandos BD + tarjetas + IA)
│   ├── admin.py                  # Admin con edición de Hero, previews, alertas de stock, inlines y CSV
│   ├── models.py                 # Categoria, Producto, Cupon, Pedido, ItemPedido, PerfilCliente, ConfiguracionHeader, ImagenHero
│   ├── tests.py                  # Batería de 23 tests automatizados
│   ├── urls.py                   # Rutas web y endpoints REST
│   └── views.py                  # Vistas MVT, APIs transaccionales, CSV, Georef, IA y WhatsApp
├── templates/
│   ├── index.html                # Storefront principal (Hero dinámico, grilla fija, carrito y chat IA)
│   ├── simulador-whatsapp.html   # Interfaz WhatsApp Bot con consultas frecuentes y tarjetas clicables
│   └── *.html                    # Páginas institucionales (cuidado, talles, historia, devoluciones, nosotros)
├── static/
│   ├── css/style.css             # Hoja de estilos consolidada y optimizada para mobile
│   ├── img/favicon.svg           # Favicon vectorial minimalista con monograma AM
│   └── js/script.js              # Catálogo, stock dinámico en modal/carrito, checkout, CSRF y chat IA
├── media/.gitkeep                # Directorio para imágenes locales subidas (productos y portada Hero)
├── products_seed.json            # Catálogo semilla de productos
├── build.sh                      # Script de build automatizado para Render
├── Dockerfile                    # Imagen Python 3.12-slim
├── docker-compose.yml            # Orquestación local PostgreSQL 16 + Django Web
├── requirements.txt              # Dependencias exactas de Python
├── .env.example                  # Plantilla documentada de variables de entorno (sin secretos)
├── .gitattributes                # Garantiza finales de línea LF en scripts .sh
└── .gitignore                    # Reglas de exclusión para Python, Django, Docker e IDEs
```

---

## ✨ Funcionalidades Implementadas

* **Header Promocional y Portada Hero 100% Editables desde Django Admin:** Modelos `ConfiguracionHeader` e `ImagenHero` (`TabularInline` con miniaturas previas, orden y estado activo). Permite modificar en caliente la barra superior de anuncios (con rotación automática separando mensajes con `|`), los textos y botones del Hero y sus imágenes de fondo (1 imagen fija o 2+ con transición suave *crossfade*), manteniendo un fallback automático si no hay configuración creada.
* **Catálogo en Grilla Fija Responsive y Control Real de Stock:** Vista en grilla fija optimizada para escritorio (`4` columnas), tablet (`3` columnas) y celulares de `360px`–`430px` (`2` columnas, sin desborde horizontal y con drawer de carrito desacoplado), buscador en vivo, filtros dinámicos desde la tabla `Categoria`, selector de cantidad en el modal y en el carrito enlazado en tiempo real al stock disponible en base de datos, y **favicon propio `AM`** (`static/img/favicon.svg`).
* **Gestión Dinámica de Imágenes de Productos (`Pillow` + `ImageField`):** El modelo `Producto` soporta subida de imágenes locales (`imagen_archivo = ImageField(upload_to='productos/')`) conviviendo con las URLs externas del catálogo semilla, con vista previa en `/admin/`.
* **Asistente IA y WhatsApp Bot con Tarjetas Visuales Clicables:** `POST /api/chat/` (Google Gemini + respaldo determinístico local) y el **WhatsApp Bot** (`/simulador-whatsapp/` + webhook `GET/POST /api/webhook/whatsapp/` compatible con Meta Cloud API) comparten un motor modular en `tienda/services/`. Ambos detectan las prendas mencionadas y devuelven **tarjetas visuales clicables** (hasta 4 por respuesta) con foto real, nombre, precio y estado de stock que llevan directo al modal de compra del producto (`/#producto-<id>`).
* **Sistema de Alertas Proactivas de Stock:** Campo `stock_minimo` (default `5`), propiedades `en_alerta` y `nivel_alerta_stock` (`agotado`, `critico`, `preventivo <= 125%`, `ok`), badges de color y filtro lateral en Django Admin, más el endpoint `GET /api/alertas-stock/`.
* **Pedidos Transaccionales, Stock y Cupones en Servidor:** Modelos `Pedido`, `ItemPedido` y `Cupon` (6 cupones precargados). `POST /api/pedidos/` opera con `@transaction.atomic` y `select_for_update()`: valida disponibilidad (devuelve `HTTP 400` con rollback y frena el paso a WhatsApp si falta stock), toma los precios reales desde la base de datos, valida cupones en servidor y descuenta stock con expresiones `F()`.
* **Seguridad Operativa (CSRF) y Club Aromoda:** Todos los endpoints `POST` propios del frontend exigen token CSRF (`X-CSRFToken` enviado dinámicamente desde `static/js/script.js`). El Club Aromoda implementa registro, login, logout, perfil, 10% OFF de primera compra e historial de pedidos sobre `django.contrib.auth` + `PerfilCliente`.
* **Exportación Real a CSV Compatible con Excel:** Endpoints `GET /api/exportar-productos/` y `GET /api/exportar-pedidos/` más acciones masivas en Django Admin, codificados en `utf-8-sig` (con BOM único y delimitador `;`) para respetar acentos y `ñ` en Excel.
* **Cotizador de Envíos en Vivo con Argentina Georef:** `GET /api/cotizar-envio/?cp=...` consulta en tiempo real la API pública de Argentina Georef (`datos.gob.ar`, timeout `3.5s` y fallback local), validando localidad/provincia y calculando tarifas por zona (`1..5`), entrega local sin cargo en CP `6720` y envío gratis desde \$80.000.

---

## 🌐 Rutas Web y Endpoints de la API

### Páginas Web (MVT)

| Ruta | Descripción |
| :--- | :--- |
| `/` | Storefront oficial (Hero editable, grilla fija, filtros, carrito, checkout, Club y chat IA) |
| `/simulador-whatsapp/` | Interfaz interactiva de **WhatsApp Bot** con consultas frecuentes y tarjetas de prendas |
| `/admin/` | Panel de administración personalizado de Django |
| `/sobre-nosotros/` · `/nuestra-historia/` · `/guia-talle/` · `/consejos-cuidado/` · `/politicas-devolucion/` | Páginas institucionales |

### Endpoints API

| Método | Endpoint | CSRF | Descripción |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/productos/` | — | Lista productos activos (`?cat=<slug>`, `?q=<texto>`) |
| `GET` | `/api/categorias/` | — | Lista categorías registradas en BD |
| `GET` | `/api/alertas-stock/` | — | Productos en nivel crítico/agotado (`<= 100%`) y preventivo (`<= 125%`) |
| `GET` | `/api/cupones/validar/?codigo=...` | — | Valida un código de cupón en el servidor |
| `POST` | `/api/pedidos/` *(alias: `/api/pedidos/registrar/`)* | ✅ | Crea `Pedido` + `ItemPedido` con `@transaction.atomic`, valida y descuenta stock |
| `GET` | `/api/exportar-productos/` | — | Descarga catálogo completo en CSV (`utf-8-sig` con BOM para Excel) |
| `GET` | `/api/exportar-pedidos/` | — | Descarga historial de pedidos en CSV (`utf-8-sig` con BOM para Excel) |
| `GET` | `/api/cotizar-envio/?cp=...` | — | Valida destino en vivo con Georef y calcula tarifas por zona |
| `POST` | `/api/chat/` *(alias: `/api/asistente-ia/`)* | ✅ | Asistente IA (Gemini + catálogo real + tarjetas clicables + fallback) |
| `POST` | `/api/newsletter/` | ✅ | Registra suscripción al newsletter |
| `POST` | `/api/auth/registro/` · `/login/` · `/logout/` | ✅ | Autenticación de clientas del Club Aromoda (`django.contrib.auth`) |
| `GET` | `/api/auth/perfil/` | — | Estado de sesión, datos de clienta e historial de pedidos |
| `GET/POST` | `/api/webhook/whatsapp/` | Externo | Verificación Meta (`hub.challenge`) y recepción de mensajes entrantes |
| `POST` | `/api/simulador-whatsapp/` | ✅ | Endpoint interno de `/simulador-whatsapp/` (devuelve respuesta + tarjetas) |

---

## ☁️ Despliegue en Producción (Render)

El proyecto está configurado para desplegarse como **Web Service Python** junto a una base **PostgreSQL** en Render:

* **Build Command:** `bash build.sh`  
  Ejecuta con `set -o errexit`: instalación de `requirements.txt`, `collectstatic --no-input` para WhiteNoise, `migrate`, carga automática del catálogo semilla **únicamente si la tabla `Producto` está vacía**, y creación idempotente del superusuario si están definidas las variables `DJANGO_SUPERUSER_*`.
* **Start Command:**
  ```bash
  gunicorn aromoda_web.wsgi:application --bind 0.0.0.0:$PORT
  ```
* **Base de datos y seguridad automática (`aromoda_web/settings.py`):**
  * Si existe `DATABASE_URL`, conecta a PostgreSQL mediante `dj-database-url` (`conn_max_age=600`, `conn_health_checks=True`).
  * Detecta automáticamente `RENDER_EXTERNAL_HOSTNAME` para incorporar el dominio `.onrender.com` en `ALLOWED_HOSTS` y `https://<dominio>` en `CSRF_TRUSTED_ORIGINS` junto a `SECURE_PROXY_SSL_HEADER`.
  * **WhiteNoise** (`CompressedStaticFilesStorage`) sirve los archivos estáticos comprimidos con `DEBUG=False`.

### Variables de Entorno en Render (valores de ejemplo)

| Variable | Ejemplo (sin secretos reales) | Descripción |
| :--- | :--- | :--- |
| `PYTHON_VERSION` | `3.12.7` | Versión de Python del entorno de ejecución |
| `SECRET_KEY` | `clave-secreta-larga-generada-en-render` | Clave criptográfica obligatoria cuando `DEBUG=False` |
| `DEBUG` | `False` | Desactiva el modo depuración en producción |
| `DATABASE_URL` | `postgresql://user:pass@dpg-xxxx-a/aromoda` | *Internal Database URL* provista por Render PostgreSQL |
| `GEMINI_API_KEY` | `AIzaSy...` *(opcional)* | API Key de Google Gemini; si se omite, activa el respaldo local |
| `WHATSAPP_VERIFY_TOKEN` | `token_verificacion_meta_ejemplo` | Token propio para validar `GET /api/webhook/whatsapp/` |
| `DJANGO_SUPERUSER_USERNAME` | `admin` | Usuario administrador creado en `build.sh` |
| `DJANGO_SUPERUSER_EMAIL` | `admin@ejemplo.com` | Email del superusuario inicial |
| `DJANGO_SUPERUSER_PASSWORD` | ` ReemplazarPorPasswordSegura123!` | Contraseña del superusuario inicial |

*(Para desarrollo local o Docker, consultá también las variables de [.env.example](.env.example)).*

---

## 🚀 Guía de Ejecución Local Reproducible

### Modo 1: Ejecución con Docker Compose (**PostgreSQL 16** + WhiteNoise)

1. **Crear `.env` a partir de la plantilla** y definir `SECRET_KEY`, `DB_NAME`, `DB_USER` y `DB_PASSWORD`:
   ```bash
   cp .env.example .env
   ```
   *(En Windows PowerShell: `Copy-Item .env.example .env`)*

2. **Construir y levantar PostgreSQL 16 + Django:**
   ```bash
   docker compose up -d --build
   ```
   El contenedor `web` activa `USE_POSTGRES=True` y `DB_HOST=db`, espera el `healthcheck` de PostgreSQL, ejecuta las migraciones (`0001` a `0008`), carga `products_seed.json` y corre `collectstatic --noinput`.

3. **Crear el superusuario de Django Admin:**
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

4. **Accesos locales:**
   * Tienda: `http://localhost:8000/`
   * WhatsApp Bot: `http://localhost:8000/simulador-whatsapp/`
   * Admin: `http://localhost:8000/admin/`

5. **Detener contenedores:**
   ```bash
   docker compose down
   ```

---

### Modo 2: Ejecución Local Directa (**SQLite 3** + `.venv`)

1. **Crear y activar el entorno virtual:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   # En Linux / macOS: source .venv/bin/activate
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar `.env` para SQLite local:**
   ```env
   DEBUG=True
   SECRET_KEY=clave-desarrollo-local
   ALLOWED_HOSTS=localhost,127.0.0.1
   USE_POSTGRES=False
   ```

4. **Aplicar migraciones, cargar el catálogo semilla y crear superusuario:**
   ```bash
   python manage.py migrate
   python manage.py cargar_productos
   python manage.py createsuperuser
   ```

5. **Iniciar el servidor de desarrollo:**
   ```bash
   python manage.py runserver
   ```

---

## 🧪 Pruebas Automatizadas (`23/23` en verde)

La suite en `tienda/tests.py` cuenta actualmente con **23 tests automatizados pasando al 100%**, cubriendo:
1. Catálogo dinámico, categorías desde BD y filtros por categoría/búsqueda (`/api/productos/`).
2. Portada Hero y barra promocional editables desde Admin (`ConfiguracionHeader` + `ImagenHero`) y su fallback por defecto.
3. Pedidos transaccionales (`@transaction.atomic`): rechazo `HTTP 400` con rollback por falta de stock, descuento real de inventario, cálculo con precios reales de BD y validación de cupones.
4. Alertas proactivas de stock (`en_alerta`, niveles y `/api/alertas-stock/`).
5. Exportación CSV con BOM UTF-8 compatible con Excel (`/api/exportar-productos/`).
6. Cotizador de envíos con mock de Argentina Georef y fallback ante timeout (`/api/cotizar-envio/`).
7. Asistente IA (`/api/chat/`) en multi-consulta, generación de tarjetas visuales con imagen/URL y respaldo local.
8. Canal WhatsApp: verificación `GET` (`hub.challenge`), recepción `POST` estilo Meta Cloud API y tarjetas de prendas en `/api/simulador-whatsapp/`.
9. Protección estricta `CSRF` (`enforce_csrf_checks=True`) y flujo completo de registro/login/perfil/logout del Club Aromoda.

### Ejecutar la batería completa de tests

* **Localmente:**
  ```bash
  python manage.py test -v 2
  ```
* **En Docker:**
  ```bash
  docker compose exec web python manage.py test -v 2
  ```

---

*Desarrollado por **Gonzalo Bernal** — Trabajo Final Individual 2026.*
