"""
Tablero epidemiologico (BEN). Reutiliza el endpoint que ya funciona en la tienda web (ventas.diptokill-bt.com.ar/api/arbovirus),
que lee y procesa el ultimo Boletin Epidemiologico Nacional. Este servidor lo guarda en cache (para no leer un PDF de 25 MB
por cada apertura) y, si el origen no responde, devuelve la ultima copia buena marcada como "desactualizada".
"""
from __future__ import annotations

import json
import time
from typing import Any, Callable

import httpx

from .settings import ROOT, Settings

SNAPSHOT_PATH = ROOT / "data" / "arbovirus_snapshot.json"
MIN_SECONDS_BETWEEN_FORCED_REFRESH = 60


class ArbovirusService:
    def __init__(self, settings: Settings, fetch: Callable[[str], dict] | None = None) -> None:
        self._s = settings
        self._fetch = fetch or self._http_fetch
        self._cache: dict[str, Any] | None = None
        self._cached_at = 0.0
        self._last_forced = 0.0

    @staticmethod
    def _http_fetch(url: str) -> dict:
        r = httpx.get(url, timeout=httpx.Timeout(40.0, connect=10.0), headers={"Accept": "application/json"})
        r.raise_for_status()
        return r.json()

    @staticmethod
    def _valid(payload: dict) -> bool:
        try:
            d = payload["data"]["dengue"]
            return int(d["notified"]) >= 0 and len(d["provinces"]) >= 20 and bool(payload["bulletin"]["title"])
        except (KeyError, TypeError, ValueError):
            return False

    def _snapshot(self) -> dict:
        snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        return {"bulletin": snap["bulletin"], "data": snap["data"], "retrievedAt": None, "source": snap["bulletin"].get("url")}

    def get(self, force: bool = False) -> dict[str, Any]:
        now = time.time()
        fresh = self._cache is not None and now - self._cached_at < self._s.arbovirus_cache_seconds
        if force and now - self._last_forced < MIN_SECONDS_BETWEEN_FORCED_REFRESH:
            force = False  # limite: no leer el origen mas de una vez por minuto
        if fresh and not force:
            return {**self._cache, "stale": False, "origin": "cache"}
        if force:
            self._last_forced = now
        try:
            payload = self._fetch(self._s.arbovirus_upstream_url)
            if not self._valid(payload):
                raise ValueError("Respuesta del origen sin el formato esperado.")
            self._cache, self._cached_at = payload, now
            return {**payload, "stale": False, "origin": "boletin"}
        except Exception:  # noqa: BLE001 - cualquier falla del origen cae a la ultima copia buena
            fallback = self._cache or self._snapshot()
            return {**fallback, "stale": True, "origin": "ultima_copia" if self._cache else "copia_incluida"}
