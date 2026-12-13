"""Estadísticas de la cuenta "AT Algo Gold Breakout".

Fuente principal: API de Myfxbook (secretos MYFXBOOK_EMAIL y MYFXBOOK_PASSWORD).
Si no hay credenciales, usa trading/stats_manual.json (solo si tiene menos de 6 días).
"""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.parse import quote

import requests

AQUI = Path(__file__).parent
API = "https://www.myfxbook.com/api"


class SinDatos(Exception):
    pass


def _get(ruta, **params):
    q = "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params.items())
    r = requests.get(f"{API}/{ruta}?{q}", timeout=40)
    r.raise_for_status()
    d = r.json()
    if d.get("error"):
        raise SinDatos(f"Myfxbook {ruta}: {d.get('message')}")
    return d


def _fecha(s):
    return dt.datetime.strptime(s, "%m/%d/%Y").date()


def desde_myfxbook():
    email, clave = os.environ.get("MYFXBOOK_EMAIL"), os.environ.get("MYFXBOOK_PASSWORD")
    if not (email and clave):
        raise SinDatos("faltan MYFXBOOK_EMAIL / MYFXBOOK_PASSWORD")
    ses = _get("login.json", email=email, password=clave)["session"]
    try:
        cuentas = _get("get-my-accounts.json", session=ses)["accounts"]
        buscar = os.environ.get("MYFXBOOK_CUENTA", "").strip().lower()
        if not buscar:
            raise SinDatos("falta la variable MYFXBOOK_CUENTA (nombre de la cuenta en Myfxbook); "
                           "cuentas: " + ", ".join(c["name"] for c in cuentas))
        cuenta = next((c for c in cuentas if c["name"].strip().lower() == buscar), None) or \
            next((c for c in cuentas if buscar in c["name"].lower()), None)
        if not cuenta:
            raise SinDatos(f"no encontré '{buscar}' en Myfxbook; cuentas: " + ", ".join(c["name"] for c in cuentas))
        print(f"  Cuenta Myfxbook: {cuenta['name']}")
        hoy = dt.date.today()
        inicio = _fecha(cuenta["firstTradeDate"].split(" ")[0]) if cuenta.get("firstTradeDate") else hoy - dt.timedelta(days=365)
        dg = _get("get-daily-gain.json", session=ses, id=cuenta["id"],
                  start=inicio.isoformat(), end=hoy.isoformat())["dailyGain"]
        serie = sorted(((_fecha(x[0]["date"]), float(x[0]["value"])) for x in dg if x), key=lambda p: p[0])
        hist = _get("get-history.json", session=ses, id=cuenta["id"]).get("history", [])
    finally:
        try:
            _get("logout.json", session=ses)
        except Exception:  # noqa: BLE001
            pass

    if not serie:
        raise SinDatos("Myfxbook no devolvió la curva")
    fin = serie[-1][0]
    hace7 = fin - dt.timedelta(days=7)
    previo = [v for d, v in serie if d <= hace7]
    g_prev = previo[-1] if previo else 0.0
    semana = ((1 + serie[-1][1] / 100) / (1 + g_prev / 100) - 1) * 100

    ops = [h for h in hist if h.get("action", "").lower() in ("buy", "sell")]
    sem_ops = []
    for h in ops:
        try:
            cierre = dt.datetime.strptime(h["closeTime"], "%m/%d/%Y %H:%M").date()
        except (KeyError, ValueError):
            continue
        if cierre > hace7:
            sem_ops.append(float(h.get("profit", 0)))
    ganadas = sum(1 for p in (float(h.get("profit", 0)) for h in ops) if p > 0)
    return {
        "fecha": fin.isoformat(),
        "inicio": serie[0][0].isoformat(),
        "total": float(cuenta["gain"]),
        "semana": round(semana, 2),
        "dd": float(cuenta["drawdown"]),
        "operaciones": len(ops),
        "ganadoras_pct": round(100 * ganadas / len(ops), 1) if ops else None,
        "ops_semana": len(sem_ops),
        "curva": [[d.isoformat(), v] for d, v in serie],
        "fuente": "Myfxbook",
    }


def desde_manual():
    f = AQUI / "stats_manual.json"
    if not f.exists():
        raise SinDatos("no hay stats_manual.json")
    s = json.loads(f.read_text(encoding="utf-8"))
    edad = (dt.date.today() - dt.date.fromisoformat(s["fecha"])).days
    if edad > 6:
        raise SinDatos(f"stats_manual.json tiene {edad} días; no publico números viejos")
    return s


def obtener():
    try:
        return desde_myfxbook()
    except SinDatos as e:
        print(f"  ! {e}; pruebo stats_manual.json")
        return desde_manual()


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in obtener().items() if k != "curva"}, indent=2, ensure_ascii=False))
