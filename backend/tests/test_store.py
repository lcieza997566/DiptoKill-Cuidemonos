from urllib.parse import unquote

from app import catalog, orders
from tests.conftest import A, H, order_payload

ONE = [{"product_id": "diptokill-30ml-individual", "quantity": 1}]


def test_pricing_rules_match_the_web_store():
    q = catalog.quote(ONE, "caba_gba", "transferencia")
    assert (q.subtotal, q.transfer_discount, q.shipping, q.total) == (10430, 1565, 3900, 12765)   # 15% redondeado como JS
    assert catalog.quote(ONE, "interior", "mercadopago").total == 10430 + 5900          # sin descuento con Mercado Pago
    assert catalog.quote([{"product_id": "pack-vecinal-consorcio", "quantity": 1}], "interior", "mercadopago").shipping == 0
    big = catalog.quote([{"product_id": "pack-duo-hogar", "quantity": 3}], "interior", "mercadopago")
    assert big.subtotal == 53130 and big.shipping == 0 and big.bottles == 6


def test_quote_rejects_bad_input():
    for items, ship, pay in [([], "caba_gba", "mercadopago"), ([{"product_id": "x", "quantity": 1}], "caba_gba", "mercadopago"),
                             (ONE, "volando", "mercadopago"), (ONE, "retiro", "mercadopago"), (ONE, "caba_gba", "bitcoin"),
                             ([{"product_id": ONE[0]["product_id"], "quantity": 99}], "interior", "mercadopago")]:
        try:
            catalog.quote(items, ship, pay)
            raise AssertionError("debia fallar")
        except catalog.QuoteError:
            pass


def test_catalog_endpoint_and_api_key(client):
    assert client.get("/v1/catalog").status_code == 401
    body = client.get("/v1/catalog", headers=H).json()
    assert len(body["products"]) == 4 and "Buenos Aires" in body["provinces"] and body["show_list_price"] is False
    assert set(body["shipping"]) == {"caba_gba", "interior"}


def test_missing_api_key_disables_protected_routes_but_keeps_public_pages(client, env):
    from app import main
    from app.settings import Settings

    unconfigured = Settings(database_url=env.database_url, app_api_key="", admin_api_key="ADMINKEY")
    main.app.dependency_overrides[main.get_settings] = lambda: unconfigured
    assert client.get("/v1/catalog").status_code == 503
    assert client.get("/v1/catalog", headers=H).status_code == 503
    assert client.get("/health").status_code == 200
    assert client.get("/v1/privacy").status_code == 200
    assert client.get("/pago/exito").status_code == 200


def test_create_order_computes_total_on_the_server_and_returns_payment_and_whatsapp(client, env):
    r = client.post("/v1/orders", json=order_payload(), headers=H)
    assert r.status_code == 201
    o = r.json()
    assert o["code"].startswith("DK-") and o["total"] == 12765 and o["status"] == "pago_pendiente"
    assert o["payment"] == {"method": "transferencia", "alias": "laboratoriospincen", "holder": "Laboratorios Pincen S.A.", "amount": 12765, "reference": o["code"]}
    url = o["whatsapp_url"]
    assert url.startswith("https://wa.me/5491171102222?text=")
    text = unquote(url.split("text=")[1])
    assert o["code"] in text and "María José Pérez Gómez" in text and "$12.765" in text and "laboratoriospincen" in text
    assert "access_token" in o and len(o["access_token"]) >= 16


def test_order_validation_errors(client):
    bad = order_payload(customer={"first_names": "A", "last_names": "", "age": 17, "email": "x", "phone": "12"},
                        address={"street": "", "city": "", "province": "Narnia", "postal_code": "9"}, privacy_accepted=False)
    r = client.post("/v1/orders", json=bad, headers=H)
    assert r.status_code == 422
    errs = r.json()["detail"]["errors"]
    for key in ["customer.first_names", "customer.last_names", "customer.age", "customer.email", "customer.phone",
                "address.street", "address.province", "address.postal_code", "privacy_accepted"]:
        assert key in errs, key
    assert "mayor de 18" in errs["customer.age"]


def test_address_is_mandatory_pickup_does_not_exist_and_unknown_product_is_rejected(client):
    assert client.post("/v1/orders", json=order_payload(address={}), headers=H).status_code == 422      # siempre hace falta domicilio
    assert client.post("/v1/orders", json=order_payload(shipping_method="retiro"), headers=H).status_code == 422
    bad = order_payload(items=[{"product_id": "inexistente", "quantity": 1}])
    assert client.post("/v1/orders", json=bad, headers=H).status_code == 422


