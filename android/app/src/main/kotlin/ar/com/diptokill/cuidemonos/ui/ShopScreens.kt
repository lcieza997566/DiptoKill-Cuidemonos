package ar.com.diptokill.cuidemonos.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import ar.com.diptokill.cuidemonos.R
import ar.com.diptokill.cuidemonos.data.Catalog
import ar.com.diptokill.cuidemonos.data.Product
import ar.com.diptokill.domain.ArbovirusInsights
import ar.com.diptokill.domain.PackPlanner

/** Muestra el catálogo si está listo; si no, el estado de carga o el error con reintento. */
@Composable
private fun WithCatalog(state: UiState, vm: AppViewModel, content: @Composable (Catalog) -> Unit) {
    when (val c = state.catalog) {
        Load.Loading -> Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            CircularProgressIndicator(Modifier.padding(4.dp)); Text("Cargando productos…")
        }
        is Load.Failed -> SectionCard {
            Text("No pudimos cargar la tienda.", style = MaterialTheme.typography.titleSmall)
            ErrorText(c.message)
            Button(onClick = vm::loadCatalog) { Text("Reintentar") }
            OutlinedButton(onClick = { vm.showSettings(true) }) { Text("Ajustes del servidor") }
        }
        is Load.Ready -> content(c.value)
    }
}

@Composable
fun HomeScreen(state: UiState, vm: AppViewModel) {
    Title("Cuidémonos del Dengue", "Control de larvas de mosquito en el hogar, con un insecticida biológico.")

    WithCatalog(state, vm) { catalog ->
        catalog.products.firstOrNull { it.hero }?.let { hero ->
            SectionCard {
                Label("El más pedido")
                Text(hero.name, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                Text(hero.tagline)
                Text(pesos(hero.price), style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.primary)
                if (catalog.transferDiscountPct > 0) Small("${catalog.transferDiscountPct} % de descuento pagando por transferencia.")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { vm.addToCart(hero.id); vm.push(Screen.CART) }) { Text("Comprar") }
                    OutlinedButton(onClick = { vm.openProduct(hero.id) }) { Text("Ver detalle") }
                }
            }
        }
    }

    when (val d = state.dashboard) {
        is Load.Ready -> {
            val level = ArbovirusInsights.nationalLevel(d.value.dengue)
            SectionCard {
                Label("Dengue en Argentina · temporada ${d.value.season}")
                Text(
                    "${d.value.dengue.confirmedAndProbable} casos confirmados y probables · ${d.value.dengue.notified} notificados",
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(ArbovirusInsights.message(level))
                Small("${d.value.bulletinTitle} · Fuente: Boletín Epidemiológico Nacional")
                OutlinedButton(onClick = vm::openDashboard) { Text("Ver el tablero") }
            }
        }
        else -> Unit
    }

    SectionCard {
        Label("¿Cuántos goteros necesito?")
        Text("Contanos cuántos recipientes con agua tenés y te armamos el pedido.")
        OutlinedButton(onClick = { vm.go(Screen.CALCULATOR) }) { Text("Usar la calculadora") }
    }

    Small("Venta libre. Industria Argentina. Mantener fuera del alcance de los niños y de los animales domésticos. Leer la etiqueta antes de usar.")
}

@Composable
fun ShopScreen(state: UiState, vm: AppViewModel) {
    Title("Tienda", "Presentaciones de DiptoKill-Bt®.")
    WithCatalog(state, vm) { catalog ->
        catalog.products.forEach { p -> ProductCard(p, catalog, vm) }
        Small("Envío gratis en compras de más de ${pesos(catalog.freeShippingOver)} y en el pack comunitario.")
    }
}

@Composable
private fun ProductCard(p: Product, catalog: Catalog, vm: AppViewModel) {
    SectionCard {
        if (p.badge.isNotBlank()) Small(p.badge.uppercase())
        Text(p.name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Text(p.tagline, style = MaterialTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(pesos(p.price), style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.primary)
            if (catalog.showListPrice && p.listPrice != null) Text("(antes ${pesos(p.listPrice)})", style = MaterialTheme.typography.bodySmall)
        }
        if (p.freeShipping) Small("Envío gratis")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.addToCart(p.id) }, enabled = p.inStock) { Text(if (p.inStock) "Agregar" else "Sin stock") }
            OutlinedButton(onClick = { vm.openProduct(p.id) }) { Text("Ver detalle") }
        }
    }
}

