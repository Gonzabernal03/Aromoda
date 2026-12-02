# 👗 AROMODA — Plataforma E-Commerce Full-Stack
### Trabajo Final Individual (TF)

---

## 📌 Información Institucional

* **Proyecto:** Plataforma Web de Comercio Electrónico y Gestión de Catálogo — *AROMODA*
* **Tipo de Entrega:** Trabajo Final Individual (TF)
* **Autor:** Gonzalo Bernal
* **Stack Principal:** Python · Django · PostgreSQL 16 (Docker) / SQLite (Local) · WhiteNoise · Gunicorn · Pillow · HTML5 / CSS3 / JavaScript (ES6+)
* **Año:** 2026

---

## 📖 Descripción del Proyecto y Arquitectura

**AROMODA** es una plataforma de comercio electrónico full-stack desarrollada para un emprendimiento real de indumentaria femenina con base en San Andrés de Giles (Buenos Aires, Argentina, CP `6720`). El sistema digitaliza el catálogo de prendas, controla el inventario con alertas proactivas y validación transaccional de stock, calcula envíos según ubicación validada en vivo y combina atención automatizada por Inteligencia Artificial y canal WhatsApp.

### Arquitectura (Django MVT + Capa de Servicios)

```text
┌──────────────────────────────────────────────────────────────────────┐
│                         CLIENTE / NAVEGADOR                          │
│     Templates Django · static/css/style.css · static/js/script.js    │
│           (Fetch API con protección CSRF X-CSRFToken)                │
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
│  • PostgreSQL 16     │                          │  • Argentina Georef   │
│    (Docker/Prod)     │                          │  • Google Gemini API  │
│  • SQLite 3 (Local)  │                          │  • Meta WhatsApp API  │
└──────────────────────┘                          │  • MiCorreo (opcional)│
                                                  └───────────────────────┘
```

### Estructura Real del Repositorio

```text
aromoda-web/
├── aromoda_web/
│   ├── settings.py               # Configuración por entorno, DB híbrida, WhiteNoise y MEDIA
│   ├── urls.py                   # Enrutamiento principal (/admin/, tienda.urls, static/media)
│   └── wsgi.py                   # Punto de entrada WSGI (Gunicorn)
├── tienda/
│   ├── management/commands/
│   │   └── cargar_productos.py   # Seed inicial desde products_seed.json
│   ├── migrations/               # 0001_initial a 0007_seed_cupones
│   ├── services/
│   │   ├── ai_service.py         # Asistente IA (Gemini + catálogo real + fallback local)
│   │   └── whatsapp_service.py   # Parser Meta Cloud API, comandos BD y router IA
│   ├── admin.py                  # Admin con previews, alertas de stock, inlines y CSV
│   ├── models.py                 # Categoria, Producto, Cupon, Pedido, ItemPedido, PerfilCliente, SuscripcionNewsletter
│   ├── tests.py                  # Batería de 19 tests automatizados
│   ├── urls.py                   # Rutas web y endpoints REST
│   └── views.py                  # Vistas MVT, APIs transaccionales, CSV, Georef, IA y WhatsApp
├── templates/
│   ├── index.html                # Storefront principal con categorías dinámicas y chat IA
│   ├── simulador-whatsapp.html   # Simulador interactivo de WhatsApp Business (CSRF)
│   └── *.html                    # Páginas institucionales (cuidado, talles, historia, devoluciones, nosotros)
├── static/
│   ├── css/style.css             # Hoja de estilos consolidada
│   └── js/script.js              # Lógica del catálogo, filtros, carrito, checkout, CSRF y chat
├── media/.gitkeep                # Directorio para imágenes locales subidas (ImageField)
├── products_seed.json            # Catálogo semilla de productos
├── Dockerfile                    # Imagen Python 3.12-slim
├── docker-compose.yml            # Orquestación PostgreSQL 16 + Django Web
├── requirements.txt              # Dependencias exactas de Python
├── .env.example                  # Plantilla documentada de variables de entorno (sin secretos)
└── .gitignore                    # Reglas de exclusión para Python, Django, Docker e IDEs
```

---

## ✨ Funcionalidades Implementadas

