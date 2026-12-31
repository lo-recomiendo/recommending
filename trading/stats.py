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


def desde_myfxbook(permitir_viejo=False):
    """permitir_viejo=True: usa los datos aunque Myfxbook lleve días sin sincronizar (para la guía web)."""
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
        print(f"  Cuenta Myfxbook: {cuenta['name']} (actualizada {cuenta.get('lastUpdateDate')})")
        try:
            act = dt.datetime.strptime(cuenta["lastUpdateDate"], "%m/%d/%Y %H:%M").date()
            if (dt.date.today() - act).days > 3 and not permitir_viejo:
                raise SinDatos(f"Myfxbook no se actualiza desde {act}; revisa el EA de Myfxbook en el VPS")
        except (KeyError, ValueError):
            pass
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
    fin = dt.date.today()
    hace7 = fin - dt.timedelta(days=7)
    previo = [v for d, v in serie if d <= hace7]
    g_prev = previo[-1] if previo else 0.0
    semana = ((1 + serie[-1][1] / 100) / (1 + g_prev / 100) - 1) * 100

    sem_ops, cierres = [], []
    for h in hist:
        if h.get("action", "").lower() not in ("buy", "sell"):
            continue
        try:
            cierre = dt.datetime.strptime(h["closeTime"], "%m/%d/%Y %H:%M").date()
        except (KeyError, ValueError):
            continue
        cierres.append([cierre.isoformat(), float(h.get("profit", 0))])
        if cierre > hace7:
            sem_ops.append(float(h.get("profit", 0)))
    dias = (fin - serie[0][0]).days
    return {
        "fecha": fin.isoformat(),
        "inicio": serie[0][0].isoformat(),
        "total": float(cuenta["gain"]),
        "semana": round(semana, 2),
        "dd": float(cuenta["drawdown"]),
        "mensual": float(cuenta.get("monthly") or 0),
        "dias": dias,
        "ops_semana": len(sem_ops),
        "curva": [[d.isoformat(), v] for d, v in serie],
        "cierres": cierres,
        "actualizada": cuenta.get("lastUpdateDate", ""),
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


def hoy_caracas():
    return (dt.datetime.utcnow() - dt.timedelta(hours=4)).date()


def valor_en(s, fecha):
    """Ganancia acumulada (%) al cierre de 'fecha' (último punto de la curva en o antes)."""
    vals = [v for d, v in s["curva"] if dt.date.fromisoformat(d) <= fecha]
    return vals[-1] if vals else 0.0


def ganancia_entre(s, desde, hasta):
    """Ganancia compuesta (%) entre el cierre de 'desde' y el cierre de 'hasta'."""
    return ((1 + valor_en(s, hasta) / 100) / (1 + valor_en(s, desde) / 100) - 1) * 100


def mes_en_curso(s):
    """Ganancia (%) desde el cierre del mes anterior hasta la fecha de los datos. None si no hay curva."""
    if not s.get("curva"):
        return s.get("mes")
    fecha = dt.date.fromisoformat(s["fecha"])
    return ganancia_entre(s, fecha.replace(day=1) - dt.timedelta(days=1), fecha)


def obtener():
    try:
        return desde_myfxbook()
    except SinDatos as e:
        print(f"  ! {e}; pruebo stats_manual.json")
        return desde_manual()


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in obtener().items() if k != "curva"}, indent=2, ensure_ascii=False))
