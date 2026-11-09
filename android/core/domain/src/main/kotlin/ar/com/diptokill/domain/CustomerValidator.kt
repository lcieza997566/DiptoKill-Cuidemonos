package ar.com.diptokill.domain

data class CustomerForm(
    val firstNames: String = "",
    val lastNames: String = "",
    val age: String = "",
    val email: String = "",
    val phone: String = "",
    val street: String = "",
    val city: String = "",
    val province: String = "",
    val postalCode: String = "",
)

enum class CustomerField { FIRST_NAMES, LAST_NAMES, AGE, EMAIL, PHONE, STREET, CITY, PROVINCE, POSTAL_CODE }

object CustomerValidator {
    const val MIN_AGE = 18
    private val emailRegex = Regex("^[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]+\\.[A-Za-z]{2,}$")
    private val nameRegex = Regex("^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ'’. \\-]{2,80}$")
    private val postalRegex = Regex("^[A-Za-z]?\\d{4}[A-Za-z]{0,3}$")

    private fun clean(s: String) = s.trim().replace(Regex("\\s+"), " ")

    /** Errores por campo. Todos los pedidos se despachan por Correo Argentino: el domicilio es obligatorio. */
    fun validate(f: CustomerForm): Map<CustomerField, String> {
        val e = LinkedHashMap<CustomerField, String>()
        if (!nameRegex.matches(clean(f.firstNames))) e[CustomerField.FIRST_NAMES] = "Ingresá tu nombre o nombres."
        if (!nameRegex.matches(clean(f.lastNames))) e[CustomerField.LAST_NAMES] = "Ingresá tu apellido o apellidos."
        val age = f.age.trim().toIntOrNull()
        if (age == null || age < MIN_AGE || age > 110) e[CustomerField.AGE] = "Tenés que ser mayor de $MIN_AGE años para comprar."
        if (!emailRegex.matches(clean(f.email))) e[CustomerField.EMAIL] = "Email inválido."
        if (f.phone.count { it.isDigit() } < 8) e[CustomerField.PHONE] = "Teléfono inválido (con característica)."
        if (clean(f.street).length < 3) e[CustomerField.STREET] = "Ingresá calle y número."
        if (clean(f.city).length < 2) e[CustomerField.CITY] = "Ingresá la localidad."
        if (f.province.isBlank()) e[CustomerField.PROVINCE] = "Elegí la provincia."
        if (!postalRegex.matches(f.postalCode.replace(" ", ""))) e[CustomerField.POSTAL_CODE] = "Código postal inválido (4 dígitos o formato CPA)."
        return e
    }

    /** Una provincia fuera de CABA/Buenos Aires no puede usar la tarifa "CABA y GBA". */
    fun shippingZoneFor(province: String): String =
        if (province == "Ciudad Autónoma de Buenos Aires" || province == "Buenos Aires") "caba_gba" else "interior"
}
