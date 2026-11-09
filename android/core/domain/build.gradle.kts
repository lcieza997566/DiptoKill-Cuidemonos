// Pure Kotlin module: business rules (class reasoner, similarity check, fees). No Android dependencies.
plugins {
    alias(libs.plugins.app.jvm.library)
}

dependencies {
    testImplementation(libs.kotlin.test.junit)
}

tasks.withType<Test> {
    useJUnit()
}
