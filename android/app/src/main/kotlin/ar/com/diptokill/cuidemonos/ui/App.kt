package ar.com.diptokill.cuidemonos.ui

import ar.com.diptokill.cuidemonos.BuildConfig
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel

private val TABS = listOf(
    Triple(Screen.HOME, "🏠", "Inicio"),
    Triple(Screen.SHOP, "🛒", "Tienda"),
    Triple(Screen.CALCULATOR, "🧮", "Calculadora"),
    Triple(Screen.DASHBOARD, "📊", "Tablero"),
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DiptokillApp(vm: AppViewModel = viewModel()) {
    val state by vm.state.collectAsStateWithLifecycle()
    val topLevel = TABS.any { it.first == state.screen }

    BackHandler(enabled = state.backStack.isNotEmpty() || state.screen != Screen.HOME) {
        if (!vm.back()) vm.go(Screen.HOME)
    }

    if (BuildConfig.DEBUG && state.showSettings) {
        ConnectionDialog(
            onSaved = { vm.showSettings(false); vm.loadCatalog(); vm.loadDashboard(refresh = false) },
            onDismiss = { vm.showSettings(false) },
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("DiptoKill", style = MaterialTheme.typography.titleLarge) },
                actions = {
                    if (BuildConfig.DEBUG) {
                        TextButton(onClick = { vm.showSettings(true) }) { Text("Servidor", color = MaterialTheme.colorScheme.onPrimary) }
                    }
                    TextButton(onClick = { vm.push(Screen.CART) }) {
                        Text("🛒 ${state.cartCount}", color = MaterialTheme.colorScheme.onPrimary)
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                ),
            )
        },
        bottomBar = {
            if (topLevel) {
                NavigationBar {
                    TABS.forEach { (screen, icon, label) ->
                        NavigationBarItem(
                            selected = state.screen == screen,
                            onClick = { if (screen == Screen.DASHBOARD) vm.openDashboard() else vm.go(screen) },
                            icon = { Text(icon) },
                            label = { Text(label) },
                        )
                    }
                }
            }
        },
    ) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(horizontal = 16.dp).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (!topLevel) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = { if (!vm.back()) vm.go(Screen.HOME) }) { Text("← Volver") }
                }
            } else {
                Spacer(Modifier.height(4.dp))
            }
            when (state.screen) {
                Screen.HOME -> HomeScreen(state, vm)
                Screen.SHOP -> ShopScreen(state, vm)
                Screen.PRODUCT -> ProductScreen(state, vm)
                Screen.CALCULATOR -> CalculatorScreen(state, vm)
                Screen.CART -> CartScreen(state, vm)
                Screen.CHECKOUT -> CheckoutScreen(state, vm)
                Screen.CONFIRMATION -> ConfirmationScreen(state, vm)
                Screen.DASHBOARD -> DashboardScreen(state, vm)
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}
