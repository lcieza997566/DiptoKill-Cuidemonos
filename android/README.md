# App Android

1. Abrir la carpeta `android` en Android Studio (versión con AGP 9.x) y sincronizar Gradle.
2. Ejecutar `app` en el teléfono (depuración por USB o WiFi).
3. En la app, tocar **Servidor** → pegar la URL pública del backend (Tailscale Funnel) y la `APP_API_KEY` → **Probar conexión** → Guardar.
   (En debug también se pueden dejar vacías y cargarlas desde la app; en **release** la URL y la clave se embeben desde `android/release.properties` vía `BuildConfig` y el botón «Servidor» no se muestra.)
4. Para el AAB firmado de Play ver `docs/07_GENERAR_EL_APK.md` (sección «Compilar release»): requiere `android/keystore.properties` y `android/release.properties`, ambos ignorados por git.

Módulos: `:app` (pantallas y red) y `:core:domain` (Kotlin puro y con pruebas: calculadora de dosis según el rótulo, armado de packs, lectura del tablero, validación del cliente).
Pruebas del dominio: `./gradlew :core:domain:test`
Los datos personales viajan al backend por HTTPS; la app no guarda datos del cliente.

Para generar el APK ver `docs/07_GENERAR_EL_APK.md`. El proyecto incluye el wrapper de Gradle (`gradlew`, versión 9.6.0).
