"""
Cobro con Mercado Pago Checkout Pro.

Flujo: el backend crea una "preferencia" por pedido y devuelve el enlace de pago (init_point). Cuando el cliente paga, Mercado Pago
avisa al backend (webhook). El backend NO confia en el aviso: firma + consulta del pago a la API de Mercado Pago, y recien ahi marca el pedido.
El Access Token y la clave secreta de Webhooks son secretos: viven solo en el .env del backend.
"""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import httpx

from .models import Order
from .settings import Settings

API = "https://api.mercadopago.com"


class MercadoPagoError(Exception):
    """Error al hablar con Mercado Pago (el mensaje nunca incluye el token)."""


def configured(s: Settings) -> bool:
    return bool(s.mp_access_token and s.public_base_url.startswith("https://"))


def build_preference(order: Order, s: Settings) -> dict[str, Any]:
    """Cuerpo de la preferencia. El total de los items coincide con el total del pedido (el cobro por MP no tiene descuento por transferencia)."""
    items: list[dict[str, Any]] = [
        {"id": i.product_id, "title": i.name[:120], "quantity": i.quantity, "unit_price": i.unit_price, "currency_id": "ARS"}
        for i in order.items
    ]
    if order.shipping > 0:
        items.append({"id": "envio", "title": "Envío por Correo Argentino", "quantity": 1, "unit_price": order.shipping, "currency_id": "ARS"})
    base = s.public_base_url
    back = lambda status: f"{base}/pago/{status}?pedido={order.code}"  # noqa: E731
    return {
        "items": items,
        "payer": {"name": order.first_names, "surname": order.last_names, "email": order.email},
        "external_reference": order.code,
        "notification_url": f"{base}/webhooks/mercadopago",
        "back_urls": {"success": back("exito"), "pending": back("pendiente"), "failure": back("error")},
        "auto_return": "approved",
        "statement_descriptor": "DIPTOKILL",
        "metadata": {"order_code": order.code},
    }


class MercadoPagoClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        if not settings.mp_access_token:
            raise MercadoPagoError("Falta MP_ACCESS_TOKEN en el servidor.")
        self._s = settings
        self._http = httpx.Client(timeout=httpx.Timeout(20.0), transport=transport)

    def _call(self, method: str, path: str, json: dict | None = None) -> dict:
        try:
            r = self._http.request(method, f"{API}{path}", json=json, headers={"Authorization": f"Bearer {self._s.mp_access_token}"})
        except httpx.HTTPError as exc:
            raise MercadoPagoError(f"No se pudo conectar con Mercado Pago ({type(exc).__name__}).") from None
        if r.status_code >= 400:
            raise MercadoPagoError(f"Mercado Pago respondió {r.status_code}.")
        return r.json()

    def create_preference(self, order: Order) -> dict:
        if not configured(self._s):
            raise MercadoPagoError("Falta PUBLIC_BASE_URL (https) para recibir los avisos de pago.")
        return self._call("POST", "/checkout/preferences", build_preference(order, self._s))

    def get_payment(self, payment_id: str) -> dict:
        if not payment_id.isdigit():
            raise MercadoPagoError("Identificador de pago inválido.")
        return self._call("GET", f"/v1/payments/{payment_id}")


# ---------------------------------------------------------------- firma del aviso (webhook)
def parse_signature(x_signature: str) -> tuple[str, str]:
    ts = v1 = ""
    for part in (x_signature or "").split(","):
        key, _, value = part.strip().partition("=")
        if key == "ts":
            ts = value
        elif key == "v1":
            v1 = value
    return ts, v1


def verify_signature(secret: str, x_signature: str, x_request_id: str, data_id: str) -> bool:
    """HMAC-SHA256 de 'id:<data.id>;request-id:<x-request-id>;ts:<ts>;' con la clave secreta de la aplicacion."""
    ts, v1 = parse_signature(x_signature)
    if not (secret and ts and v1 and data_id):
        return False
    normalized = data_id.lower() if data_id.isalnum() else data_id
    manifest = f"id:{normalized};request-id:{x_request_id or ''};ts:{ts};"
    expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


# ---------------------------------------------------------------- efecto de un pago sobre el pedido
def apply_payment(order: Order, payment: dict) -> str:
    """Actualiza el pedido segun el pago verificado en la API. Devuelve un resumen. Es idempotente."""
    status = str(payment.get("status", ""))
    detail = str(payment.get("status_detail", ""))
    amount = Decimal(str(payment.get("transaction_amount", "0")))
    if payment.get("currency_id") != "ARS" or abs(amount - Decimal(order.total)) > Decimal("0.01"):
        order.payment_note = f"Pago {payment.get('id')} con importe distinto al del pedido: revisar a mano."[:160]
        return "importe_distinto"
    order.mp_payment_id = str(payment.get("id", ""))
    if status == "approved":
        if order.status in ("nuevo", "pago_pendiente"):
            order.status = "pagado"
        order.paid_at = order.paid_at or datetime.now(timezone.utc)
        order.payment_note = ""
        return "pagado"
    if status in ("refunded", "charged_back"):
        order.status = "reembolsado"
        order.payment_note = f"{status}/{detail}"[:160]
        return "reembolsado"
    order.payment_note = f"{status}/{detail}"[:160]
    return status or "desconocido"