def test_customer_can_read_order_only_with_token(client):
    o = client.post("/v1/orders", json=order_payload(), headers=H).json()
    assert client.get(f"/v1/orders/{o['code']}", headers=H).status_code == 404
    assert client.get(f"/v1/orders/{o['code']}", headers={**H, "X-Order-Token": "otro"}).status_code == 404
    ok = client.get(f"/v1/orders/{o['code'].lower()}", headers={**H, "X-Order-Token": o["access_token"]})
    assert ok.status_code == 200 and "access_token" not in ok.json()


def test_admin_endpoints_status_csv_and_anonymize(client):
    o = client.post("/v1/orders", json=order_payload(), headers=H).json()
    assert client.get("/admin/orders").status_code == 401
    lst = client.get("/admin/orders", headers=A).json()
    assert lst[0]["customer"] == "María José Pérez Gómez" and lst[0]["email"] == "maria@example.com"
    r = client.post(f"/admin/orders/{o['code']}/status", json={"status": "enviado", "tracking_code": "AR123"}, headers=A)
    assert r.json() == {"code": o["code"], "status": "enviado", "tracking_code": "AR123"}
    assert client.post(f"/admin/orders/{o['code']}/status", json={"status": "inventado"}, headers=A).status_code == 422
    assert "María José" in client.get("/admin/orders.csv", headers=A).text
    assert client.post(f"/admin/orders/{o['code']}/anonymize", headers=A).json()["anonymized"] is True
    csv_text = client.get("/admin/orders.csv", headers=A).text
    assert "María" not in csv_text and "maria@example.com" not in csv_text
    after = client.get("/admin/orders", headers=A).json()[0]
    assert after["customer"] == "ANONIMIZADO ANONIMIZADO" and after["total"] == 12765 and after["anonymized"] is True
    assert "Ranelagh" not in after["address"] and "Buenos Aires" not in after["address"] and after["email"] == "anonimizado@invalid"


def test_privacy_text_names_the_controller(client):
    p = client.get("/v1/privacy").json()
    assert "30-70923985-2" in p["text"] and "Laboratorios Pincen S.A." in p["text"] and "mayor de 18" in p["text"]


def test_legal_pages_are_served_as_html(client):
    priv = client.get("/privacidad")
    assert priv.status_code == 200 and priv.headers["content-type"].startswith("text/html")
    assert "Política de Privacidad" in priv.text and "30-70923985-2" in priv.text and "info@laboratoriospincen.com.ar" in priv.text
    assert client.get("/privacidad.html").status_code == 200
    dele = client.get("/eliminar-datos")
    assert dele.status_code == 200 and "DK-XXXXXX" in dele.text and "5 días hábiles" in dele.text
    assert client.get("/eliminar-datos.html").status_code == 200
    css = client.get("/legal.css")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css") and "--verde" in css.text
    assert client.get("/legal").status_code == 200


def test_events_and_funnel(client):
    for name in ["app_open", "view_product", "add_to_cart", "begin_checkout"]:
        assert client.post("/v1/events", json={"anon_id": "abcdefgh12", "name": name, "props": {"p": "x"}}, headers=H).status_code == 204
    assert client.post("/v1/events", json={"anon_id": "abcdefgh12", "name": "hack"}, headers=H).status_code == 422
    client.post("/v1/orders", json=order_payload(), headers=H)
    f = client.get("/admin/funnel", headers=A).json()
    assert f["unique_users_by_stage"]["app_open"] == 1 and f["orders"] == 1 and f["bottles_sold"] == 1


def test_mercadopago_order_has_no_transfer_discount_and_reports_missing_configuration(client, env):
    o = client.post("/v1/orders", json=order_payload(payment_method="mercadopago"), headers=H).json()
    assert o["transfer_discount"] == 0 and o["total"] == 10430 + 3900
    assert o["payment"]["method"] == "mercadopago" and o["payment"]["checkout_url"] is None
    assert "no está configurado" in o["payment"]["note"]


def test_backup_script_creates_a_readable_copy(client, env, tmp_path):
    import sqlite3
    from tools.backup_db import backup
    client.post("/v1/orders", json=order_payload(), headers=H)
    db_file = tmp_path / "t.db"
    copy = backup(db_file, tmp_path / "bk")
    assert copy.exists()
    assert sqlite3.connect(copy).execute("select count(*) from orders").fetchone()[0] == 1
