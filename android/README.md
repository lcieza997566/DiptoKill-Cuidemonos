# App Android

1. Abrir la carpeta `android` en Android Studio (versión con AGP 9.x) y sincronizar Gradle.
2. Ejecutar `app` en el teléfono (depuración por USB o WiFi).
3. En la app, tocar **Servidor** → pegar la URL pública del backend (Tailscale Funnel) y la `APP_API_KEY` → **Probar conexión** → Guardar.
   (También se pueden dejar en `AppConfig.kt`, pero lo cargado desde la app queda guardado en el teléfono.)

Módulos: `:app` (pantallas y red) y `:core:domain` (Kotlin puro y con pruebas: calculadora de dosis según el rótulo, armado de packs, lectura del tablero, validación del cliente).
Pruebas del dominio: `./gradlew :core:domain:test`
Los datos personales viajan al backend por HTTPS; la app no guarda datos del cliente.

Para generar el APK ver `docs/07_GENERAR_EL_APK.md`. El proyecto incluye el wrapper de Gradle (`gradlew`, versión 9.6.0).
