import java.util.Properties

plugins {
    alias(libs.plugins.app.android.application)
    alias(libs.plugins.app.android.application.compose)
}

// La firma y la configuración de producción viven fuera de git:
// - android/keystore.properties (ignorado) apunta al .jks guardado fuera del repo.
// - android/release.properties (ignorado) contiene la URL pública y la APP_API_KEY que se embeben en release.
val keystoreProperties = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}
val hasReleaseSigning = listOf("storeFile", "storePassword", "keyAlias", "keyPassword")
    .all { !keystoreProperties.getProperty(it).isNullOrBlank() }

val releaseProperties = Properties().apply {
    val file = rootProject.file("release.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}
fun prop(name: String): String =
    (releaseProperties.getProperty(name) ?: System.getenv(name) ?: "").trim()
val releaseBackendUrl = prop("backendUrl")
val releaseApiKey = prop("appApiKey")
fun quote(value: String): String = "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

val buildingRelease = gradle.startParameter.taskNames.any { it.contains("Release", ignoreCase = true) }
if (buildingRelease) {
    require(releaseBackendUrl.startsWith("https://")) {
        "Falta backendUrl HTTPS en android/release.properties (o variable de entorno)."
    }
    require(releaseApiKey.isNotBlank()) {
        "Falta appApiKey en android/release.properties (o variable de entorno)."
    }
    require(hasReleaseSigning) {
        "Falta android/keystore.properties o la configuración de firma."
    }
}

android {
    namespace = "ar.com.diptokill.cuidemonos"

    defaultConfig {
        applicationId = "ar.com.diptokill.cuidemonos"
        versionCode = 2
        versionName = "1.0.0"
    }

    signingConfigs {
        if (hasReleaseSigning) {
            create("release") {
                storeFile = file(keystoreProperties.getProperty("storeFile"))
                storePassword = keystoreProperties.getProperty("storePassword")
                keyAlias = keystoreProperties.getProperty("keyAlias")
                keyPassword = keystoreProperties.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".debug"
            // En debug la URL y la clave se cargan desde el botón "Servidor" de la app.
            buildConfigField("String", "BACKEND_URL", quote(""))
            buildConfigField("String", "API_KEY", quote(""))
        }
        release {
            signingConfig = signingConfigs.findByName("release")
            buildConfigField("String", "BACKEND_URL", quote(releaseBackendUrl))
            buildConfigField("String", "API_KEY", quote(releaseApiKey))
        }
    }

    buildFeatures {
        buildConfig = true
    }
}

dependencies {
    implementation(project(":core:domain"))

    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.foundation)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.kotlinx.coroutines.android)
    debugImplementation(libs.androidx.compose.ui.tooling)

    testImplementation(libs.kotlin.test.junit)
}
