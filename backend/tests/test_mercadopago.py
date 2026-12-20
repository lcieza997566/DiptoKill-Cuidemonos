import hashlib
import hmac
import smtplib
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

import httpx

from app import main, mercadopago as mp, notify
from app.db import make_engine, make_session_factory, _add_missing_columns
from app.models import Order
from app.settings import Settings
from tests.conftest import H, A, order_payload

SECRET = "webhook-secret-de-prueba"


class FakeMP:
    """Cliente de Mercado Pago simulado: devuelve lo que se le indique."""

    def __init__(self, payment=None, fail=False):
        self.payment, self.fail, self.preferences = payment, fail, []

    def create_preference(self, order):
        if self.fail:
            raise mp.MercadoPagoError("Mercado Pago respondió 500.")
        self.preferences.append(order.code)
        return {"id": "PREF-1", "init_point": "https://www.mercadopago.com.ar/checkout/v1/redirect?pref_id=PREF-1"}

    def get_payment(self, payment_id):
        if self.fail:
            raise mp.MercadoPagoError("Mercado Pago respondió 500.")
        return self.payment


def settings(**kw):
    values = {"app_api_key": "APPKEY", "admin_api_key": "ADMINKEY", "public_base_url": "https://pc.tail1234.ts.net",
              "mp_access_token": "TOKEN-SECRETO", "mp_webhook_secret": SECRET}
    values.update(kw)
    return Settings(**values)


def sign(data_id, request_id="req-123", ts="1742505638683", secret=SECRET):
    manifest = f"id:{data_id};request-id:{request_id};ts:{ts};"
    return {"x-signature": f"ts={ts},v1={hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()}", "x-request-id": request_id}


def use(client_fake, s=None):
    s = s or settings()
    main.app.dependency_overrides[main.get_settings] = lambda: s
    main.app.dependency_overrides[main.get_mp_client] = lambda: client_fake


def new_mp_order(client, **over):
    return client.post("/v1/orders", json=order_payload(payment_method="mercadopago", **over), headers=H).json()


# ------------------------------------------------------------------ preferencia
def test_preference_matches_order_total_and_uses_https_urls(client, env):
    fake = FakeMP(); use(fake)
    o = new_mp_order(client)
    assert o["payment"]["checkout_url"].startswith("https://www.mercadopago.com.ar/")
    order = _load(o["code"])
    pref = mp.build_preference(order, settings())
    assert sum(i["unit_price"] * i["quantity"] for i in pref["items"]) == order.total == 10430 + 3900
    assert pref["external_reference"] == order.code and pref["auto_return"] == "approved"
    assert pref["notification_url"] == "https://pc.tail1234.ts.net/webhooks/mercadopago"
    assert all(u.startswith("https://") for u in pref["back_urls"].values())
    assert "TOKEN" not in str(pref)


def _load(code):
    factory = main.app.dependency_overrides[main.get_session_factory]()
    with factory() as db:
        from sqlalchemy import select
        order = db.scalar(select(Order).where(Order.code == code))
        _ = order.items
        return order


def test_checkout_is_created_once_and_failure_does_not_lose_the_order(client, env):
    fake = FakeMP(); use(fake)
    o = new_mp_order(client)
    r = client.post(f"/v1/orders/{o['code']}/mercadopago", headers={**H, "X-Order-Token": o["access_token"]})
    assert r.status_code == 200 and fake.preferences == [o["code"]]          # no se crea una segunda preferencia

    use(FakeMP(fail=True))
    bad = new_mp_order(client)
    assert bad["code"] and bad["payment"]["checkout_url"] is None and "500" in bad["payment"]["note"]
    use(FakeMP())                                                              # Mercado Pago vuelve: se puede reintentar
    ok = client.post(f"/v1/orders/{bad['code']}/mercadopago", headers={**H, "X-Order-Token": bad["access_token"]}).json()
    assert ok["payment"]["checkout_url"]


def test_concurrent_checkout_retries_create_one_preference(client, env):
    use(None)
    o = new_mp_order(client)

    class SlowMP(FakeMP):
        def create_preference(self, order):
            time.sleep(0.05)
            return super().create_preference(order)

    fake = SlowMP()
    use(fake)
    start = Barrier(3)

    def retry():
        start.wait()
        return client.post(
            f"/v1/orders/{o['code']}/mercadopago",
            headers={**H, "X-Order-Token": o["access_token"]},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(retry) for _ in range(2)]
        start.wait()
        responses = [request.result() for request in requests]

    assert all(response.status_code == 200 for response in responses)
    assert fake.preferences == [o["code"]]
    assert responses[0].json()["payment"]["checkout_url"] == responses[1].json()["payment"]["checkout_url"]


def test_retry_needs_the_order_token_and_a_pending_mercadopago_order(client, env):
    use(FakeMP())
    o = new_mp_order(client)
    assert client.post(f"/v1/orders/{o['code']}/mercadopago", headers=H).status_code == 404
    t = client.post("/v1/orders", json=order_payload(payment_method="transferencia"), headers=H).json()
    assert client.post(f"/v1/orders/{t['code']}/mercadopago", headers={**H, "X-Order-Token": t["access_token"]}).status_code == 409


