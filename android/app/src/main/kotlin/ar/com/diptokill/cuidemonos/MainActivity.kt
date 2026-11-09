package ar.com.diptokill.cuidemonos

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import ar.com.diptokill.cuidemonos.data.ConnectionStore
import ar.com.diptokill.cuidemonos.ui.DiptokillApp
import ar.com.diptokill.cuidemonos.ui.DiptokillTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ConnectionStore.init(this)
        enableEdgeToEdge()
        setContent {
            DiptokillTheme {
                DiptokillApp()
            }
        }
    }
}