* **Catálogo Dinámico y Filtrado Real:** Los botones de categorías de la página principal se renderizan dinámicamente con `{% for categoria in categorias %}` desde la tabla `Categoria` de Django (`Buzos`, `Musculosas`, `Pantalones`, `Remeras`, `Shorts`, etc.). Cualquier alta o baja en `/admin/` impacta de inmediato en la web.
* **Carga Local de Imágenes (`Pillow` + `ImageField`):** El modelo `Producto` incluye `imagen_archivo = models.ImageField(upload_to='productos/', blank=True, null=True)` manteniendo compatibilidad con las URLs externas del seed. El Admin muestra miniaturas y vista previa con indicador de origen (*Archivo local* / *URL externa*).
* **Sistema de Alertas Proactivas de Stock:** Campo `stock_minimo` (default `5`), propiedad `en_alerta` y `nivel_alerta_stock` (`agotado`, `critico`, `preventivo <= 125%`, `ok`). Visualización con badges de color y filtro lateral en Django Admin, más el endpoint `GET /api/alertas-stock/`.
* **Pedidos Transaccionales, Stock y Cupones en Servidor:** Modelos normalizados `Pedido`, `ItemPedido` y `Cupon` (6 cupones precargados vía migración `0007_seed_cupones`). `POST /api/pedidos/` opera bajo `@transaction.atomic` con `select_for_update()`: valida stock (rechaza con `HTTP 400` y hace rollback sin avanzar a WhatsApp), recalcula precios desde la base de datos ignorando valores enviados por el cliente, valida cupones en servidor y descuenta stock real con expresiones `F()`.
* **Seguridad Operativa (CSRF) y Club Aromoda:** Todos los endpoints `POST` del frontend están protegidos por el middleware CSRF de Django (sin `@csrf_exempt`). `index_view` y `simulador_whatsapp_view` usan `@ensure_csrf_cookie`, y `static/js/script.js` envía `'X-CSRFToken'` dinámicamente. El Club Aromoda utiliza `django.contrib.auth` + `PerfilCliente` para registro, login, logout, perfil, 10% OFF en primera compra e historial de pedidos.
* **Exportación Real a CSV Compatible con Excel:** Endpoints `GET /api/exportar-productos/` y `GET /api/exportar-pedidos/` más acciones en Django Admin (`ProductoAdmin`, `PedidoAdmin`, `PerfilClienteAdmin`). Generan CSV con `csv.writer` (delimitador `;`) y exactamente un BOM UTF-8 (`text/csv; charset=utf-8-sig`) para conservar acentos y `ñ` en Excel.
* **Cotizador de Envíos en Vivo con Argentina Georef:** `GET /api/cotizar-envio/?cp=...` consulta en tiempo real la API oficial de Argentina Georef (`https://apis.datos.gob.ar/georef/api/localidades` y `/provincias`) con timeout corto (`3.5s`) y fallback local limpio, devolviendo localidad/provincia validada (`Georef ✓`), zona tarifaria (`1..5`), entrega local gratuita en CP `6720` y envío gratis desde \$80.000.
* **Asistente Virtual con IA (Google Gemini + Fallback):** Servicio desacoplado en `tienda/services/ai_service.py` expuesto en `POST /api/chat/`. Lee `GEMINI_API_KEY` exclusivamente desde entorno, inyecta el catálogo real activo desde BD (incluyendo stock exacto) y cotizaciones de envío por CP, responde consultas puntuales y multi-consulta sin volcar todo el catálogo y ofrece un fallback determinístico completo si no hay API key.
* **Canal WhatsApp (Checkout `wa.me` + Webhook Meta Cloud API + Simulador Web):** Conserva el cierre de pedido vía `wa.me` en el carrito, suma el webhook oficial `GET/POST /api/webhook/whatsapp/` (verificación `hub.challenge` con `WHATSAPP_VERIFY_TOKEN` desde entorno y procesamiento de payloads de Meta Cloud API como `CONSULTA REMERA M`, `STOCK BUZO`, `ENVIO 6720`, `PEDIDO #1` o consultas libres) e incluye el simulador visual interactivo en `/simulador-whatsapp/` conectado a `POST /api/simulador-whatsapp/` (protegido con CSRF).

---

## 🌐 Rutas Web y Endpoints de la API

### Páginas Web (MVT)

| Ruta | Descripción |
| :--- | :--- |
| `/` | Storefront principal (catálogo dinámico, filtros, carrito, checkout, Club y chat IA) |
| `/admin/` | Panel de administración personalizado de Django |
| `/simulador-whatsapp/` | Simulador visual interactivo del bot de WhatsApp Business |
| `/sobre-nosotros/` | Página institucional — Sobre Nosotros |
| `/nuestra-historia/` | Página institucional — Nuestra Historia |
| `/guia-talle/` | Guía interactiva de talles |
| `/consejos-cuidado/` | Consejos de cuidado de prendas |
| `/politicas-devolucion/` | Políticas de cambio y devolución |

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
| `POST` | `/api/chat/` *(alias: `/api/asistente-ia/`)* | ✅ | Asistente IA (Google Gemini + catálogo real + fallback determinístico) |
| `POST` | `/api/newsletter/` | ✅ | Registra suscripción al newsletter |
| `POST` | `/api/auth/registro/` | ✅ | Registro de clienta en Club Aromoda (`django.contrib.auth`) |
| `POST` | `/api/auth/login/` | ✅ | Inicio de sesión en Club Aromoda |
| `POST` | `/api/auth/logout/` | ✅ | Cierre de sesión |
| `GET` | `/api/auth/perfil/` | — | Estado de sesión, datos de clienta e historial de pedidos |
| `GET/POST` | `/api/webhook/whatsapp/` | Externo | Verificación Meta (`hub.challenge`) y recepción de mensajes entrantes |
| `POST` | `/api/simulador-whatsapp/` | ✅ | Endpoint interno usado por `/simulador-whatsapp/` |

---

