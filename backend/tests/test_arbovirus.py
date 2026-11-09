import json

from app.arbovirus import SNAPSHOT_PATH, ArbovirusService
from app.settings import Settings


def good():
    snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    return {"bulletin": {**snap["bulletin"], "title": "BEN 999 · SE 50"}, "data": snap["data"], "retrievedAt": "2026-12-20T10:00:00Z", "source": "x"}


def test_fresh_fetch_then_cache():
    calls = []
    svc = ArbovirusService(Settings(arbovirus_cache_seconds=3600), fetch=lambda url: calls.append(url) or good())
    a = svc.get()
    b = svc.get()
    assert a["bulletin"]["title"] == "BEN 999 · SE 50" and a["stale"] is False and a["origin"] == "boletin"
    assert b["origin"] == "cache" and len(calls) == 1


def test_origin_down_falls_back_to_bundled_snapshot_marked_stale():
    def boom(url): raise RuntimeError("caído")
    r = ArbovirusService(Settings(), fetch=boom).get()
    assert r["stale"] is True and r["origin"] == "copia_incluida" and r["bulletin"]["number"] == 829


def test_origin_down_after_a_good_fetch_returns_last_good_copy():
    state = {"ok": True}
    def fetch(url):
        if state["ok"]: return good()
        raise RuntimeError("caído")
    svc = ArbovirusService(Settings(arbovirus_cache_seconds=0), fetch=fetch)
    svc.get()
    state["ok"] = False
    r = svc.get()
    assert r["stale"] is True and r["origin"] == "ultima_copia" and r["bulletin"]["title"] == "BEN 999 · SE 50"


def test_invalid_payload_is_not_cached():
    r = ArbovirusService(Settings(), fetch=lambda url: {"bulletin": {}, "data": {}}).get()
    assert r["stale"] is True and r["origin"] == "copia_incluida"


def test_forced_refresh_is_rate_limited():
    calls = []
    svc = ArbovirusService(Settings(arbovirus_cache_seconds=3600), fetch=lambda url: calls.append(1) or good())
    svc.get(force=True); svc.get(force=True); svc.get(force=True)
    assert len(calls) == 1


def test_endpoint_serves_dashboard(client):
    body = client.get("/v1/arbovirus", headers={"X-API-Key": "APPKEY"}).json()
    assert body["data"]["dengue"]["notified"] >= 0 and "stale" in body
