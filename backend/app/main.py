from __future__ import annotations

import csv
import html
import io
import secrets
from _thread import LockType
from contextlib import asynccontextmanager, contextmanager
from functools import lru_cache
from threading import Lock
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalog, mercadopago as mp, notify, orders
from .arbovirus import ArbovirusService
from .db import make_engine, make_session_factory
from .models import ORDER_STATUSES, Event, Order
from .settings import ENV_PATH, Settings
from .validation import PROVINCES

PRIVACY_TEXT = (
    "Los datos que ingresás (nombre y apellido, edad, domicilio, email y teléfono) serán tratados por {company} (CUIT {cuit}), "
    "responsable de la base de datos, con la única finalidad de gestionar tu pedido, el envío y la atención posterior. "
    "Pedimos la edad para verificar que sos mayor de 18 años. No cedemos tus datos a terceros salvo el correo/mensajería "
    "necesarios para entregarte el producto. Podés solicitar el acceso, la rectificación o la supresión de tus datos "
    "escribiendo a la empresa. La Agencia de Acceso a la Información Pública, órgano de control de la Ley 25.326, "
    "atiende las denuncias y reclamos por incumplimiento de las normas de protección de datos personales."
)


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()


@lru_cache
def _session_factory():
    return make_session_factory(make_engine(get_settings().database_url))


@lru_cache
def get_arbovirus() -> ArbovirusService:
    return ArbovirusService(get_settings())


def get_mp_client(s: Settings = Depends(get_settings)):
    """Cliente de Mercado Pago, o None si todavia no se cargo MP_ACCESS_TOKEN."""
    return mp.MercadoPagoClient(s) if s.mp_access_token else None


def get_session_factory():
    return _session_factory()


def get_db(factory=Depends(get_session_factory)):
    db = factory()
    try:
        yield db
    finally:
        db.close()


def require_app_key(x_api_key: str = Header(default=""), s: Settings = Depends(get_settings)) -> None:
    if not s.app_api_key:
        raise HTTPException(503, "La API no está configurada (falta APP_API_KEY).")
    if not secrets.compare_digest(x_api_key, s.app_api_key):
        raise HTTPException(401, "No autorizado.")


def require_admin(x_admin_key: str = Header(default=""), s: Settings = Depends(get_settings)) -> None:
    if not s.admin_api_key:
        raise HTTPException(503, "El panel de administración no está configurado (falta ADMIN_API_KEY).")
    if not secrets.compare_digest(x_admin_key, s.admin_api_key):
        raise HTTPException(401, "No autorizado.")


