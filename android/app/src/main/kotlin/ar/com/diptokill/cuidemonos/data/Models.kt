package ar.com.diptokill.cuidemonos.data

import ar.com.diptokill.domain.DengueTotals
import ar.com.diptokill.domain.PackOption

data class Product(
    val id: String,
    val name: String,
    val tagline: String,
    val badge: String,
    val bottles: Int,
    val price: Int,
    val listPrice: Int?,
    val freeShipping: Boolean,
    val inStock: Boolean,
    val hero: Boolean,
    val countsForPlanner: Boolean,
    val recommendedFor: String,
    val features: List<String>,
) {
    fun toPackOption() = PackOption(id, bottles, price)
}

data class Catalog(
    val products: List<Product>,
    val provinces: List<String>,
    val freeShippingOver: Int,
    val shipping: Map<String, Int>,
    val transferDiscountPct: Int,
    val showListPrice: Boolean,
)

data class QuoteLine(val productId: String, val name: String, val unitPrice: Int, val quantity: Int, val total: Int)

data class Quote(
    val lines: List<QuoteLine>,
    val subtotal: Int,
    val shipping: Int,
    val transferDiscount: Int,
    val total: Int,
    val freeShipping: Boolean,
    val bottles: Int,
    val freeShippingOver: Int,
)

data class Order(
    val code: String,
    val status: String,
    val total: Int,
    val paymentMethod: String,
    val paymentAlias: String?,
    val paymentHolder: String?,
    val checkoutUrl: String?,
    val paymentNote: String?,
    val whatsappUrl: String,
    val accessToken: String?,
) {
    val isPaid: Boolean get() = status in setOf("pagado", "preparando", "enviado", "entregado")
}

data class Privacy(val version: String, val text: String)

data class Dashboard(
    val bulletinTitle: String,
    val period: String,
    val season: String,
    val seasonWeeks: String,
    val publishedAt: String,
    val sourceUrl: String,
    val dengue: DengueTotals,
    val stale: Boolean,
)

/** Error de la API con mensajes por campo (422 del backend). */
class ApiException(message: String, val fieldErrors: Map<String, String> = emptyMap()) : Exception(message)

