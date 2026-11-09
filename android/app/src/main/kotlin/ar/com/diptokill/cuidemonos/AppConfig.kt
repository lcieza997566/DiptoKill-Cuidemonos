package ar.com.diptokill.cuidemonos

/**
 * Configuración de desarrollo. Todo lo que figure aquí puede extraerse del APK: no poner secretos del INPI, Mercado Pago
 * ni WhatsApp. La dirección y la clave también pueden cargarse desde la app (botón "Servidor") y quedan en el teléfono.
 */
object AppConfig {
    /** URL pública del backend, por ejemplo "https://mi-notebook.tail1234.ts.net" (Tailscale Funnel). */
    const val BACKEND_URL = ""

    /** Clave que el backend espera en X-API-Key (APP_API_KEY del .env del backend). */
    const val API_KEY = ""
}