def _status(s: Settings) -> dict:
    return {
        "env_file_found": ENV_PATH.exists(), "app_api_key_set": bool(s.app_api_key),
        "admin_api_key_set": bool(s.admin_api_key), "whatsapp_number_set": bool(s.whatsapp_number),
        "mercadopago_token_set": bool(s.mp_access_token), "mercadopago_webhook_secret_set": bool(s.mp_webhook_secret),
        "public_base_url_https": s.public_base_url.startswith("https://"), "email_notifications": notify.configured(s),
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    s = get_settings()
    _session_factory()
    st = _status(s)
    print(f"[DiptoKill] .env: {ENV_PATH} -> {'encontrado' if st['env_file_found'] else 'NO ENCONTRADO (se usan valores por defecto)'}")
    ok = lambda v, no="FALTA": "OK" if v else no  # noqa: E731
    print(f"[DiptoKill] APP_API_KEY: {ok(st['app_api_key_set'], 'FALTA (API deshabilitada)')} | ADMIN_API_KEY: {ok(st['admin_api_key_set'], 'FALTA (panel deshabilitado)')}")
    print(f"[DiptoKill] Mercado Pago -> MP_ACCESS_TOKEN: {ok(st['mercadopago_token_set'])} | MP_WEBHOOK_SECRET: {ok(st['mercadopago_webhook_secret_set'], 'FALTA (webhook deshabilitado)')} | PUBLIC_BASE_URL https: {ok(st['public_base_url_https'])}")
    print(f"[DiptoKill] Aviso por email de pedidos: {ok(st['email_notifications'], 'no configurado')}")
    yield


app = FastAPI(title="DiptoKill – Cuidémonos del Dengue (backend)", version="0.1.0", lifespan=lifespan)


# ---------------------------------------------------------------- público
@app.get("/health")
def health(s: Settings = Depends(get_settings)):
    return {"status": "ok", **_status(s)}


@app.get("/v1/catalog")
def get_catalog(_: None = Depends(require_app_key)):
    cat = catalog.load_catalog()
    return {
        "show_list_price": cat["show_list_price"], "free_shipping_over": cat["free_shipping_over"],
        "shipping": cat["shipping"], "transfer_discount_pct": cat["transfer_discount_pct"],
        "products": cat["products"], "provinces": PROVINCES,
    }


class Item(BaseModel):
    product_id: str
    quantity: int = Field(ge=1, le=50)


class QuoteIn(BaseModel):
    items: list[Item]
    shipping_method: str = "caba_gba"
    payment_method: str = "transferencia"


@app.post("/v1/quote")
def post_quote(body: QuoteIn, _: None = Depends(require_app_key)):
    try:
        q = catalog.quote([i.model_dump() for i in body.items], body.shipping_method, body.payment_method)
    except catalog.QuoteError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {
        "lines": [{"product_id": l.product_id, "name": l.name, "unit_price": l.unit_price, "quantity": l.quantity, "total": l.total} for l in q.lines],
        "subtotal": q.subtotal, "shipping": q.shipping, "transfer_discount": q.transfer_discount, "total": q.total,
        "free_shipping": q.free_shipping, "bottles": q.bottles,
        "free_shipping_over": catalog.load_catalog()["free_shipping_over"],
    }


@app.get("/v1/privacy")
def privacy(s: Settings = Depends(get_settings)):
    return {"version": s.privacy_version, "text": PRIVACY_TEXT.format(company=s.company_name, cuit=s.company_cuit),
            "controller": {"name": s.company_name, "cuit": s.company_cuit}}


# Páginas legales en HTML (mismo contenido que site/, que se publica en GitHub Pages).
SITE_DIR = ENV_PATH.parent.parent / "site"


@app.get("/legal", response_class=HTMLResponse, include_in_schema=False)
@app.get("/privacidad", response_class=HTMLResponse)
@app.get("/privacidad.html", response_class=HTMLResponse, include_in_schema=False)
@app.get("/eliminar-datos", response_class=HTMLResponse)
@app.get("/eliminar-datos.html", response_class=HTMLResponse, include_in_schema=False)
def legal_page(request: Request):
    """Política de privacidad y eliminación de datos para publicar en la ficha de Play Store."""
    filename = "index.html" if request.url.path == "/legal" else {
        "/privacidad": "privacidad.html", "/privacidad.html": "privacidad.html",
        "/eliminar-datos": "eliminar-datos.html", "/eliminar-datos.html": "eliminar-datos.html",
    }.get(request.url.path, "")
    path = SITE_DIR / filename
    if not filename or not path.is_file():
        raise HTTPException(404, "Página no encontrada.")
    return HTMLResponse(path.read_text(encoding="utf-8"))


@app.get("/legal.css", include_in_schema=False)
def legal_css():
    path = SITE_DIR / "legal.css"
    if not path.is_file():
        raise HTTPException(404, "Página no encontrada.")
    return Response(path.read_text(encoding="utf-8"), media_type="text/css; charset=utf-8")


class CustomerIn(BaseModel):
    first_names: str
    last_names: str
    age: int
    email: str
    phone: str


class AddressIn(BaseModel):
    street: str = ""
    city: str = ""
    province: str = ""
    postal_code: str = ""


class OrderIn(BaseModel):
    customer: CustomerIn
    address: AddressIn
    items: list[Item]
    shipping_method: str
    payment_method: str
    notes: str = ""
    privacy_accepted: bool = False
    reminders_opt_in: bool = False


def _payment_info(order: Order, s: Settings) -> dict:
    if order.payment_method == "transferencia":
        return {"method": "transferencia", "alias": s.payment_alias, "holder": s.company_name, "amount": order.total, "reference": order.code}
    return {"method": "mercadopago", "amount": order.total, "checkout_url": order.mp_init_point or None, "note": order.payment_note or None}


def _order_out(order: Order, s: Settings, token: str | None = None) -> dict:
    out = {
        "code": order.code, "status": order.status, "total": order.total, "subtotal": order.subtotal,
        "shipping": order.shipping, "transfer_discount": order.transfer_discount, "payment_method": order.payment_method,
        "items": [{"name": i.name, "quantity": i.quantity, "unit_price": i.unit_price} for i in order.items],
        "tracking_code": order.tracking_code, "created_at": order.created_at.isoformat(),
        "payment": _payment_info(order, s),
        "whatsapp_url": orders.whatsapp_url(order, s),
    }
    if token:
        out["access_token"] = token
    return out


_checkout_locks_guard = Lock()
_checkout_locks: dict[str, tuple[LockType, int]] = {}


@contextmanager
def _checkout_lock(code: str):
    with _checkout_locks_guard:
        lock, users = _checkout_locks.get(code, (Lock(), 0))
        _checkout_locks[code] = (lock, users + 1)
    acquired = False
    try:
        lock.acquire()
        acquired = True
        yield
    finally:
        if acquired:
            lock.release()
        with _checkout_locks_guard:
            lock, users = _checkout_locks[code]
            if users == 1:
                del _checkout_locks[code]
            else:
                _checkout_locks[code] = (lock, users - 1)


def _ensure_checkout(db: Session, order: Order, client) -> str | None:
    """Crea (una sola vez) la preferencia de pago de Mercado Pago. Si falla, el pedido queda igual y se puede reintentar."""
    if order.payment_method != "mercadopago":
        return None
    with _checkout_lock(order.code):
        db.refresh(order)
        if order.mp_init_point:
            return order.mp_init_point
        if client is None:
            order.payment_note = "El cobro con Mercado Pago todavía no está configurado en el servidor."
            db.commit()
            return None
        try:
            pref = client.create_preference(order)
        except mp.MercadoPagoError as exc:
            order.payment_note = str(exc)[:160]
            db.commit()
            return None
        order.mp_preference_id = str(pref.get("id", ""))
        order.mp_init_point = str(pref.get("init_point", ""))[:400]
        order.payment_note = ""
        db.commit()
        return order.mp_init_point or None


@app.post("/v1/orders", status_code=201)
def post_order(body: OrderIn, db: Session = Depends(get_db), s: Settings = Depends(get_settings), _: None = Depends(require_app_key),
               client=Depends(get_mp_client)):
    try:
        order, token = orders.create_order(db, s, body.model_dump())
    except orders.OrderError as exc:
        raise HTTPException(422, {"message": "Revisá los datos del pedido.", "errors": exc.errors}) from exc
    db.add(Event(anon_id="server", name="order_created", props={"bottles": order.bottles, "total": order.total, "province": order.province}))
    db.commit()
    _ensure_checkout(db, order, client)
    notify.send_order_email(s, order, "Pedido nuevo")
    return _order_out(order, s, token)


def _own_order(db: Session, code: str, token: str) -> Order:
    order = db.scalar(select(Order).where(Order.code == code.upper()))
    if order is None or not secrets.compare_digest(orders.hash_token(token), order.access_token_hash):
        raise HTTPException(404, "Pedido no encontrado.")  # misma respuesta para código inexistente y token incorrecto
    return order


@app.post("/v1/orders/{code}/mercadopago")
def retry_checkout(code: str, x_order_token: str = Header(default=""), db: Session = Depends(get_db), s: Settings = Depends(get_settings),
                   _: None = Depends(require_app_key), client=Depends(get_mp_client)):
    """Genera (o recupera) el enlace de pago de Mercado Pago de un pedido propio."""
    order = _own_order(db, code, x_order_token)
    if order.payment_method != "mercadopago" or order.status != "pago_pendiente":
        raise HTTPException(409, "Este pedido no está pendiente de pago con Mercado Pago.")
    _ensure_checkout(db, order, client)
    return _order_out(order, s)


@app.get("/v1/orders/{code}")
def get_order(code: str, x_order_token: str = Header(default=""), db: Session = Depends(get_db), s: Settings = Depends(get_settings),
              _: None = Depends(require_app_key)):
    return _order_out(_own_order(db, code, x_order_token), s)


@app.get("/v1/arbovirus")
def get_arbovirus_data(refresh: bool = False, svc: ArbovirusService = Depends(get_arbovirus), _: None = Depends(require_app_key)):
    return svc.get(force=refresh)


class EventIn(BaseModel):
    anon_id: str = Field(min_length=8, max_length=40)
    name: str = Field(pattern="^(app_open|view_product|add_to_cart|begin_checkout|calculator_used|dashboard_view|whatsapp_opened)$")
    props: dict[str, Any] = Field(default_factory=dict)


@app.post("/v1/events", status_code=204)
def post_event(body: EventIn, db: Session = Depends(get_db), _: None = Depends(require_app_key)):
    props = {k: v for k, v in body.props.items() if isinstance(v, (str, int, float, bool)) and len(str(v)) <= 60}
    db.add(Event(anon_id=body.anon_id, name=body.name, props=props))
    db.commit()


# ---------------------------------------------------------------- Mercado Pago
@app.post("/webhooks/mercadopago")
async def mercadopago_webhook(request: Request, db: Session = Depends(get_db), s: Settings = Depends(get_settings), client=Depends(get_mp_client)):
    """Aviso de pago. No se confía en el aviso: se valida la firma y se consulta el pago a la API de Mercado Pago."""
    if not s.mp_webhook_secret:
        raise HTTPException(503, "El webhook no está configurado (falta MP_WEBHOOK_SECRET).")
    if client is None:
        raise HTTPException(503, "Mercado Pago no está configurado.")
    data_id = request.query_params.get("data.id", "")
    topic = request.query_params.get("type") or request.query_params.get("topic") or ""
    if not data_id:
        try:
            body = await request.json()
            data_id = str((body.get("data") or {}).get("id", ""))
            topic = topic or str(body.get("type", ""))
        except Exception:  # noqa: BLE001 - cuerpo ausente o no JSON
            pass
    if not mp.verify_signature(
        s.mp_webhook_secret, request.headers.get("x-signature", ""), request.headers.get("x-request-id", ""), data_id
    ):
        raise HTTPException(401, "Firma inválida.")
    if topic != "payment" or not data_id:
        return {"ignored": True}
    try:
        payment = await run_in_threadpool(client.get_payment, data_id)
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, str(exc)) from exc  # 5xx: Mercado Pago reintenta el aviso
    order = db.scalar(select(Order).where(Order.code == str(payment.get("external_reference", "")).upper()))
    if order is None:
        return {"ignored": True}
    was_paid = order.status != "pago_pendiente" and order.paid_at is not None
    result = mp.apply_payment(order, payment)
    db.commit()
    if result == "pagado" and not was_paid:
        notify.send_order_email(s, order, "PAGO CONFIRMADO")
    return {"result": result}


