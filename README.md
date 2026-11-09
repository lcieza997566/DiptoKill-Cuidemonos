# DiptoKill · Cuidémonos del Dengue

App Android de compra del biolarvicida DiptoKill-Bt® (gotero 30 cc) con calculadora de dosis y tablero del Boletín Epidemiológico Nacional.

- `backend/` – API (FastAPI + SQLite): catálogo, pedidos, tablero BEN, panel de administración. Ver `backend/README.md`.
- `android/` – App (Kotlin + Jetpack Compose). Ver `android/README.md`.
- `docs/` – servidor con Tailscale, WhatsApp API, envíos y pagos (Checkout Pro), pendientes regulatorios, ficha de Play Store, GitHub, cómo generar el APK.
- `.github/workflows/build-apk.yml` – compila el APK en GitHub (sin Android Studio).

Objetivo de producto: maximizar la cantidad de clientes que compran el gotero de 30 cc (métricas del embudo en `/admin/funnel`).
