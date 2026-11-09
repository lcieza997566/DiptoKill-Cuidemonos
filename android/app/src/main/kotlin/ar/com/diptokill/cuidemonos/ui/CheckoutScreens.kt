package ar.com.diptokill.cuidemonos.ui

import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import ar.com.diptokill.cuidemonos.data.Catalog
import ar.com.diptokill.domain.CustomerField
import kotlinx.coroutines.delay

private val SHIPPING_OPTIONS = listOf(
    "caba_gba" to "CABA y GBA",
    "interior" to "Interior del país",
)

@Composable
fun CartScreen(state: UiState, vm: AppViewModel) {
    Title("Tu carrito")
    val catalog = (state.catalog as? Load.Ready)?.value
    if (state.cart.isEmpty()) {
        Text("Todavía no agregaste productos.")
        Button(onClick = { vm.go(Screen.SHOP) }) { Text("Ir a la tienda") }
        return
    }

    SectionCard {
        state.cart.forEach { (id, qty) ->
            val name = catalog?.products?.firstOrNull { it.id == id }?.name ?: id
            val unit = catalog?.products?.firstOrNull { it.id == id }?.price
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(name, fontWeight = FontWeight.Bold)
                    if (unit != null) Small("${pesos(unit)} c/u")
                }
                OutlinedButton(onClick = { vm.changeQty(id, -1) }) { Text("–") }
                Text("$qty", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(horizontal = 12.dp))
                OutlinedButton(onClick = { vm.changeQty(id, +1) }) { Text("+") }
            }
        }
    }

    SectionCard {
        Label("Envío por Correo Argentino")
        Chips(SHIPPING_OPTIONS, state.shippingMethod) { vm.setShipping(it) }
        Label("Forma de pago")
        Chips(
            listOf("mercadopago" to "Mercado Pago (tarjetas, dinero en cuenta y más)", "transferencia" to "Transferencia${catalog?.let { " (${it.transferDiscountPct} % OFF)" } ?: ""}"),
            state.paymentMethod,
        ) { vm.setPayment(it) }
    }

    QuoteCard(state, catalog)

    if (state.quote != null) {
        Button(onClick = vm::beginCheckout, modifier = Modifier.fillMaxWidth()) { Text("Continuar con la compra") }
    }
}

@Composable
private fun QuoteCard(state: UiState, catalog: Catalog?) {
    val q = state.quote
    if (q == null) {
        if (state.quoteError != null) ErrorText(state.quoteError)
        else Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) { CircularProgressIndicator(Modifier.padding(4.dp)); Text("Calculando…") }
        return
    }
    SectionCard {
        Row(Modifier.fillMaxWidth()) { Text("Subtotal", Modifier.weight(1f)); Text(pesos(q.subtotal)) }
        if (q.transferDiscount > 0) Row(Modifier.fillMaxWidth()) { Text("Descuento por transferencia", Modifier.weight(1f)); Text("– ${pesos(q.transferDiscount)}") }
        Row(Modifier.fillMaxWidth()) { Text("Envío", Modifier.weight(1f)); Text(if (q.shipping == 0) "Gratis" else pesos(q.shipping)) }
        Row(Modifier.fillMaxWidth()) {
            Text("Total", Modifier.weight(1f), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text(pesos(q.total), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        }
        if (!q.freeShipping) {
            val missing = q.freeShippingOver - q.subtotal
            if (missing > 0) Small("Te faltan ${pesos(missing + 1)} para tener envío gratis.")
        }
        Small("${q.bottles} ${if (q.bottles == 1) "frasco" else "frascos"} de 30 cc en total.")
    }
}

@Composable
fun CheckoutScreen(state: UiState, vm: AppViewModel) {
    Title("Tus datos", "Los necesitamos para preparar y enviar tu pedido.")
    QuoteCard(state, (state.catalog as? Load.Ready)?.value)

    val errors = if (state.showFormErrors) state.formErrors else emptyMap()
    val server = state.serverErrors
    fun err(field: CustomerField, serverKey: String): String? = errors[field] ?: server[serverKey]
    val form = state.form

    SectionCard {
        Field("Nombre/s", form.firstNames, { v -> vm.onForm { it.copy(firstNames = v) } }, err(CustomerField.FIRST_NAMES, "customer.first_names"), capitalization = KeyboardCapitalization.Words)
        Field("Apellido/s", form.lastNames, { v -> vm.onForm { it.copy(lastNames = v) } }, err(CustomerField.LAST_NAMES, "customer.last_names"), capitalization = KeyboardCapitalization.Words)
        Field("Edad", form.age, { v -> vm.onForm { it.copy(age = v.filter(Char::isDigit).take(3)) } }, err(CustomerField.AGE, "customer.age"), keyboardType = KeyboardType.Number)
        Field("Email", form.email, { v -> vm.onForm { it.copy(email = v) } }, err(CustomerField.EMAIL, "customer.email"), keyboardType = KeyboardType.Email, capitalization = KeyboardCapitalization.None)
        Field("Teléfono (con característica)", form.phone, { v -> vm.onForm { it.copy(phone = v) } }, err(CustomerField.PHONE, "customer.phone"), keyboardType = KeyboardType.Phone)
    }

    SectionCard {
        Label("Domicilio de entrega")
        Small("Despachamos todos los pedidos por Correo Argentino.")
        Field("Calle y número", form.street, { v -> vm.onForm { it.copy(street = v) } }, err(CustomerField.STREET, "address.street"), capitalization = KeyboardCapitalization.Words)
        Field("Localidad", form.city, { v -> vm.onForm { it.copy(city = v) } }, err(CustomerField.CITY, "address.city"), capitalization = KeyboardCapitalization.Words)
        val provinces = (state.catalog as? Load.Ready)?.value?.provinces.orEmpty()
        Dropdown("Elegí la provincia", provinces, form.province.ifBlank { null }, { v -> vm.onForm { it.copy(province = v) } }, err(CustomerField.PROVINCE, "address.province"))
        Field("Código postal", form.postalCode, { v -> vm.onForm { it.copy(postalCode = v) } }, err(CustomerField.POSTAL_CODE, "address.postal_code"), capitalization = KeyboardCapitalization.Characters)
    }

    Field("Notas para la entrega (opcional)", state.notes, vm::onNotes, singleLine = false, minLines = 2)

    SectionCard {
        Label("Tus datos personales")
        Small(state.privacy?.text ?: "Cargando el aviso de privacidad…")
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = state.privacyAccepted, onCheckedChange = vm::onPrivacyAccepted)
            Text("Acepto el tratamiento de mis datos para gestionar este pedido.")
        }
        if (state.showFormErrors && !state.privacyAccepted) ErrorText("Para comprar tenés que aceptar el tratamiento de tus datos.")
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = state.remindersOptIn, onCheckedChange = vm::onRemindersOptIn)
            Text("Quiero recibir recordatorios para volver a aplicar (opcional).")
        }
    }

    ErrorText(state.submitError)
    Button(onClick = vm::submitOrder, enabled = !state.submitting, modifier = Modifier.fillMaxWidth()) {
        Text(if (state.submitting) "Enviando…" else "Confirmar pedido")
    }
}

