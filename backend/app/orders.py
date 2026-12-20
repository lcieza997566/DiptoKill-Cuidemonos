from __future__ import annotations

import hashlib
import secrets
from urllib.parse import quote as urlquote

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalog
from .models import Order, OrderItem
from .settings import Settings
from .validation import clean, validate_address, validate_customer

_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # sin caracteres ambiguos (0/O, 1/I/L)


class OrderError(ValueError):
    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


def new_code(db: Session) -> str:
    while True:
        code = "DK-" + "".join(secrets.choice(_ALPHABET) for _ in range(6))
        if db.scalar(select(Order.id).where(Order.code == code)) is None:
            return code


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def pesos(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


def whatsapp_message(order: Order, settings: Settings) -> str:
    lines = "\n".join(f"• {i.quantity}x {i.name} ({pesos(i.unit_price * i.quantity)})" for i in order.items)
    address = f"{order.street}, {order.city}, {order.province} (CP {order.postal_code})"
    parts = [
        f"*NUEVO PEDIDO DIPTOKILL-BT® – {order.code}*",
        "",
        f"*Cliente:* {order.first_names} {order.last_names}",
        f"*Teléfono:* {order.phone}",
        f"*Email:* {order.email}",
        f"*Entrega:* {address}",
        "",
        "*Productos:*",
        lines,
        "",
        f"*Subtotal:* {pesos(order.subtotal)}",
        f"*Envío:* {pesos(order.shipping)}",
    ]
    if order.transfer_discount:
        parts.append(f"*Descuento por transferencia:* -{pesos(order.transfer_discount)}")
    pay_label = {"mercadopago": "Mercado Pago", "transferencia": "Transferencia"}.get(order.payment_method, order.payment_method)
    parts += [f"*TOTAL:* {pesos(order.total)}", f"*Forma de pago:* {pay_label}"]
    if order.notes:
        parts += ["", f"*Notas:* {order.notes}"]
    if order.payment_method == "transferencia":
        parts += ["", f"_Alias para transferir: {settings.payment_alias}. Adjunto el comprobante a este mensaje._"]
    return "\n".join(parts)


def whatsapp_url(order: Order, settings: Settings) -> str:
    return f"https://wa.me/{settings.whatsapp_number}?text={urlquote(whatsapp_message(order, settings))}"


def create_order(db: Session, settings: Settings, payload: dict) -> tuple[Order, str]:
    """Valida, calcula el total en el servidor y guarda el pedido. Devuelve (pedido, token de acceso del cliente)."""
    customer, address = payload.get("customer", {}), payload.get("address", {})
    shipping_method, payment_method = payload.get("shipping_method", ""), payload.get("payment_method", "")

    errors = {**{f"customer.{k}": v for k, v in validate_customer(customer).items()}}
    errors.update({f"address.{k}": v for k, v in validate_address(address).items()})
    if not payload.get("privacy_accepted"):
        errors["privacy_accepted"] = "Tenés que aceptar el tratamiento de tus datos para continuar."
    if errors:
        raise OrderError(errors)

    try:
        q = catalog.quote(payload.get("items", []), shipping_method, payment_method)
    except catalog.QuoteError as exc:
        raise OrderError({"items": str(exc)}) from exc

    token = secrets.token_urlsafe(16)
    order = Order(
        code=new_code(db),
        access_token_hash=hash_token(token),
        status="pago_pendiente",
        first_names=clean(customer["first_names"]), last_names=clean(customer["last_names"]), age=customer["age"],
        email=clean(customer["email"]).lower(), phone=clean(customer["phone"]),
        shipping_method=shipping_method,
        street=clean(address.get("street")), city=clean(address.get("city")), province=address.get("province", ""),
        postal_code=clean(address.get("postal_code")).upper(), notes=clean(payload.get("notes"))[:500],
        payment_method=payment_method, subtotal=q.subtotal, shipping=q.shipping, transfer_discount=q.transfer_discount,
        total=q.total, bottles=q.bottles,
        privacy_version=settings.privacy_version, reminders_opt_in=bool(payload.get("reminders_opt_in")),
        items=[OrderItem(product_id=l.product_id, name=l.name, unit_price=l.unit_price, quantity=l.quantity) for l in q.lines],
    )
    db.add(order)
    db.commit()
    return order, token


def anonymize(order: Order) -> None:
    """Derecho de supresion: borra los datos personales y conserva solo lo necesario para la contabilidad."""
    order.first_names, order.last_names, order.email, order.phone = "ANONIMIZADO", "ANONIMIZADO", "anonimizado@invalid", "0"
    order.street = order.city = order.province = order.notes = order.tracking_code = ""
    order.postal_code, order.age, order.reminders_opt_in, order.anonymized = "", None, False, True
