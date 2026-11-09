# Generar el APK e instalarlo en el teléfono

Hasta que el código se compile por primera vez no se puede garantizar que genere el APK sin errores: si algo falla, pegá el mensaje y se corrige.

## Opción A – Android Studio (la que ya usaste con Mi Marca)
1. Abrir la carpeta `android` y esperar a que termine la sincronización de Gradle.
2. Menú **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
3. Cuando termine, aparece "APK(s) generated successfully": tocar **locate**. El archivo es `app\build\outputs\apk\debug\app-debug.apk`.
Por consola (misma carpeta `android`): `.\gradlew.bat :app:assembleDebug`

## Opción B – GitHub Actions (sin Android Studio)
1. Subir el proyecto a GitHub (ver `06_SUBIR_A_GITHUB.md`).
2. En el repositorio: **Actions → Build APK → Run workflow**.
3. Al terminar, entrar en la ejecución y descargar el archivo **DiptoKill-debug-apk** (Artifacts). Es un .zip con el APK adentro.
También corre solo cada vez que se sube un cambio dentro de `android/`. Para repositorios privados, GitHub incluye minutos gratuitos mensuales.

## Instalarlo en el teléfono
1. Pasar el `app-debug.apk` al celular: cable USB, Google Drive, WhatsApp a vos mismo o correo.
2. Abrirlo desde la app **Mis archivos**. Android pide permitir «Instalar apps desconocidas» para la app desde la que lo abrís: aceptar.
3. En Samsung, si el **Bloqueador automático** está activo, bloquea esa instalación: Ajustes → Seguridad y privacidad → Bloqueador automático → desactivarlo mientras instalás.
4. Abrir **DiptoKill-Cuidémonos del Dengue** → botón **Servidor** → URL pública de Tailscale Funnel y `APP_API_KEY` → Probar conexión.

El APK de depuración usa el identificador `ar.com.diptokill.cuidemonos.debug`, así que convive con una versión futura de producción. Para Google Play hace falta un paquete firmado (AAB) con una clave de carga propia: se prepara más adelante.
