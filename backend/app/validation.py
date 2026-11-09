"""Validacion de los datos del cliente (los que pide la tienda: nombre/s, apellido/s, edad, domicilio, mail, telefono)."""
from __future__ import annotations

import re

PROVINCES = [
    "Ciudad Autónoma de Buenos Aires", "Buenos Aires", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes",
    "Entre Ríos", "Formosa", "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro",
    "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán",
]
MIN_AGE = 18
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ'’. \-]{2,80}$")


def clean(text: str | None) -> str:
    return " ".join((text or "").split())


def validate_customer(c: dict) -> dict[str, str]:
    """Devuelve {campo: mensaje} con los errores; vacio si esta todo bien."""
    e: dict[str, str] = {}
    if not NAME_RE.match(clean(c.get("first_names"))):
        e["first_names"] = "Ingresá tu nombre o nombres."
    if not NAME_RE.match(clean(c.get("last_names"))):
        e["last_names"] = "Ingresá tu apellido o apellidos."
    age = c.get("age")
    if not isinstance(age, int) or isinstance(age, bool) or not MIN_AGE <= age <= 110:
        e["age"] = f"Tenés que ser mayor de {MIN_AGE} años para comprar."
    if not EMAIL_RE.match(clean(c.get("email"))):
        e["email"] = "Email inválido."
    if len(re.sub(r"\D", "", c.get("phone") or "")) < 8:
        e["phone"] = "Teléfono inválido (con característica)."
    return e


def validate_address(a: dict) -> dict[str, str]:
    e: dict[str, str] = {}
    if len(clean(a.get("street"))) < 3:
        e["street"] = "Ingresá calle y número."
    if len(clean(a.get("city"))) < 2:
        e["city"] = "Ingresá la localidad."
    if a.get("province") not in PROVINCES:
        e["province"] = "Elegí la provincia."
    if not re.fullmatch(r"[A-Za-z]?\d{4}[A-Za-z]{0,3}", clean(a.get("postal_code")).replace(" ", "")):
        e["postal_code"] = "Código postal inválido (4 dígitos, o formato CPA)."
    return e