# ------------------------------------------------------------------ firma
def test_signature_verification():
    h = sign("123456")
    assert mp.verify_signature(SECRET, h["x-signature"], h["x-request-id"], "123456")
    assert not mp.verify_signature("otra-clave", h["x-signature"], h["x-request-id"], "123456")
    assert not mp.verify_signature(SECRET, h["x-signature"], "otro-request", "123456")
    assert not mp.verify_signature(SECRET, h["x-signature"], h["x-request-id"], "999999")
    assert not mp.verify_signature(SECRET, "", "x", "1") and not mp.verify_signature(SECRET, "ts=1", "x", "1")
    h2 = sign("abc123xyz")                                    # los ids alfanuméricos se firman en minúsculas
    assert mp.verify_signature(SECRET, h2["x-signature"], h2["x-request-id"], "ABC123XYZ")


# ------------------------------------------------------------------ webhook
def payment_for(order_code, amount, status="approved", pid=987654321, **extra):
    return {"id": pid, "status": status, "status_detail": "accredited", "external_reference": order_code,
            "transaction_amount": amount, "currency_id": "ARS", **extra}


def post_hook(client, data_id="987654321", signed=True, **kw):
    headers = sign(data_id) if signed else {}
    return client.post(f"/webhooks/mercadopago?data.id={data_id}&type=payment", headers=headers, **kw)


def status_of(client, code):
    return next(o for o in client.get("/admin/orders", headers=A).json() if o["code"] == code)


def test_approved_payment_marks_the_order_paid_once(client, env):
    o_total = 10430 + 3900
    use(FakeMP(payment=None))
    o = new_mp_order(client)
    use(FakeMP(payment=payment_for(o["code"], o_total)))
    assert post_hook(client).json() == {"result": "pagado"}
    row = status_of(client, o["code"])
    assert row["status"] == "pagado" and row["mp_payment_id"] == "987654321" and row["paid_at"]
    first_paid_at = row["paid_at"]
    assert post_hook(client).json() == {"result": "pagado"}                      # el mismo aviso otra vez: idempotente
    assert status_of(client, o["code"])["paid_at"] == first_paid_at
    # el cliente ve el estado en la app
    got = client.get(f"/v1/orders/{o['code']}", headers={**H, "X-Order-Token": o["access_token"]}).json()
    assert got["status"] == "pagado"


def test_forged_or_unsigned_notification_is_rejected(client, env):
    use(FakeMP(payment=payment_for("DK-AAAAAA", 1)))
    assert post_hook(client, signed=False).status_code == 401
    r = client.post("/webhooks/mercadopago?data.id=987654321&type=payment", headers={**sign("987654321", secret="clave-robada")})
    assert r.status_code == 401


def test_webhook_is_disabled_without_secret(client, env):
    use(FakeMP(payment=payment_for("DK-AAAAAA", 1)), settings(mp_webhook_secret=""))
    assert post_hook(client, signed=False).status_code == 503


def test_amount_mismatch_never_marks_paid(client, env):
    use(FakeMP()); o = new_mp_order(client)
    use(FakeMP(payment=payment_for(o["code"], 1.0)))
    assert post_hook(client).json() == {"result": "importe_distinto"}
    row = status_of(client, o["code"])
    assert row["status"] == "pago_pendiente" and "importe distinto" in row["payment_note"]


def test_pending_rejected_refund_and_unknown_order(client, env):
    use(FakeMP()); o = new_mp_order(client)
    total = 10430 + 3900
    use(FakeMP(payment=payment_for(o["code"], total, status="rejected")))
    assert post_hook(client).json() == {"result": "rejected"} and status_of(client, o["code"])["status"] == "pago_pendiente"
    use(FakeMP(payment=payment_for(o["code"], total)));  post_hook(client)
    use(FakeMP(payment=payment_for(o["code"], total, status="refunded")))
    assert post_hook(client).json() == {"result": "reembolsado"} and status_of(client, o["code"])["status"] == "reembolsado"
    use(FakeMP(payment=payment_for("DK-ZZZZZZ", total)))
    assert post_hook(client).json() == {"ignored": True}
    assert client.post("/webhooks/mercadopago?data.id=1&type=merchant_order", headers=sign("1")).json() == {"ignored": True}


def test_mercado_pago_outage_makes_the_webhook_fail_so_it_gets_retried(client, env):
    use(FakeMP(fail=True))
    assert post_hook(client).status_code == 502


def test_webhook_needs_mercadopago_configured(client, env):
    main.app.dependency_overrides[main.get_mp_client] = lambda: None
    assert post_hook(client).status_code == 503


