package ar.com.diptokill.cuidemonos.data

import ar.com.diptokill.cuidemonos.BuildConfig
import ar.com.diptokill.domain.DengueTotals
import ar.com.diptokill.domain.ProvinceCases
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/** Cliente HTTP del backend (sin librerías externas). Todas las funciones corren fuera del hilo principal. */
object Api {
    private val eventScope = CoroutineScope(Dispatchers.IO)

    private class Reply(val code: Int, val text: String)

    private fun baseUrl(): String = ConnectionStore.backendUrl

    private fun call(method: String, path: String, body: JSONObject? = null, extraHeaders: Map<String, String> = emptyMap(), readTimeoutMs: Int = 30_000): Reply {
        val base = baseUrl()
        if (base.isBlank()) throw ApiException(if (BuildConfig.DEBUG) "Falta configurar el servidor. Tocá «Servidor» arriba." else "No se pudo conectar con el servidor.")
        val conn = URL("$base$path").openConnection() as HttpURLConnection
        try {
            conn.requestMethod = method
            conn.connectTimeout = 15_000
            conn.readTimeout = readTimeoutMs
            conn.setRequestProperty("Accept", "application/json")
            val key = ConnectionStore.apiKey
            if (key.isNotBlank()) conn.setRequestProperty("X-API-Key", key)
            extraHeaders.forEach { (k, v) -> conn.setRequestProperty(k, v) }
            if (body != null) {
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            return Reply(code, stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty())
        } finally {
            conn.disconnect()
        }
    }

    private suspend fun <T> safe(block: () -> T): Result<T> = withContext(Dispatchers.IO) {
        try {
            Result.success(block())
        } catch (e: CancellationException) {
            throw e
        } catch (e: ApiException) {
            Result.failure(e)
        } catch (e: Exception) {
            Result.failure(ApiException("No se pudo conectar con el servidor (${e.javaClass.simpleName}). Revisá tu conexión."))
        }
    }

    private fun failure(reply: Reply): ApiException {
        val json = runCatching { JSONObject(reply.text) }.getOrNull()
        val detail = json?.opt("detail")
        if (reply.code == 401) return ApiException(if (BuildConfig.DEBUG) "La clave de la aplicación no es válida. Revisá «Servidor»." else "La aplicación no pudo autenticarse con el servidor.")
        if (detail is JSONObject) {
            val errs = detail.optJSONObject("errors")
            val map: Map<String, String> = if (errs == null) emptyMap() else errs.keys().asSequence().associateWith { errs.optString(it) }
            return ApiException(detail.optString("message", "Revisá los datos."), map)
        }
        return ApiException(detail?.toString()?.takeIf { it.isNotBlank() && it != "null" } ?: "El servidor respondió con el código ${reply.code}.")
    }

    private fun ok(reply: Reply): JSONObject = if (reply.code in 200..299) JSONObject(reply.text) else throw failure(reply)

    // ------------------------------------------------------------------ catálogo y cotización
    suspend fun catalog(): Result<Catalog> = safe {
        val j = ok(call("GET", "/v1/catalog"))
        val shipping = j.getJSONObject("shipping")
        Catalog(
            products = j.getJSONArray("products").toList { parseProduct(it) },
            provinces = j.getJSONArray("provinces").toStringList(),
            freeShippingOver = j.getInt("free_shipping_over"),
            shipping = shipping.keys().asSequence().associateWith { shipping.getInt(it) },
            transferDiscountPct = j.getInt("transfer_discount_pct"),
            showListPrice = j.optBoolean("show_list_price", false),
        )
    }

    private fun parseProduct(p: JSONObject) = Product(
        id = p.getString("id"), name = p.getString("name"), tagline = p.optString("tagline"), badge = p.optString("badge"),
        bottles = p.optInt("bottles", 1), price = p.getInt("price"), listPrice = if (p.isNull("list_price")) null else p.optInt("list_price"),
        freeShipping = p.optBoolean("free_shipping"), inStock = p.optBoolean("in_stock", true), hero = p.optBoolean("hero"),
        countsForPlanner = p.optBoolean("counts_for_planner", true), recommendedFor = p.optString("recommended_for"),
        features = p.optJSONArray("features").toStringList(),
    )

    suspend fun quote(items: Map<String, Int>, shippingMethod: String, paymentMethod: String): Result<Quote> = safe {
        val arr = JSONArray().also { a -> items.forEach { (id, q) -> a.put(JSONObject().put("product_id", id).put("quantity", q)) } }
        val body = JSONObject().put("items", arr).put("shipping_method", shippingMethod).put("payment_method", paymentMethod)
        val j = ok(call("POST", "/v1/quote", body))
        Quote(
            lines = j.getJSONArray("lines").toList { QuoteLine(it.getString("product_id"), it.getString("name"), it.getInt("unit_price"), it.getInt("quantity"), it.getInt("total")) },
            subtotal = j.getInt("subtotal"), shipping = j.getInt("shipping"), transferDiscount = j.getInt("transfer_discount"),
            total = j.getInt("total"), freeShipping = j.getBoolean("free_shipping"), bottles = j.getInt("bottles"),
            freeShippingOver = j.getInt("free_shipping_over"),
        )
    }

    suspend fun privacy(): Result<Privacy> = safe {
        val j = ok(call("GET", "/v1/privacy"))
        Privacy(j.getString("version"), j.getString("text"))
    }

    // ------------------------------------------------------------------ pedido
    suspend fun createOrder(payload: JSONObject): Result<Order> = safe {
        parseOrder(ok(call("POST", "/v1/orders", payload)))
    }

    /** Estado actual del pedido (lo usa la pantalla de confirmación para detectar que el pago se acreditó). */
    suspend fun orderStatus(code: String, token: String): Result<Order> = safe {
        parseOrder(ok(call("GET", "/v1/orders/$code", extraHeaders = mapOf("X-Order-Token" to token))))
    }

    /** Pide (de nuevo) el enlace de pago de Mercado Pago de un pedido propio. */
    suspend fun retryCheckout(code: String, token: String): Result<Order> = safe {
        parseOrder(ok(call("POST", "/v1/orders/$code/mercadopago", JSONObject(), mapOf("X-Order-Token" to token))))
    }

    private fun JSONObject.strOrNull(name: String): String? = if (isNull(name)) null else optString(name).takeIf { it.isNotBlank() }

    private fun parseOrder(j: JSONObject, tokenFallback: String? = null): Order {
        val pay = j.optJSONObject("payment")
        return Order(
            code = j.getString("code"), status = j.getString("status"), total = j.getInt("total"),
            paymentMethod = j.optString("payment_method"),
            paymentAlias = pay?.strOrNull("alias"), paymentHolder = pay?.strOrNull("holder"),
            checkoutUrl = pay?.strOrNull("checkout_url"), paymentNote = pay?.strOrNull("note"),
            whatsappUrl = j.getString("whatsapp_url"), accessToken = j.strOrNull("access_token") ?: tokenFallback,
        )
    }

    // ------------------------------------------------------------------ tablero epidemiológico
    suspend fun dashboard(refresh: Boolean): Result<Dashboard> = safe {
        val j = ok(call("GET", "/v1/arbovirus" + if (refresh) "?refresh=true" else "", readTimeoutMs = 90_000))
        val b = j.getJSONObject("bulletin")
        val d = j.getJSONObject("data").getJSONObject("dengue")
        val provinces = d.getJSONArray("provinces").toList { p ->
            ProvinceCases(p.getString("name"), p.optInt("confirmed"), p.optInt("probable"), p.optInt("discarded"), p.optInt("underStudy"), p.optInt("notified"))
        }
        Dashboard(
            bulletinTitle = b.optString("title"), period = b.optString("period"), season = b.optString("season"),
            seasonWeeks = b.optString("seasonWeeks"), publishedAt = b.optString("publishedAt"), sourceUrl = b.optString("url"),
            dengue = DengueTotals(d.optInt("confirmed"), d.optInt("probable"), d.optInt("notified"), provinces),
            stale = j.optBoolean("stale", false),
        )
    }

    /** Prueba la URL y la clave pidiendo el catálogo (que exige la clave). */
    suspend fun testConnection(url: String, key: String): Result<String> = withContext(Dispatchers.IO) {
        try {
            val conn = URL("${url.trimEnd('/')}/v1/catalog").openConnection() as HttpURLConnection
            try {
                conn.connectTimeout = 8_000
                conn.readTimeout = 15_000
                if (key.isNotBlank()) conn.setRequestProperty("X-API-Key", key)
                when (val code = conn.responseCode) {
                    in 200..299 -> Result.success("Conexión correcta: el servidor responde y la clave es válida.")
                    401 -> Result.failure(ApiException("El servidor responde, pero la clave es incorrecta."))
                    else -> Result.failure(ApiException("El servidor respondió con el código $code."))
                }
            } finally {
                conn.disconnect()
            }
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Result.failure(ApiException("No se pudo conectar (${e.javaClass.simpleName}). Revisá la dirección y tu conexión."))
        }
    }

    // ------------------------------------------------------------------ métricas anónimas del embudo
    fun event(name: String, props: Map<String, Any> = emptyMap()) {
        if (baseUrl().isBlank()) return
        eventScope.launch {
            try {
                val body = JSONObject().put("anon_id", ConnectionStore.anonId).put("name", name).put("props", JSONObject(props))
                call("POST", "/v1/events", body)
            } catch (_: Exception) {
                // las métricas nunca deben afectar la compra
            }
        }
    }

    private fun <T> JSONArray?.toList(map: (JSONObject) -> T): List<T> =
        if (this == null) emptyList() else (0 until length()).map { map(getJSONObject(it)) }

    private fun JSONArray?.toStringList(): List<String> =
        if (this == null) emptyList() else (0 until length()).map { getString(it) }
}
