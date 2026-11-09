package ar.com.diptokill.domain

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class DoseCalculatorTest {
    @Test fun labelConstants() {
        assertEquals(600, Label.DROPS_PER_BOTTLE)
        assertEquals(7, Label.DEFAULT_INTERVAL_DAYS)       // una vez por semana
    }

    @Test fun typicalHome() {
        // 13 recipientes + 10 m² de agua: por aplicación 26 a 52 gotas (recipientes) + 40 a 80 (agua); una vez por semana
        val r = DoseCalculator.calculate(DoseInput(pots = 6, drains = 3, gutters = 2, vases = 2, waterAreaM2 = 10.0))
        assertEquals(66, r.dropsPerTreatmentMin)
        assertEquals(132, r.dropsPerTreatmentMax)
        assertEquals(25, r.treatmentsPerSeason)          // 180 días / 7
        assertEquals(1650, r.seasonDropsMin)
        assertEquals(3300, r.seasonDropsMax)
        assertEquals(3, r.bottlesMin)
        assertEquals(6, r.bottlesMax)
        assertEquals(5, r.bottlesRecommended)            // 2475 gotas / 600 -> 5
    }

    @Test fun nothingToTreatNeedsNoBottles() {
        val r = DoseCalculator.calculate(DoseInput())
        assertEquals(0, r.bottlesRecommended)
        assertEquals(0, r.bottlesMax)
    }

    @Test fun fewContainersNeedOneBottle() {
        val r = DoseCalculator.calculate(DoseInput(pots = 3))
        assertEquals(1, r.bottlesRecommended)
    }
}

class PackPlannerTest {
    private val packs = listOf(PackOption("uno", 1, 10430), PackOption("duo", 2, 17710), PackOption("cinco", 5, 39060))

    @Test fun oneBottle() {
        val p = assertNotNull(PackPlanner.cheapest(packs, 1))
        assertEquals(mapOf("uno" to 1), p.items)
        assertEquals(10430, p.totalPrice)
    }

    @Test fun threeBottlesUsesDuoPlusSingle() {
        val p = assertNotNull(PackPlanner.cheapest(packs, 3))
        assertEquals(3, p.bottles)
        assertEquals(17710 + 10430, p.totalPrice)
    }

    @Test fun fiveOrMoreUsesTheCommunityPack() {
        assertEquals(mapOf("cinco" to 1), assertNotNull(PackPlanner.cheapest(packs, 5)).items)
        // 4 frascos: el pack de 5 (39060) sale menos que 2 dúos (35420)? No: 2 dúos es más barato
        assertEquals(mapOf("duo" to 2), assertNotNull(PackPlanner.cheapest(packs, 4)).items)
    }

    @Test fun coversAtLeastNeededEvenIfMoreIsCheaper() {
        val odd = listOf(PackOption("tres", 3, 1000), PackOption("uno", 1, 900))
        val p = assertNotNull(PackPlanner.cheapest(odd, 2))
        assertTrue(p.bottles >= 2)
        assertEquals(1000, p.totalPrice)                 // un pack de 3 (1000) sale menos que 2 sueltos (1800)
    }

    @Test fun emptyOrZeroGivesNull() {
        assertNull(PackPlanner.cheapest(emptyList(), 2))
        assertNull(PackPlanner.cheapest(packs, 0))
    }
}

class ArbovirusInsightsTest {
    private fun p(n: String, c: Int, pr: Int, notified: Int = 0) = ProvinceCases(n, c, pr, 0, 0, notified)

    @Test fun levels() {
        val low = DengueTotals(4, 9, 999, emptyList())
        assertEquals(ActivityLevel.LOW, ArbovirusInsights.nationalLevel(low))
        assertEquals(ActivityLevel.MODERATE, ArbovirusInsights.nationalLevel(DengueTotals(100, 0, 0, emptyList())))
        assertEquals(ActivityLevel.HIGH, ArbovirusInsights.nationalLevel(DengueTotals(900, 100, 0, emptyList())))
        assertEquals(ActivityLevel.LOW, ArbovirusInsights.provinceLevel(p("X", 3, 2)))
        assertEquals(ActivityLevel.MODERATE, ArbovirusInsights.provinceLevel(p("X", 6, 4)))
        assertEquals(ActivityLevel.HIGH, ArbovirusInsights.provinceLevel(p("X", 100, 0)))
    }

    @Test fun messagesNeverClaimCureOrGuarantee() {
        for (l in ActivityLevel.entries) {
            val m = ArbovirusInsights.message(l).lowercase()
            assertTrue("garant" !in m && "cura" !in m && "previene el dengue" !in m)
        }
    }

    @Test fun topProvincesOrderedByConfirmedAndProbable() {
        val t = DengueTotals(0, 0, 0, listOf(p("A", 0, 1), p("B", 3, 0), p("C", 1, 1, 50), p("D", 0, 0, 90)))
        assertEquals(listOf("B", "C", "A"), ArbovirusInsights.topProvinces(t, 3).map { it.name })
    }
}

class CustomerValidatorTest {
    private val ok = CustomerForm("María José", "Pérez Gómez", "34", "maria@example.com", "+54 9 11 5555-1234", "Av. Siempreviva 742", "Ranelagh", "Buenos Aires", "1886")

    @Test fun validForm() = assertTrue(CustomerValidator.validate(ok).isEmpty())

    @Test fun minorsCannotBuy() {
        assertTrue(CustomerField.AGE in CustomerValidator.validate(ok.copy(age = "17")))
        assertTrue(CustomerField.AGE in CustomerValidator.validate(ok.copy(age = "")))
    }

    @Test fun addressIsAlwaysRequired() {
        val errors = CustomerValidator.validate(ok.copy(street = "", city = "", province = "", postalCode = ""))
        assertTrue(errors.keys.containsAll(listOf(CustomerField.STREET, CustomerField.CITY, CustomerField.PROVINCE, CustomerField.POSTAL_CODE)))
    }

    @Test fun postalCodeFormats() {
        assertTrue(CustomerValidator.validate(ok.copy(postalCode = "B1886ABC")).isEmpty())
        assertTrue(CustomerField.POSTAL_CODE in CustomerValidator.validate(ok.copy(postalCode = "18")))
    }

    @Test fun shippingZone() {
        assertEquals("caba_gba", CustomerValidator.shippingZoneFor("Buenos Aires"))
        assertEquals("interior", CustomerValidator.shippingZoneFor("Salta"))
    }
}