def test_paid_order_already_shipped_is_not_moved_back(client, env):
    use(FakeMP()); o = new_mp_order(client)
    client.post(f"/admin/orders/{o['code']}/status", json={"status": "enviado", "tracking_code": "AR1"}, headers=A)
    use(FakeMP(payment=payment_for(o["code"], 10430 + 3900)))
    post_hook(client)
    assert status_of(client, o["code"])["status"] == "enviado"


# ------------------------------------------------------------------ páginas de retorno y diagnóstico
def test_return_pages_escape_input_and_unknown_state_is_404(client):
    page = client.get("/pago/exito?pedido=<script>alert(1)</script>")
    assert page.status_code == 200 and "<script>alert(1)" not in page.text and "&lt;script&gt;" in page.text
    assert client.get("/pago/hackeado").status_code == 404


def test_health_reports_mercadopago_state_without_secrets(client, env):
    use(FakeMP())
    body = client.get("/health").json()
    assert body["mercadopago_token_set"] and body["mercadopago_webhook_secret_set"] and body["public_base_url_https"]
    assert "TOKEN-SECRETO" not in str(body) and SECRET not in str(body)


# ------------------------------------------------------------------ email y migración
def test_email_is_sent_on_new_order_and_on_payment_and_failures_are_swallowed(client, env, monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=0): sent.append(("connect", host))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): pass
        def login(self, u, p): pass
        def send_message(self, msg): sent.append((msg["Subject"], msg.get_content()))

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    use(FakeMP(), settings(smtp_host="smtp.example.com", smtp_user="u", smtp_password="p", notify_email_to="ventas@example.com"))
    o = new_mp_order(client)
    use(FakeMP(payment=payment_for(o["code"], 10430 + 3900)), settings(smtp_host="smtp.example.com", notify_email_to="ventas@example.com"))
    post_hook(client)
    subjects = [x[0] for x in sent if x[0] != "connect"]
    assert any("Pedido nuevo" in s for s in subjects) and any("PAGO CONFIRMADO" in s for s in subjects)
    body = next(x[1] for x in sent if x[0] != "connect" and "Pedido nuevo" in x[0])
    assert o["code"] in body and "María José" in body

    class BoomSMTP(FakeSMTP):
        def __enter__(self): raise OSError("sin red")

    monkeypatch.setattr(smtplib, "SMTP", BoomSMTP)
    assert new_mp_order(client)["code"]                                   # un fallo de email no impide el pedido


def test_old_database_gets_the_new_payment_columns(tmp_path):
    from sqlalchemy import inspect, text
    engine = make_engine(f"sqlite:///{tmp_path/'old.db'}")
    make_session_factory(engine)
    with engine.begin() as c:
        for col in ("mp_preference_id", "mp_init_point", "mp_payment_id", "paid_at", "payment_note"):
            c.execute(text(f"ALTER TABLE orders DROP COLUMN {col}"))
    assert "mp_init_point" not in {c["name"] for c in inspect(engine).get_columns("orders")}
    _add_missing_columns(engine)
    assert {"mp_preference_id", "mp_init_point", "mp_payment_id", "paid_at", "payment_note"} <= {c["name"] for c in inspect(engine).get_columns("orders")}


# ------------------------------------------------------------------ cliente HTTP real (con transporte simulado)
def test_http_client_sends_bearer_token_and_never_leaks_it_in_errors(client, env):
    seen = []

    def handler(req: httpx.Request):
        seen.append((req.method, req.url.path, req.headers.get("authorization")))
        if req.url.path == "/checkout/preferences":
            return httpx.Response(201, json={"id": "P1", "init_point": "https://mp/checkout"})
        if req.url.path == "/v1/payments/555":
            return httpx.Response(200, json={"id": 555, "status": "approved"})
        return httpx.Response(401, json={"message": "invalid token TOKEN-SECRETO"})

    s = settings()
    c = mp.MercadoPagoClient(s, transport=httpx.MockTransport(handler))
    use(FakeMP()); o = new_mp_order(client)
    assert c.create_preference(_load(o["code"]))["init_point"] == "https://mp/checkout"
    assert c.get_payment("555")["status"] == "approved"
    assert all(a == "Bearer TOKEN-SECRETO" for _, _, a in seen)
    try:
        c.get_payment("12abc")
        raise AssertionError("debía rechazar un id no numérico")
    except mp.MercadoPagoError:
        pass
    bad = mp.MercadoPagoClient(s, transport=httpx.MockTransport(lambda r: httpx.Response(401, json={"message": "TOKEN-SECRETO"})))
    try:
        bad.get_payment("1")
    except mp.MercadoPagoError as exc:
        assert "401" in str(exc) and "TOKEN-SECRETO" not in str(exc)


def test_client_requires_token_and_https_public_url():
    try:
        mp.MercadoPagoClient(Settings())
        raise AssertionError
    except mp.MercadoPagoError:
        pass
    assert not mp.configured(Settings(mp_access_token="x", public_base_url="http://inseguro"))
    assert mp.configured(Settings(mp_access_token="x", public_base_url="https://ok.ts.net"))