_PAYMENT_PAGES = {
    "exito": ("¡Pago recibido!", "Gracias por tu compra. Volvé a la aplicación para ver el estado de tu pedido."),
    "pendiente": ("Tu pago está pendiente", "Cuando se acredite te avisamos. Podés volver a la aplicación."),
    "error": ("No se pudo completar el pago", "Volvé a la aplicación y probá de nuevo o elegí otra forma de pago."),
}


@app.get("/pago/{estado}", response_class=HTMLResponse)
def payment_return_page(estado: str, pedido: str = ""):
    if estado not in _PAYMENT_PAGES:
        raise HTTPException(404)
    title, text = _PAYMENT_PAGES[estado]
    code = html.escape(pedido[:16])
    link = f"diptokill://pedido?code={code}"
    return HTMLResponse(
        f"<!doctype html><html lang='es'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{title}</title><body style='font-family:sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem'>"
        f"<h1>{title}</h1><p>{text}</p><p>Pedido: <b>{code}</b></p>"
        f"<p><a href='{link}' style='display:inline-block;padding:.8rem 1.2rem;background:#047857;color:#fff;border-radius:8px;text-decoration:none'>Volver a la app</a></p>"
        f"<script>setTimeout(function(){{location.href='{link}'}},800)</script></body></html>"
    )


