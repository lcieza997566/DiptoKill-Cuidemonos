package ar.com.diptokill.cuidemonos.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import ar.com.diptokill.cuidemonos.data.Api
import ar.com.diptokill.cuidemonos.data.ApiException
import ar.com.diptokill.cuidemonos.data.Catalog
import ar.com.diptokill.cuidemonos.data.Dashboard
import ar.com.diptokill.cuidemonos.data.Order
import ar.com.diptokill.cuidemonos.data.Privacy
import ar.com.diptokill.cuidemonos.data.Quote
import ar.com.diptokill.domain.CustomerField
import ar.com.diptokill.domain.CustomerForm
import ar.com.diptokill.domain.CustomerValidator
import ar.com.diptokill.domain.DoseCalculator
import ar.com.diptokill.domain.DoseInput
import ar.com.diptokill.domain.DoseResult
import ar.com.diptokill.domain.PackPlanner
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject

enum class Screen { HOME, SHOP, PRODUCT, CALCULATOR, CART, CHECKOUT, CONFIRMATION, DASHBOARD }

sealed interface Load<out T> {
    data object Loading : Load<Nothing>
    data class Ready<out T>(val value: T) : Load<T>
    data class Failed(val message: String) : Load<Nothing>
}

data class UiState(
    val screen: Screen = Screen.HOME,
    val backStack: List<Screen> = emptyList(),
    val catalog: Load<Catalog> = Load.Loading,

    val cart: Map<String, Int> = emptyMap(),
    val shippingMethod: String = "caba_gba",
    val paymentMethod: String = "mercadopago",
    val quote: Quote? = null,
    val quoteError: String? = null,

    val selectedProductId: String? = null,
    val calc: DoseInput = DoseInput(),
    val calcResult: DoseResult? = null,

    val form: CustomerForm = CustomerForm(),
    val showFormErrors: Boolean = false,
    val notes: String = "",
    val privacy: Privacy? = null,
    val privacyAccepted: Boolean = false,
    val remindersOptIn: Boolean = false,
    val submitting: Boolean = false,
    val submitError: String? = null,
    val serverErrors: Map<String, String> = emptyMap(),
    val order: Order? = null,

    val dashboard: Load<Dashboard> = Load.Loading,
    val dashboardProvince: String? = null,
    val showSettings: Boolean = false,
) {
    val cartCount: Int get() = cart.values.sum()
    val formErrors: Map<CustomerField, String> get() = CustomerValidator.validate(form)
}

class AppViewModel : ViewModel() {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state.asStateFlow()
    private var quoteJob: Job? = null

    init {
        Api.event("app_open")
        loadCatalog()
        loadDashboard(refresh = false)
    }

    // ---------------------------------------------------------------- navegación
    fun go(screen: Screen) = _state.update { it.copy(screen = screen, backStack = emptyList()) }
    fun push(screen: Screen) = _state.update { it.copy(screen = screen, backStack = it.backStack + it.screen) }
    fun back(): Boolean {
        val s = _state.value
        if (s.backStack.isEmpty()) return false
        _state.update { it.copy(screen = it.backStack.last(), backStack = it.backStack.dropLast(1)) }
        return true
    }
    fun showSettings(show: Boolean) = _state.update { it.copy(showSettings = show) }

    // ---------------------------------------------------------------- catálogo
    fun loadCatalog() {
        _state.update { it.copy(catalog = Load.Loading) }
        viewModelScope.launch {
            Api.catalog().fold(
                onSuccess = { c -> _state.update { it.copy(catalog = Load.Ready(c)) }; refreshQuote() },
                onFailure = { e -> _state.update { it.copy(catalog = Load.Failed(e.message ?: "Error")) } },
            )
        }
    }

    fun openProduct(id: String) {
        Api.event("view_product", mapOf("product" to id))
        _state.update { it.copy(selectedProductId = id) }
        push(Screen.PRODUCT)
    }

    // ---------------------------------------------------------------- carrito
    fun addToCart(id: String, qty: Int = 1) {
        Api.event("add_to_cart", mapOf("product" to id))
        _state.update { it.copy(cart = it.cart + (id to ((it.cart[id] ?: 0) + qty).coerceAtMost(50))) }
        refreshQuote()
    }

    fun changeQty(id: String, delta: Int) {
        _state.update { s ->
            val q = (s.cart[id] ?: 0) + delta
            s.copy(cart = if (q <= 0) s.cart - id else s.cart + (id to q.coerceAtMost(50)))
        }
        refreshQuote()
    }

    fun setShipping(method: String) {
        _state.update { it.copy(shippingMethod = method) }
        refreshQuote()
    }

    fun setPayment(method: String) {
        _state.update { it.copy(paymentMethod = method) }
        refreshQuote()
    }

    private fun refreshQuote() {
        quoteJob?.cancel()
        val s = _state.value
        if (s.cart.isEmpty()) {
            _state.update { it.copy(quote = null, quoteError = null) }
            return
        }
        quoteJob = viewModelScope.launch {
            Api.quote(s.cart, s.shippingMethod, s.paymentMethod).fold(
                onSuccess = { q -> _state.update { it.copy(quote = q, quoteError = null) } },
                onFailure = { e -> _state.update { it.copy(quote = null, quoteError = e.message) } },
            )
        }
    }

    // ---------------------------------------------------------------- calculadora
    fun updateCalc(transform: (DoseInput) -> DoseInput) {
        val next = transform(_state.value.calc)
        val result = if (next.containers == 0 && next.waterAreaM2 <= 0.0) null else DoseCalculator.calculate(next)
        _state.update { it.copy(calc = next, calcResult = result) }
    }