## ⚙️ Variables de Entorno

El proyecto lee su configuración desde `.env` (ignorado por Git). Tomá [.env.example](.env.example) como plantilla:

| Variable | Obligatoria | Descripción |
| :--- | :---: | :--- |
| `DEBUG` | Sí | `True` en desarrollo local; `False` por defecto en producción |
| `SECRET_KEY` | Sí (`DEBUG=False`) | Clave criptográfica de Django (lanza error si falta en producción) |
| `ALLOWED_HOSTS` | Recomendada | Dominios permitidos separados por coma (ej: `localhost,127.0.0.1`) |
| `CSRF_TRUSTED_ORIGINS` | Producción HTTPS | Orígenes confiables separados por coma (ej: `https://tu-app.onrender.com`) |
| `USE_POSTGRES` | Sí | `True` para PostgreSQL (Docker/Producción) · `False` para SQLite local |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Con PostgreSQL | Credenciales y conexión de PostgreSQL 16 |
| `GEMINI_API_KEY` | Opcional | API Key de Google AI Studio. Si queda vacía, `/api/chat/` usa fallback determinístico |
| `WHATSAPP_VERIFY_TOKEN` | Para Webhook GET | Token de verificación para `GET /api/webhook/whatsapp/` (sin valor fijo en código) |
| `MICORREO_USER`, `MICORREO_PASSWORD`, `MICORREO_CUSTOMER_ID`, `MICORREO_CP_ORIGEN` | Opcional | Credenciales de Correo Argentino MiCorreo; si quedan vacías se usa Georef + tarifario por zona |

---

## 🚀 Guía de Ejecución Reproducible

El proyecto soporta **dos modos de ejecución** claramente diferenciados según el motor de base de datos:

### Modo 1: Ejecución con Docker Compose (**PostgreSQL 16** + WhiteNoise)

Ideal para evaluación académica reproducible en cualquier sistema operativo:

1. **Crear el archivo `.env`** a partir de la plantilla y completar `SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (y opcionalmente `GEMINI_API_KEY` y `WHATSAPP_VERIFY_TOKEN`):
   ```bash
   cp .env.example .env
   ```
   *(En Windows PowerShell: `Copy-Item .env.example .env`)*

2. **Construir y levantar PostgreSQL 16 + Django:**
   ```bash
   docker compose up -d --build
   ```
   El servicio `web` fija `USE_POSTGRES=True` y `DB_HOST=db`, espera el `healthcheck` de PostgreSQL, aplica las migraciones (`0001` a `0007`), carga `products_seed.json` y ejecuta `collectstatic --noinput` para WhiteNoise.

3. **Crear el superusuario de Django Admin:**
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

4. **Abrir en el navegador:**
   * Tienda: `http://localhost:8000`
   * Admin: `http://localhost:8000/admin/`
   * Simulador WhatsApp: `http://localhost:8000/simulador-whatsapp/`

5. **Ejecución en producción (Render / Railway con Gunicorn + WhiteNoise):**
   ```bash
   gunicorn aromoda_web.wsgi:application --bind 0.0.0.0:$PORT
   ```

6. **Detener contenedores:**
   ```bash
   docker compose down
   ```

---

### Modo 2: Ejecución Local Directa (**SQLite 3** + `.venv`)

Para desarrollo o pruebas rápidas sin Docker:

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

3. **Configurar `.env` para modo local SQLite:**
   ```env
   DEBUG=True
   SECRET_KEY=tu-clave-local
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

## 🧪 Tests Automatizados y Verificación Manual

### Correr la batería de 19 tests automatizados

* **Localmente:**
  ```bash
  python manage.py test -v 2
  ```
* **Dentro de Docker:**
  ```bash
  docker compose exec web python manage.py test -v 2
  ```

La suite en `tienda/tests.py` verifica: catálogo y filtros, pedidos transaccionales con rollback por stock insuficiente y validación de cupones, alertas proactivas de stock, exportación CSV con BOM UTF-8, cotizador de envíos (mock Georef + fallback), chat IA en modo fallback multi-consulta, webhook de WhatsApp (`GET` y `POST`) y protección CSRF + Club Aromoda.

### Verificar el Canal WhatsApp (Webhook + Simulador)

1. **Simulador Web en vivo:** abrir `/simulador-whatsapp/` y probar los comandos rápidos (`MENU`, `CONSULTA REMERA M`, `STOCK BUZO`, `ENVIO 6720`, `PEDIDO #1` o una multi-consulta libre).
2. **Verificación del Webhook Meta Cloud API (`GET`):** con `WHATSAPP_VERIFY_TOKEN` definido en `.env`, consultar:
   ```text
   GET http://localhost:8000/api/webhook/whatsapp/?hub.mode=subscribe&hub.verify_token=TU_TOKEN&hub.challenge=PRUEBA_OK
   ```
   Debe responder `HTTP 200` con el texto plano `PRUEBA_OK` (y `HTTP 403` si el token no coincide).

---

*Desarrollado por **Gonzalo Bernal** — Trabajo Final Individual 2026.*
