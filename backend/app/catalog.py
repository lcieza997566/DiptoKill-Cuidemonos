"""Catalogo y reglas de precio. La fuente de verdad es el servidor: la app nunca calcula el total final."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from .settings import ROOT

CATALOG_PATH = ROOT / "data" / "catalog.json"
SHIPPING_METHODS = ("caba_gba", "interior")  # solo Correo Argentino (Paq.ar); no hay retiro
PAYMENT_METHODS = ("mercadopago", "transferencia")
FREE_SHIPPING_PROVINCES_FOR_ZONE = {"Ciudad Autónoma de Buenos Aires", "Buenos Aires"}


@lru_cache
def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def reload_catalog() -> None:
    load_catalog.cache_clear()


def products() -> list[dict[str, Any]]:
    return load_catalog()["products"]


def product_by_id(product_id: str) -> dict[str, Any] | None:
    return next((p for p in products() if p["id"] == product_id), None)


@dataclass
class Line:
    product_id: str
    name: str
    unit_price: int
    quantity: int
    bottles: int

    @property
    def total(self) -> int:
        return self.unit_price * self.quantity


@dataclass
class Quote:
    lines: list[Line]
    subtotal: int
    shipping: int
    transfer_discount: int
    total: int
    free_shipping: bool
    shipping_method: str
    payment_method: str
    bottles: int


class QuoteError(ValueError):
    pass


def quote(items: list[dict[str, Any]], shipping_method: str, payment_method: str) -> Quote:
    """Calcula el total con las mismas reglas de la tienda web: envio gratis arriba de un monto, en el pack comunitario;
    descuento por transferencia sobre el subtotal."""
    cat = load_catalog()
    if shipping_method not in SHIPPING_METHODS:
        raise QuoteError("Forma de envío inválida.")
    if payment_method not in PAYMENT_METHODS:
        raise QuoteError("Forma de pago inválida.")
    if not items:
        raise QuoteError("El carrito está vacío.")

    lines: list[Line] = []
    for it in items:
        p = product_by_id(str(it.get("product_id")))
        qty = int(it.get("quantity", 0))
        if p is None:
            raise QuoteError("Producto inexistente.")
        if not p.get("in_stock", True):
            raise QuoteError(f"Sin stock: {p['name']}.")
        if not 1 <= qty <= 50:
            raise QuoteError("Cantidad inválida (entre 1 y 50).")
        lines.append(Line(p["id"], p["name"], int(p["price"]), qty, int(p.get("bottles", 1))))

    subtotal = sum(l.total for l in lines)
    has_free_pack = any(product_by_id(l.product_id).get("free_shipping") for l in lines)
    free = subtotal > cat["free_shipping_over"] or has_free_pack
    shipping = 0 if free else int(cat["shipping"][shipping_method])
    discount = (subtotal * int(cat["transfer_discount_pct"]) + 50) // 100 if payment_method == "transferencia" else 0  # redondeo hacia arriba en .5, como la tienda web
    total = max(0, subtotal - discount + shipping)
    return Quote(lines, subtotal, shipping, discount, total, free, shipping_method, payment_method, sum(l.bottles * l.quantity for l in lines))