private fun copyToClipboard(context: Context, label: String, text: String) {
    val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
    cm.setPrimaryClip(ClipData.newPlainText(label, text))
}

private fun openLink(context: Context, url: String) {
    try {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: ActivityNotFoundException) {
        // sin aplicación para abrir el enlace
    }
}

@Composable
fun ConfirmationScreen(state: UiState, vm: AppViewModel) {
    val order = state.order
    if (order == null) {
        Text("No hay un pedido para mostrar.")
        Button(onClick = { vm.go(Screen.HOME) }) { Text("Volver al inicio") }
        return
    }
    val context = LocalContext.current

    // Mientras el pago esté pendiente, consulta el estado cada pocos segundos (también al volver de Mercado Pago).
    LaunchedEffect(order.code, order.isPaid) {
        var tries = 0
        while (!order.isPaid && tries < 150) {
            delay(4_000)
            vm.refreshOrder()
            tries++
        }
    }

    Title(if (order.isPaid) "¡Pago confirmado!" else "¡Pedido registrado!", "Guardá tu número de pedido.")
    SectionCard {
        Text(order.code, style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        Text("Total: ${pesos(order.total)}", style = MaterialTheme.typography.titleMedium)
        Text(if (order.isPaid) "Estado: pagado ✔" else "Estado: pendiente de pago")
    }

    if (!order.isPaid && order.paymentMethod == "mercadopago") {
        SectionCard {
            Label("Pagá con Mercado Pago")
            if (order.checkoutUrl != null) {
                Text("Se abre Mercado Pago para que elijas cómo pagar. Cuando se acredite, esta pantalla lo muestra sola.")
                Button(onClick = { openLink(context, order.checkoutUrl) }, modifier = Modifier.fillMaxWidth()) { Text("Pagar con Mercado Pago") }
            } else {
                Text("No pudimos generar el enlace de pago todavía.")
                order.paymentNote?.let { Small(it) }
                Button(onClick = vm::retryCheckout) { Text("Reintentar") }
            }
        }
    }

    if (!order.isPaid && order.paymentAlias != null) {
        SectionCard {
            Label("1. Pagá por transferencia")
            Text("Alias: ${order.paymentAlias}", fontWeight = FontWeight.Bold)
            order.paymentHolder?.let { Text("Titular: $it") }
            Text("Importe: ${pesos(order.total)}")
            Small("En el concepto escribí tu número de pedido: ${order.code}.")
            OutlinedButton(onClick = { copyToClipboard(context, "Alias", order.paymentAlias) }) { Text("Copiar el alias") }
        }
        SectionCard {
            Label("2. Enviá el comprobante por WhatsApp")
            Text("Abrimos WhatsApp con el detalle de tu pedido ya escrito. Adjuntá el comprobante y enviá.")
            Button(onClick = { vm.whatsappOpened(); openLink(context, order.whatsappUrl) }, modifier = Modifier.fillMaxWidth()) {
                Text("Enviar pedido por WhatsApp")
            }
        }
    } else {
        SectionCard {
            Label("¿Querés consultarnos algo?")
            OutlinedButton(onClick = { vm.whatsappOpened(); openLink(context, order.whatsappUrl) }) { Text("Escribirnos por WhatsApp") }
        }
    }

    Small("Cuando se confirma el pago preparamos tu pedido y lo despachamos por Correo Argentino.")
    OutlinedButton(onClick = { vm.go(Screen.HOME) }) { Text("Volver al inicio") }
}
