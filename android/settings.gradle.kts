//settings.gradle.kts
pluginManagement {
    includeBuild("build-logic")
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()

        // Uncomment if using libraries from JitPack
        // maven { url = uri("https://jitpack.io") }
    }
}

rootProject.name = "DiptoKillCuidemonos"

// Type-safe project accessors are enabled by default in Gradle 9+

// Also configure in gradle.properties:
// org.gradle.configuration-cache=true
// org.gradle.caching=true
// org.gradle.parallel=true

// App module - Navigation coordination, DI setup, app entry point
include(":app")

// Feature modules - Self-contained features with clear boundaries
// include(":feature-wizard")
// include(":feature-home")
// include(":feature-profile")
// include(":feature-settings")

// Core modules - Shared library code with strict dependency rules
include(":core:domain")    // Pure Kotlin: Use Cases, Repository interfaces, Domain models
// include(":core:data")
// include(":core:ui")
// include(":core:network")
// include(":core:database")
// include(":core:datastore")
// include(":core:common")
// include(":core:testing")
