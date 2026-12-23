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

El APK de depuración usa el identificador `ar.com.diptokill.cuidemonos.debug` y muestra el botón **Servidor** para cargar la URL y la clave. Convive con la versión de producción, que usa `ar.com.diptokill.cuidemonos`.

## Compilar release (AAB firmado para Google Play)
La firma y la configuración de producción **no están en git** (ver `.gitignore`):
- `android/keystore.properties` (ignorado) apunta al keystore `.jks` guardado **fuera del repo** (carpeta `DiptoKill-Cuidemonos-keystore`) e incluye alias y contraseñas. **Respaldar el `.jks` y las contraseñas en un lugar seguro**: si se pierden no se pueden recuperar y no se podría actualizar la app.
- **Clave de subida en Play (20/12/2026):** la app usa Play App Signing (Google firma las versiones publicadas); la clave de subida registrada era la del AAB `0.1.0 (1)` (SHA-1 `5B:47:2C:D7:25:55:54:C9:C3:1C:63:A5:61:A5:BC:BD:CE:CB:20:60`), distinta de `cuidemonos-upload.jks` (SHA-1 `92:6D:35:74:29:57:D6:D2:13:66:9B:4C:D4:7A:70:EC:61:3F:BF:65`). Se solicitó el cambio de clave de subida en Play Console (motivo «He perdido mi clave de subida») adjuntando `upload_certificate.pem`; Play la marcó válida desde el **22/12/2026 22:56 ART**; el **23/12/2026** se subió con éxito el AAB `2 (1.0.0)` a la prueba cerrada. Hasta el 22/12/2026 22:56 Play rechazaba AAB firmados con la clave nueva.
- `android/release.properties` (ignorado) contiene `backendUrl` (HTTPS del Funnel) y `appApiKey` (la `APP_API_KEY` del backend). Se pueden pasar también como variables de entorno `backendUrl`/`appApiKey`.

Pasos (desde `android`, con `JAVA_HOME` apuntando al JBR de Android Studio):
```powershell
$env:JAVA_HOME = "C:\Program Files\Android\Android Studio\jbr"
.\gradlew.bat :app:bundleRelease      # AAB firmado en app\build\outputs\bundle\release\app-release.aab
.\gradlew.bat :app:assembleRelease    # APK release para probar en emulador/teléfono
```
- En release, `AppConfig` lee `BACKEND_URL` y `API_KEY` desde `BuildConfig` (generados por `build.gradle.kts`); `ConnectionStore` ignora lo guardado en preferencias y la UI **oculta el botón y diálogo «Servidor»**.
- Si faltan `backendUrl`/`appApiKey` o la firma, la tarea `bundleRelease` falla con un mensaje claro.
- Verificar la firma: `jarsigner -verify -verbose -certs app-release.aab` (el certificado es autofirmado, es lo esperado).
- `versionCode`/`versionName` se incrementan en `android/app/build.gradle.kts` antes de cada envío a Play.
- Las capturas de la ficha (`store/screenshots/`) se toman del **APK release** (sin «Servidor»); después ejecutar `python store/make_assets.py` para regenerar el gráfico destacado.
