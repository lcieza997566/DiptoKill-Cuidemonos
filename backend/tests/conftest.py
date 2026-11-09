import pytest
from fastapi.testclient import TestClient

from app import main
from app.settings import Settings


@pytest.fixture
def env(tmp_path):
    s = Settings(database_url=f"sqlite:///{tmp_path/'t.db'}", app_api_key="APPKEY", admin_api_key="ADMINKEY")
    main.app.dependency_overrides[main.get_settings] = lambda: s
    from app.arbovirus import ArbovirusService
    from app.db import make_engine, make_session_factory
    factory = make_session_factory(make_engine(s.database_url))
    main.app.dependency_overrides[main.get_session_factory] = lambda: factory

    def _offline(url):
        raise RuntimeError("sin red en las pruebas")

    svc = ArbovirusService(s, fetch=_offline)
    main.app.dependency_overrides[main.get_arbovirus] = lambda: svc
    yield s
    main.app.dependency_overrides.clear()


@pytest.fixture
def client(env):
    return TestClient(main.app)


H = {"X-API-Key": "APPKEY"}
A = {"X-Admin-Key": "ADMINKEY"}


def order_payload(**over):
    base = {
        "customer": {"first_names": "María José", "last_names": "Pérez Gómez", "age": 34, "email": "Maria@Example.com", "phone": "+54 9 11 5555-1234"},
        "address": {"street": "Av. Siempreviva 742", "city": "Ranelagh", "province": "Buenos Aires", "postal_code": "1886"},
        "items": [{"product_id": "diptokill-30ml-individual", "quantity": 1}],
        "shipping_method": "caba_gba", "payment_method": "transferencia", "notes": "", "privacy_accepted": True, "reminders_opt_in": True,
    }
    base.update(over)
    return base
