package ar.com.diptokill.cuidemonos.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.OutlinedTextField
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import ar.com.diptokill.cuidemonos.data.Api
import ar.com.diptokill.cuidemonos.data.ConnectionStore
import kotlinx.coroutines.launch

@Composable
fun ConnectionDialog(onSaved: () -> Unit, onDismiss: () -> Unit) {
    var url by remember { mutableStateOf(ConnectionStore.backendUrl) }
    var key by remember { mutableStateOf(ConnectionStore.apiKey) }
    var status by remember { mutableStateOf<String?>(null) }
    var testing by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Servidor") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Small("Dirección pública del servidor (por ejemplo https://mi-notebook.tailXXXX.ts.net) y la clave de la aplicación (APP_API_KEY).")
                OutlinedTextField(
                    value = url, onValueChange = { url = it }, label = { Text("URL del servidor") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = key, onValueChange = { key = it }, label = { Text("Clave de la aplicación") }, singleLine = true,
                    visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth(),
                )
                status?.let { Small(it) }
                OutlinedButton(
                    enabled = !testing && url.isNotBlank(),
                    onClick = {
                        testing = true; status = null
                        scope.launch {
                            val r = Api.testConnection(ConnectionStore.normalizeUrl(url), key.trim())
                            status = r.fold(onSuccess = { it }, onFailure = { e -> e.message ?: "Error" })
                            testing = false
                        }
                    },
                ) { Text(if (testing) "Probando…" else "Probar conexión") }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                ConnectionStore.backendUrl = url
                ConnectionStore.apiKey = key
                onSaved()
            }) { Text("Guardar") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancelar") } },
    )
}
