# Backend – DiptoKill · Cuidémonos del Dengue

API (FastAPI + SQLite) que usa la app Android: catálogo y precios, cotización, pedidos (con consentimiento de datos),
tablero del BEN en caché y panel de administración de pedidos.

## Instalar y probar (Windows, carpeta `backend`)
    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python -m pytest -q
    copy .env.example .env
    notepad .env              (completar APP_API_KEY y ADMIN_API_KEY con claves largas y distintas)
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Al arrancar imprime si encontró el `.env` y qué claves tiene (solo OK/FALTA). `http://127.0.0.1:8000/docs` muestra la API.
Generar una clave: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

`APP_API_KEY` es obligatoria: si falta, las rutas protegidas de la API responden `503` (una clave incorrecta responde `401`).
`MP_WEBHOOK_SECRET` también es obligatoria para procesar avisos de pago; si falta, el webhook responde `503`, y una firma inválida responde `401`. `/health`, `/v1/privacy` y las páginas públicas de retorno de Checkout siguen disponibles sin estas claves.

## Publicar con Tailscale Funnel (ver `docs/01_SERVIDOR_TAILSCALE.md`)
    tailscale funnel --bg 8000
La URL pública (`https://<equipo>.<red>.ts.net`) es la que se carga en la app, en «Servidor».

## Endpoints
| Ruta | Uso |
|---|---|
| `GET /health` | estado y configuración (solo sí/no) |
| `GET /v1/catalog` | productos, precios, provincias, reglas de envío |
| `POST /v1/quote` | total calculado por el servidor |
| `POST /v1/orders` | crea el pedido; devuelve código, alias de pago y enlace de WhatsApp |
| `GET /v1/orders/{código}` | estado del pedido (requiere el token que recibió el cliente) |
| `POST /v1/orders/{código}/mercadopago` | genera (o recupera) el enlace de pago de Checkout Pro |
| `POST /webhooks/mercadopago` | aviso de pago de Mercado Pago (firma + consulta a la API) |
| `GET /pago/{exito,pendiente,error}` | páginas a las que vuelve el cliente desde Mercado Pago |
| `GET /v1/arbovirus` | tablero del BEN (caché; `?refresh=true` revisa si hay boletín nuevo) |
| `GET /v1/privacy` | texto de privacidad con el responsable de la base |
| `POST /v1/events` | métricas anónimas del embudo |
| `GET /admin/orders`, `/admin/orders.csv`, `/admin/funnel` | panel (header `X-Admin-Key`) |
| `POST /admin/orders/{código}/status` | cambiar estado y cargar seguimiento |
| `POST /admin/orders/{código}/anonymize` | derecho de supresión (Ley 25.326; borra también provincia) |
| `GET /privacidad`, `/eliminar-datos`, `/legal` | páginas legales HTML (archivos de `site/`, sin clave) |
| `GET /legal.css` | hoja de estilos de las páginas legales |

Los precios y reglas de envío están en `data/catalog.json` (se editan sin tocar código; reiniciar el servidor).

Las páginas legales se editan en `site/` (HTML + `legal.css` autocontenidos, sin recursos externos) y el backend
las sirve tal cual. También se pueden publicar como sitio estático (GitHub Pages desde la carpeta `site/`).

Variables de entorno opcionales: `ARBOVIRUS_UPSTREAM_URL` (por defecto la API de la tienda web),
`ARBOVIRUS_CACHE_SECONDS`, `NOTIFY_EMAIL_TO`, `PUBLIC_BASE_URL`, `MP_ACCESS_TOKEN`, `MP_WEBHOOK_SECRET`.

## Copias de seguridad
    python tools\backup_db.py        (conserva las últimas 30 en `backups\`)
Programarlo a diario con el Programador de tareas de Windows.