    /** Arma el carrito con la combinación más barata que cubra los frascos recomendados. */
    fun addRecommendedToCart() {
        val s = _state.value
        val needed = s.calcResult?.bottlesRecommended ?: return
        val products = (s.catalog as? Load.Ready)?.value?.products.orEmpty().filter { it.countsForPlanner && it.inStock }
        val plan = PackPlanner.cheapest(products.map { it.toPackOption() }, needed) ?: return
        Api.event("calculator_used", mapOf("bottles" to needed))
        _state.update { it.copy(cart = plan.items) }
        refreshQuote()
        push(Screen.CART)
    }

    // ---------------------------------------------------------------- compra
    fun beginCheckout() {
        Api.event("begin_checkout", mapOf("bottles" to (_state.value.quote?.bottles ?: 0)))
        if (_state.value.privacy == null) {
            viewModelScope.launch { Api.privacy().onSuccess { p -> _state.update { it.copy(privacy = p) } } }
        }
        push(Screen.CHECKOUT)
    }

    fun onForm(transform: (CustomerForm) -> CustomerForm) {
        val before = _state.value.form
        val after = transform(before)
        _state.update { it.copy(form = after, serverErrors = emptyMap(), submitError = null) }
        if (after.province != before.province && after.province.isNotBlank()) {
            setShipping(CustomerValidator.shippingZoneFor(after.province))
        }
    }

    fun onNotes(value: String) = _state.update { it.copy(notes = value) }
    fun onPrivacyAccepted(value: Boolean) = _state.update { it.copy(privacyAccepted = value) }
    fun onRemindersOptIn(value: Boolean) = _state.update { it.copy(remindersOptIn = value) }

    fun submitOrder() {
        val s = _state.value
        if (s.submitting) return
        if (s.formErrors.isNotEmpty() || !s.privacyAccepted || s.cart.isEmpty()) {
            _state.update { it.copy(showFormErrors = true) }
            return
        }
        _state.update { it.copy(submitting = true, submitError = null, serverErrors = emptyMap()) }
        viewModelScope.launch {
            Api.createOrder(buildPayload(s)).fold(
                onSuccess = { order ->
                    _state.update {
                        it.copy(submitting = false, order = order, cart = emptyMap(), quote = null, screen = Screen.CONFIRMATION, backStack = listOf(Screen.HOME))
                    }
                },
                onFailure = { e ->
                    _state.update {
                        it.copy(submitting = false, submitError = e.message, serverErrors = (e as? ApiException)?.fieldErrors.orEmpty(), showFormErrors = true)
                    }
                },
            )
        }
    }

    private fun buildPayload(s: UiState): JSONObject {
        val f = s.form
        val items = JSONArray().also { a -> s.cart.forEach { (id, q) -> a.put(JSONObject().put("product_id", id).put("quantity", q)) } }
        return JSONObject()
            .put("customer", JSONObject()
                .put("first_names", f.firstNames.trim()).put("last_names", f.lastNames.trim())
                .put("age", f.age.trim().toInt()).put("email", f.email.trim()).put("phone", f.phone.trim()))
            .put("address", JSONObject()
                .put("street", f.street.trim()).put("city", f.city.trim()).put("province", f.province).put("postal_code", f.postalCode.trim()))
            .put("items", items)
            .put("shipping_method", s.shippingMethod)
            .put("payment_method", s.paymentMethod)
            .put("notes", s.notes.trim())
            .put("privacy_accepted", s.privacyAccepted)
            .put("reminders_opt_in", s.remindersOptIn)
    }

    fun whatsappOpened() = Api.event("whatsapp_opened")

    // ---------------------------------------------------------------- pago con Mercado Pago
    /** Consulta el estado del pedido; conserva el token de acceso que solo se recibe al crearlo. */
    fun refreshOrder() {
        val current = _state.value.order ?: return
        val token = current.accessToken ?: return
        viewModelScope.launch {
            Api.orderStatus(current.code, token).onSuccess { fresh ->
                _state.update { it.copy(order = fresh.copy(accessToken = token)) }
            }
        }
    }

    /** Si el enlace de pago no se pudo generar al crear el pedido, lo pide de nuevo. */
    fun retryCheckout() {
        val current = _state.value.order ?: return
        val token = current.accessToken ?: return
        viewModelScope.launch {
            Api.retryCheckout(current.code, token).onSuccess { fresh ->
                _state.update { it.copy(order = fresh.copy(accessToken = token)) }
            }
        }
    }

    // ---------------------------------------------------------------- tablero
    fun loadDashboard(refresh: Boolean) {
        if (refresh || _state.value.dashboard !is Load.Ready) _state.update { it.copy(dashboard = Load.Loading) }
        viewModelScope.launch {
            Api.dashboard(refresh).fold(
                onSuccess = { d -> _state.update { it.copy(dashboard = Load.Ready(d)) } },
                onFailure = { e -> _state.update { it.copy(dashboard = Load.Failed(e.message ?: "Error")) } },
            )
        }
    }

    fun openDashboard() {
        Api.event("dashboard_view")
        go(Screen.DASHBOARD)
        loadDashboard(refresh = false) // revisa si hay un boletín nuevo cada vez que se abre (el servidor limita la frecuencia)
    }

    fun selectDashboardProvince(name: String?) = _state.update { it.copy(dashboardProvince = name) }
}
