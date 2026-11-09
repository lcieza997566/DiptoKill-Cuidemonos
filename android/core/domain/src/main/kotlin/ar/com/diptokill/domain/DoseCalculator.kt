package ar.com.diptokill.domain

import kotlin.math.ceil

/**
 * Datos del rótulo del DiptoKill-Bt 600 (gotero 30 cc): dosis de 2 a 4 cm³ por cada 10 m² (40 a 80 gotas por 10 m²).
 * 1 cm³ = 20 gotas, por lo que un frasco de 30 cc rinde 600 gotas.
 *
 * La frecuencia (una aplicación por semana o después de cada lluvia) la indica Laboratorios Pincén, y la regla "2 a 4 gotas
 * por recipiente" proviene de la tienda web: ninguna figura en el rótulo y deben confirmarse con el respaldo técnico antes de
 * presentarlas como indicación del producto.
 */
object Label {
    const val DROPS_PER_CM3 = 20
    const val BOTTLE_CM3 = 30
    const val DROPS_PER_BOTTLE = BOTTLE_CM3 * DROPS_PER_CM3
    const val AREA_DROPS_PER_10M2_MIN = 40
    const val AREA_DROPS_PER_10M2_MAX = 80
    const val DROPS_PER_CONTAINER_MIN = 2
    const val DROPS_PER_CONTAINER_MAX = 4
    const val DEFAULT_INTERVAL_DAYS = 7  // una vez por semana (o después de cada lluvia)
    const val DEFAULT_SEASON_MONTHS = 6
}

data class DoseInput(
    val pots: Int = 0,           // macetas y platos de macetas
    val drains: Int = 0,         // rejillas, desagües, piletas fuera de uso
    val gutters: Int = 0,        // canaletas
    val vases: Int = 0,          // floreros, bebederos, recipientes con agua
    val waterAreaM2: Double = 0.0, // superficie de agua (pileta, estanque, tanque abierto)
    val intervalDays: Int = Label.DEFAULT_INTERVAL_DAYS,
    val seasonMonths: Int = Label.DEFAULT_SEASON_MONTHS,
) {
    val containers: Int get() = pots + drains + gutters + vases
}

data class DoseResult(
    val dropsPerTreatmentMin: Int,
    val dropsPerTreatmentMax: Int,
    val treatmentsPerSeason: Int,
    val seasonDropsMin: Int,
    val seasonDropsMax: Int,
    val bottlesMin: Int,
    val bottlesMax: Int,
    val bottlesRecommended: Int,
)

object DoseCalculator {
    fun calculate(input: DoseInput): DoseResult {
        require(input.intervalDays > 0 && input.seasonMonths > 0) { "Intervalo y temporada deben ser positivos" }
        val areaUnits = input.waterAreaM2.coerceAtLeast(0.0) / 10.0
        val perTreatmentMin = input.containers * Label.DROPS_PER_CONTAINER_MIN + ceil(areaUnits * Label.AREA_DROPS_PER_10M2_MIN).toInt()
        val perTreatmentMax = input.containers * Label.DROPS_PER_CONTAINER_MAX + ceil(areaUnits * Label.AREA_DROPS_PER_10M2_MAX).toInt()
        val treatments = (input.seasonMonths * 30) / input.intervalDays
        val seasonMin = perTreatmentMin * treatments
        val seasonMax = perTreatmentMax * treatments
        fun bottles(drops: Int) = if (drops <= 0) 0 else ceil(drops.toDouble() / Label.DROPS_PER_BOTTLE).toInt()
        val recommended = bottles((seasonMin + seasonMax) / 2)
        return DoseResult(
            perTreatmentMin, perTreatmentMax, treatments, seasonMin, seasonMax,
            bottlesMin = bottles(seasonMin), bottlesMax = bottles(seasonMax), bottlesRecommended = recommended,
        )
    }
}
