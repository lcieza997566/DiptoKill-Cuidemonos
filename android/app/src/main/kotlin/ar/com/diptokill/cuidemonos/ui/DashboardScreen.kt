package ar.com.diptokill.cuidemonos.ui

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.padding
import ar.com.diptokill.cuidemonos.data.Dashboard
import ar.com.diptokill.domain.ArbovirusInsights

@Composable
fun DashboardScreen(state: UiState, vm: AppViewModel) {
    Title("Dengue en Argentina", "Datos del Boletín Epidemiológico Nacional.")
    when (val d = state.dashboard) {
        Load.Loading -> Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            CircularProgressIndicator(Modifier.padding(4.dp)); Text("Buscando el último boletín…")
        }
        is Load.Failed -> SectionCard {
            Text("No pudimos cargar el tablero.", style = MaterialTheme.typography.titleSmall)
            ErrorText(d.message)
            Button(onClick = { vm.loadDashboard(refresh = true) }) { Text("Reintentar") }
        }
        is Load.Ready -> DashboardContent(d.value, state, vm)
    }
}

@Composable
private fun DashboardContent(d: Dashboard, state: UiState, vm: AppViewModel) {
    val context = LocalContext.current
    val national = ArbovirusInsights.nationalLevel(d.dengue)

    SectionCard {
        Label("${d.bulletinTitle} · temporada ${d.season}")
        Small("Período: ${d.period}. Publicado el ${d.publishedAt}.")
        if (d.stale) Small("No pudimos consultar el último boletín: mostramos la última copia disponible.")
    }

    SectionCard {
        Label("Todo el país")
        Text("${d.dengue.confirmed} confirmados · ${d.dengue.probable} probables", style = MaterialTheme.typography.titleLarge)
        Text("${d.dengue.notified} casos notificados en total (incluye descartados y en estudio).")
        Text(ArbovirusInsights.message(national))
    }

    val provinceNames = d.dengue.provinces.map { it.name }
    val selected = state.dashboardProvince ?: state.form.province.takeIf { it in provinceNames }
    SectionCard {
        Label("Tu provincia")
        Dropdown("Elegí una provincia", provinceNames, selected, { vm.selectDashboardProvince(it) })
        d.dengue.provinces.firstOrNull { it.name == selected }?.let { p ->
            Text("${p.confirmed} confirmados · ${p.probable} probables · ${p.notified} notificados", style = MaterialTheme.typography.titleMedium)
            Text(ArbovirusInsights.message(ArbovirusInsights.provinceLevel(p)))
        }
    }

    val top = ArbovirusInsights.topProvinces(d.dengue)
    if (top.any { it.confirmedAndProbable > 0 }) {
        SectionCard {
            Label("Provincias con más casos")
            top.filter { it.confirmedAndProbable > 0 }.forEach { Text("• ${it.name}: ${it.confirmedAndProbable} confirmados y probables") }
        }
    }

    SectionCard {
        Label("Prepará tu hogar")
        Text("Eliminá el agua acumulada que puedas y tratá los recipientes que no.")
        Button(onClick = { vm.go(Screen.CALCULATOR) }) { Text("¿Cuántos goteros necesito?") }
    }

    Small("Fuente: Boletín Epidemiológico Nacional, Ministerio de Salud de la Nación. Son datos de notificación y pueden cambiar con cada boletín. Esta información no reemplaza la consulta médica ni las indicaciones de las autoridades sanitarias.")
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedButton(onClick = { vm.loadDashboard(refresh = true) }) { Text("Actualizar") }
        if (d.sourceUrl.isNotBlank()) {
            OutlinedButton(onClick = {
                try {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(d.sourceUrl)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                } catch (_: ActivityNotFoundException) { }
            }) { Text("Abrir el boletín") }
        }
    }
}