@Composable
fun ProductScreen(state: UiState, vm: AppViewModel) {
    WithCatalog(state, vm) { catalog ->
        val p = catalog.products.firstOrNull { it.id == state.selectedProductId }
        if (p == null) {
            Text("Producto no encontrado.")
            return@WithCatalog
        }
        var showLabel by remember { mutableStateOf(false) }
        Title(p.name, p.tagline)
        Text(pesos(p.price), style = MaterialTheme.typography.headlineMedium, color = MaterialTheme.colorScheme.primary)
        if (catalog.showListPrice && p.listPrice != null) Small("Precio de referencia: ${pesos(p.listPrice)}")
        SectionCard {
            Label("Características")
            p.features.forEach { Text("• $it") }
        }
        if (p.recommendedFor.isNotBlank()) Small("Recomendado para: ${p.recommendedFor}")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.addToCart(p.id) }, enabled = p.inStock) { Text("Agregar al carrito") }
            OutlinedButton(onClick = { vm.addToCart(p.id); vm.push(Screen.CART) }, enabled = p.inStock) { Text("Comprar ahora") }
        }
        OutlinedButton(onClick = { showLabel = !showLabel }) { Text(if (showLabel) "Ocultar el rótulo" else "Ver el rótulo del producto") }
        if (showLabel) {
            Image(
                painter = painterResource(R.drawable.marbete_diptokill),
                contentDescription = "Rótulo de DiptoKill-Bt 600, frasco de 30 cc",
                modifier = Modifier.fillMaxWidth(),
                contentScale = ContentScale.FillWidth,
            )
        }
    }
}

@Composable
fun CalculatorScreen(state: UiState, vm: AppViewModel) {
    val c = state.calc
    Title("¿Cuántos goteros necesito?", "Contá los lugares de tu casa donde se junta agua.")

    SectionCard {
        Stepper("Macetas y platos de macetas", c.pots, { v -> vm.updateCalc { it.copy(pots = v) } })
        Stepper("Rejillas, desagües y piletas fuera de uso", c.drains, { v -> vm.updateCalc { it.copy(drains = v) } })
        Stepper("Canaletas", c.gutters, { v -> vm.updateCalc { it.copy(gutters = v) } })
        Stepper("Floreros, bebederos y otros recipientes", c.vases, { v -> vm.updateCalc { it.copy(vases = v) } })
        Field(
            label = "Superficie de agua (m²), si tenés pileta, estanque o tanque abierto",
            value = if (c.waterAreaM2 == 0.0) "" else c.waterAreaM2.toString().removeSuffix(".0"),
            onChange = { v -> vm.updateCalc { it.copy(waterAreaM2 = v.replace(',', '.').toDoubleOrNull() ?: 0.0) } },
            keyboardType = androidx.compose.ui.text.input.KeyboardType.Decimal,
        )
    }

    val result = state.calcResult
    if (result == null) {
        Small("Completá al menos un lugar para ver la recomendación.")
        return
    }

    SectionCard {
        Label("Tu recomendación para la temporada")
        Text("${result.bottlesRecommended} ${if (result.bottlesRecommended == 1) "gotero" else "goteros"} de 30 cc", style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.primary)
        Small("Rango estimado: entre ${result.bottlesMin} y ${result.bottlesMax}.")
        Small("Cada aplicación usa entre ${result.dropsPerTreatmentMin} y ${result.dropsPerTreatmentMax} gotas; ${result.treatmentsPerSeason} aplicaciones en ${c.seasonMonths} meses (una por semana o después de cada lluvia). Un frasco de 30 cc rinde unas 600 gotas.")
        Small("Estimación orientativa. Seguí siempre la dosis y las indicaciones del rótulo: de 2 a 4 cm³ por cada 10 m² (40 a 80 gotas).")
    }

    (state.catalog as? Load.Ready)?.value?.let { catalog ->
        val options = catalog.products.filter { it.countsForPlanner && it.inStock }
        val plan = PackPlanner.cheapest(options.map { it.toPackOption() }, result.bottlesRecommended)
        if (plan != null) {
            SectionCard {
                Label("La combinación más conveniente")
                plan.items.forEach { (id, qty) -> Text("• $qty × ${options.first { it.id == id }.name}") }
                Text("Total de productos: ${pesos(plan.totalPrice)}", style = MaterialTheme.typography.titleMedium)
                Button(onClick = vm::addRecommendedToCart) { Text("Agregar al carrito") }
            }
        }
    }
}