# ---------------------------------------------------------------- administración
@app.get("/admin/orders")
def admin_orders(status: str | None = None, limit: int = Query(100, le=500), db: Session = Depends(get_db),
                 s: Settings = Depends(get_settings), _: None = Depends(require_admin)):
    stmt = select(Order).order_by(Order.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(Order.status == status)
    return [{**_order_out(o, s), "customer": f"{o.first_names} {o.last_names}", "phone": o.phone, "email": o.email,
             "address": f"{o.street}, {o.city}, {o.province} ({o.postal_code})", "payment_note": o.payment_note,
             "mp_payment_id": o.mp_payment_id, "paid_at": o.paid_at.isoformat() if o.paid_at else None,
             "age": o.age, "reminders_opt_in": o.reminders_opt_in, "anonymized": o.anonymized}
            for o in db.scalars(stmt)]


class StatusIn(BaseModel):
    status: str
    tracking_code: str | None = None


@app.post("/admin/orders/{code}/status")
def admin_set_status(code: str, body: StatusIn, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    if body.status not in ORDER_STATUSES:
        raise HTTPException(422, f"Estado inválido. Opciones: {', '.join(ORDER_STATUSES)}")
    order = db.scalar(select(Order).where(Order.code == code.upper()))
    if order is None:
        raise HTTPException(404, "Pedido no encontrado.")
    order.status = body.status
    if body.tracking_code is not None:
        order.tracking_code = body.tracking_code.strip()[:40]
    db.commit()
    return {"code": order.code, "status": order.status, "tracking_code": order.tracking_code}


@app.post("/admin/orders/{code}/anonymize")
def admin_anonymize(code: str, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    """Derecho de supresión (Ley 25.326): elimina los datos personales del pedido y conserva los importes."""
    order = db.scalar(select(Order).where(Order.code == code.upper()))
    if order is None:
        raise HTTPException(404, "Pedido no encontrado.")
    orders.anonymize(order)
    db.commit()
    return {"code": order.code, "anonymized": True}


@app.get("/admin/orders.csv", response_class=PlainTextResponse)
def admin_csv(db: Session = Depends(get_db), _: None = Depends(require_admin)):
    """Planilla para despachar con Correo Argentino."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["codigo", "estado", "nombre", "apellido", "telefono", "email", "calle", "localidad", "provincia", "cp", "frascos", "total", "pago", "seguimiento"])
    for o in db.scalars(select(Order).where(Order.anonymized.is_(False)).order_by(Order.created_at)):
        w.writerow([o.code, o.status, o.first_names, o.last_names, o.phone, o.email, o.street, o.city, o.province,
                    o.postal_code, o.bottles, o.total, o.payment_method, o.tracking_code])
    return buf.getvalue()


@app.get("/admin/funnel")
def admin_funnel(db: Session = Depends(get_db), _: None = Depends(require_admin)):
    """Embudo de compra: usuarios únicos por etapa, para medir cuántos terminan comprando goteros."""
    stages = ["app_open", "view_product", "add_to_cart", "begin_checkout", "order_created"]
    users = {n: db.scalar(select(func.count(func.distinct(Event.anon_id))).where(Event.name == n)) or 0 for n in stages}
    bottles = db.scalar(select(func.coalesce(func.sum(Order.bottles), 0)).where(Order.status != "cancelado")) or 0
    return {"unique_users_by_stage": users, "orders": db.scalar(select(func.count(Order.id))) or 0, "bottles_sold": int(bottles)}
