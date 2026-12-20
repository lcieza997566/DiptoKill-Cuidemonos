package ar.com.diptokill.cuidemonos

/**
 * Configuración embebida en el build. En release, la URL y la APP_API_KEY salen de BuildConfig (android/release.properties,
 * ignorado por git). Todo lo que figure en el APK puede extraerse: no poner secretos de Mercado Pago, WhatsApp ni administración.
 * En debug quedan vacías y se cargan desde la app con el botón "Servidor".
 */
object AppConfig {
    /** URL pública del backend, por ejemplo "https://pincen2.taila4ec5e.ts.net". */
    const val BACKEND_URL = BuildConfig.BACKEND_URL

    /** Clave que el backend espera en X-API-Key (APP_API_KEY del .env del backend). */
    const val API_KEY = BuildConfig.API_KEY
}
