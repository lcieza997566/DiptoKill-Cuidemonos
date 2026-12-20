package ar.com.diptokill.cuidemonos.data

import android.content.Context
import android.content.SharedPreferences
import ar.com.diptokill.cuidemonos.AppConfig
import ar.com.diptokill.cuidemonos.BuildConfig
import java.util.UUID

/** Dirección del backend, clave de la app e identificador anónimo, guardados en el teléfono. */
object ConnectionStore {
    private var prefs: SharedPreferences? = null

    fun init(context: Context) {
        if (prefs == null) prefs = context.applicationContext.getSharedPreferences("diptokill_connection", Context.MODE_PRIVATE)
    }

    fun normalizeUrl(raw: String): String {
        val t = raw.trim().trimEnd('/')
        return when {
            t.isEmpty() -> ""
            t.startsWith("http://") || t.startsWith("https://") -> t
            else -> "https://$t"
        }
    }

    var backendUrl: String
        get() = if (BuildConfig.DEBUG) prefs?.getString("url", null)?.takeIf { it.isNotBlank() } ?: AppConfig.BACKEND_URL else AppConfig.BACKEND_URL
        set(value) { if (BuildConfig.DEBUG) prefs?.edit()?.putString("url", normalizeUrl(value))?.apply() }

    var apiKey: String
        get() = if (BuildConfig.DEBUG) prefs?.getString("key", null) ?: AppConfig.API_KEY else AppConfig.API_KEY
        set(value) { if (BuildConfig.DEBUG) prefs?.edit()?.putString("key", value.trim())?.apply() }

    /** Identificador aleatorio y anónimo para medir el embudo de compra. No contiene datos personales. */
    val anonId: String
        get() {
            val p = prefs ?: return "sin-inicializar"
            return p.getString("anon", null) ?: UUID.randomUUID().toString().replace("-", "").take(24).also { p.edit().putString("anon", it).apply() }
        }
}
