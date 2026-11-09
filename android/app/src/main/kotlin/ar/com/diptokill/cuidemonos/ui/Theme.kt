package ar.com.diptokill.cuidemonos.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

/** Paleta de la tienda web: azul Pincén y verde bio. */
object Brand {
    val Blue = Color(0xFF283A94)
    val Green = Color(0xFF047857)
    val GreenLight = Color(0xFFD1FAE5)
    val Ink = Color(0xFF0F172A)
    val Mist = Color(0xFFF4F7FB)
    val Warn = Color(0xFFB45309)
}

private val Light = lightColorScheme(
    primary = Brand.Green, onPrimary = Color.White,
    primaryContainer = Brand.GreenLight, onPrimaryContainer = Color(0xFF064E3B),
    secondary = Brand.Blue, onSecondary = Color.White,
    secondaryContainer = Color(0xFFE0E7FF), onSecondaryContainer = Color(0xFF1E2A6B),
    background = Brand.Mist, onBackground = Brand.Ink,
    surface = Color.White, onSurface = Brand.Ink,
    surfaceVariant = Color(0xFFE8EEF7), onSurfaceVariant = Color(0xFF334155),
    surfaceContainerHighest = Color(0xFFE8EEF7),
)

private val Dark = darkColorScheme(
    primary = Color(0xFF34D399), onPrimary = Color(0xFF064E3B),
    secondary = Color(0xFFA5B4FC), onSecondary = Color(0xFF1E2A6B),
    background = Color(0xFF0B1220), surface = Color(0xFF111A2E),
)

@Composable
fun DiptokillTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (dark) Dark else Light, content = content)
}
