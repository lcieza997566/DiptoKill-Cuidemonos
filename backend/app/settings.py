"""Configuracion por variables de entorno (o archivo .env). Los secretos nunca van en el codigo."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"


def load_dotenv(path: Path | None = None) -> None:
    env = path or ENV_PATH
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    database_url: str = f"sqlite:///{ROOT / 'data' / 'diptokill.db'}"
    app_api_key: str = field(default="", repr=False)      # la app lo envia en X-API-Key
    admin_api_key: str = field(default="", repr=False)    # panel de pedidos: X-Admin-Key
    whatsapp_number: str = "5491171102222"                # numero que recibe los pedidos (el mismo de la tienda web)
    payment_alias: str = "laboratoriospincen"             # alias de Mercado Pago / transferencia
    company_name: str = "Laboratorios Pincen S.A."
    company_cuit: str = "30-70923985-2"
    arbovirus_upstream_url: str = "https://ventas.diptokill-bt.com.ar/api/arbovirus"
    arbovirus_cache_seconds: int = 3600
    paqar_client_number: str = ""                         # reservado para la integracion con Correo Argentino
    public_base_url: str = ""                             # URL publica HTTPS del backend (Tailscale Funnel); la usa Mercado Pago
    mp_access_token: str = field(default="", repr=False)  # SECRETO: Access Token de produccion (o de prueba) de Mercado Pago
    mp_webhook_secret: str = field(default="", repr=False)  # SECRETO: "clave secreta" de Webhooks de Mercado Pago
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = field(default="", repr=False)
    notify_email_to: str = ""                             # a quien avisar de pedidos nuevos y pagos
    privacy_version: str = "2026-11-v1"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        e = os.environ.get
        d = cls()
        return cls(
            database_url=e("DATABASE_URL", d.database_url),
            app_api_key=e("APP_API_KEY", ""),
            admin_api_key=e("ADMIN_API_KEY", ""),
            whatsapp_number=e("WHATSAPP_NUMBER", d.whatsapp_number),
            payment_alias=e("PAYMENT_ALIAS", d.payment_alias),
            company_name=e("COMPANY_NAME", d.company_name),
            company_cuit=e("COMPANY_CUIT", d.company_cuit),
            arbovirus_upstream_url=e("ARBOVIRUS_UPSTREAM_URL", d.arbovirus_upstream_url),
            arbovirus_cache_seconds=int(e("ARBOVIRUS_CACHE_SECONDS", str(d.arbovirus_cache_seconds))),
            paqar_client_number=e("PAQAR_CLIENT_NUMBER", ""),
            public_base_url=e("PUBLIC_BASE_URL", "").rstrip("/"),
            mp_access_token=e("MP_ACCESS_TOKEN", ""),
            mp_webhook_secret=e("MP_WEBHOOK_SECRET", ""),
            smtp_host=e("SMTP_HOST", ""),
            smtp_port=int(e("SMTP_PORT", "587")),
            smtp_user=e("SMTP_USER", ""),
            smtp_password=e("SMTP_PASSWORD", ""),
            notify_email_to=e("NOTIFY_EMAIL_TO", ""),
        )
