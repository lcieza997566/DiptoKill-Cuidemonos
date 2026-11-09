package ar.com.diptokill.domain

data class ProvinceCases(val name: String, val confirmed: Int, val probable: Int, val discarded: Int, val underStudy: Int, val notified: Int) {
    val confirmedAndProbable: Int get() = confirmed + probable
}

data class DengueTotals(val confirmed: Int, val probable: Int, val notified: Int, val provinces: List<ProvinceCases>) {
    val confirmedAndProbable: Int get() = confirmed + probable
}

enum class ActivityLevel { LOW, MODERATE, HIGH }

/** Lectura prudente de los datos del Boletín Epidemiológico Nacional: describe, no alarma ni promete. */
object ArbovirusInsights {
    // Umbrales de casos confirmados + probables en la temporada en curso (ajustables).
    const val NATIONAL_MODERATE_FROM = 100
    const val NATIONAL_HIGH_FROM = 1000
    const val PROVINCE_MODERATE_FROM = 10
    const val PROVINCE_HIGH_FROM = 100

    fun nationalLevel(totals: DengueTotals): ActivityLevel = when {
        totals.confirmedAndProbable >= NATIONAL_HIGH_FROM -> ActivityLevel.HIGH
        totals.confirmedAndProbable >= NATIONAL_MODERATE_FROM -> ActivityLevel.MODERATE
        else -> ActivityLevel.LOW
    }

    fun provinceLevel(p: ProvinceCases): ActivityLevel = when {
        p.confirmedAndProbable >= PROVINCE_HIGH_FROM -> ActivityLevel.HIGH
        p.confirmedAndProbable >= PROVINCE_MODERATE_FROM -> ActivityLevel.MODERATE
        else -> ActivityLevel.LOW
    }

    fun message(level: ActivityLevel): String = when (level) {
        ActivityLevel.LOW ->
            "Hoy se notifican pocos casos. Es un buen momento para prepararte: los mosquitos se multiplican con el calor y el agua acumulada."
        ActivityLevel.MODERATE ->
            "Hay casos en circulación. Revisá tu casa y eliminá o tratá el agua acumulada."
        ActivityLevel.HIGH ->
            "Hay una circulación alta de casos. Eliminá el agua acumulada y tratá los recipientes que no puedas vaciar."
    }

    fun topProvinces(totals: DengueTotals, n: Int = 5): List<ProvinceCases> =
        totals.provinces.sortedWith(compareByDescending<ProvinceCases> { it.confirmedAndProbable }.thenByDescending { it.notified }).take(n)
}
