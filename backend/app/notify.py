"""Aviso por email a la empresa cuando entra un pedido o se confirma un pago (reemplaza el aviso que antes llegaba por WhatsApp)."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from .models import Order
from .settings import Settings

log = logging.getLogger("diptokill.notify")


def configured(s: Settings) -> bool:
    return bool(s.smtp_host and s.notify_email_to)


def order_summary(order: Order) -> str:
    items = "\n".join(f"  - {i.quantity} x {i.name}" for i in order.items)
    return (
        f"Pedido {order.code} · estado: {order.status}\n"
        f"Cliente: {order.first_names} {order.last_names} · tel. {order.phone} · {order.email}\n"
        f"Entrega: {order.street}, {order.city}, {order.province} (CP {order.postal_code})\n"
        f"Productos:\n{items}\n"
        f"Total: ${order.total:,} · pago: {order.payment_method}\n".replace(",", ".")
    )


def send_order_email(s: Settings, order: Order, event: str) -> bool:
    """Mejor esfuerzo: un fallo del correo nunca debe impedir un pedido ni un pago."""
    if not configured(s):
        return False
    try:
        msg = EmailMessage()
        msg["From"] = s.smtp_user or s.notify_email_to
        msg["To"] = s.notify_email_to
        msg["Subject"] = f"[DiptoKill] {event}: {order.code}"
        msg.set_content(order_summary(order))
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
            smtp.starttls()
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password)
            smtp.send_message(msg)
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("No se pudo enviar el aviso por email (%s)", type(exc).__name__)
        return False
