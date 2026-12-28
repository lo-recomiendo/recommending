"""Reporte semanal de todas las fábricas, enviado a tu Telegram por @ATAlgoTradingbot (solo a ti)."""
import collections
import csv
import datetime as dt
import os
import sys
from pathlib import Path

import requests

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI / "trading"))
HOY = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()  # hora de Nueva York
DESDE = HOY - dt.timedelta(days=7)
NOMBRES = {
    "fabrica-reels": "Reels Amazon", "historias-pendientes": "Historias Amazon",
    "trading-semanal": "Reel semanal trading", "trading-educativo": "Reels educativos",
    "trading-mensual": "Reporte mensual", "trading-diario": "Resumen diario",
}


def _p(v, signo=True):
    return (f"{v:+.2f}" if signo else f"{v:.2f}").replace(".", ",") + " %"


def seccion_fabricas():
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if not (repo and tok):
        return ["🏭 Fábricas: (sin acceso a GitHub)"]
    r = requests.get(f"https://api.github.com/repos/{repo}/actions/runs",
                     params={"created": f">={DESDE.isoformat()}", "per_page": 100},
                     headers={"Authorization": f"Bearer {tok}"}, timeout=30).json()
    cuenta = collections.defaultdict(lambda: [0, 0])
    for run in r.get("workflow_runs", []):
        nombre = run.get("name", "")
        if nombre not in NOMBRES or run.get("status") != "completed":
            continue
        cuenta[nombre][0 if run.get("conclusion") == "success" else 1] += 1
    out = ["🏭 FÁBRICAS (últimos 7 días)"]
    if not cuenta:
        out.append("  Sin ejecuciones todavía")
    fallas = False
    for k, (ok, mal) in sorted(cuenta.items()):
        out.append(f"  {'✅' if not mal else '⚠️'} {NOMBRES[k]}: {ok} bien" + (f", {mal} con error" if mal else ""))
        fallas |= bool(mal)
    if fallas:
        out.append(f"  👉 Revisa los errores: https://github.com/{repo}/actions")
    return out


def seccion_amazon():
    f = AQUI / "salida" / "registro.csv"
    if not f.exists():
        return []
    filas = list(csv.DictReader(f.open(encoding="utf-8")))
    hechos, proximos = [], []
    for x in filas:
        try:
            cuando = dt.datetime.fromisoformat(x["cuando"]).date()
        except (KeyError, ValueError):
            continue
        if DESDE < cuando <= HOY:
            hechos.append(x)
        elif cuando > HOY:
            proximos.append(x)
    idi = collections.Counter(x.get("idioma") for x in hechos)
    out = ["🛒 REELS DE AMAZON (@lo_recomien2 y YouTube)",
           f"  Publicados: {len(hechos)} ({idi.get('en', 0)} en inglés, {idi.get('es', 0)} en español)",
           f"  Programados próximos días: {len(proximos)}"]
    for x in hechos[-3:]:
        out.append(f"  • {x.get('nombre', '')[:45]}")
    out.append("  💵 Ganancias: https://affiliate-program.amazon.com/p/reporting/earnings")
    return out


def seccion_etsy():
    return ["🖨️ ETSY (RecommendingPrints)",
            "  27 anuncios activos (24 productos + 3 paquetes)",
            "  📊 Visitas y ventas: https://www.etsy.com/your/shops/me/stats",
            "  📌 Pinterest: https://www.pinterest.com/business/hub/"]


def seccion_trading():
    out = ["📈 COPY TRADING (AT Algo Gold Breakout)"]
    try:
        import stats as st
        s = st.desde_myfxbook()
        mes = st.mes_en_curso(s)
        out += [f"  Últimos 7 días: {_p(st.ganancia_entre(s, DESDE, HOY))}"
                + (f" · En el mes: {_p(mes)}" if mes is not None else ""),
                f"  Desde el inicio: {_p(s['total'])} · Caída máx.: {_p(s['dd'], False)}"]
    except Exception as e:  # noqa: BLE001
        out.append(f"  ⚠️ Myfxbook: {e}")
    tok, uid = os.environ.get("IG_TRADING_TOKEN", "").strip(), os.environ.get("IG_TRADING_USER_ID", "").strip()
    if tok and uid:
        host = "graph.instagram.com" if tok.startswith("IG") else "graph.facebook.com"
        try:
            b = f"https://{host}/v21.0"
            u = requests.get(f"{b}/{uid}", params={"fields": "followers_count,media_count", "access_token": tok},
                             timeout=30).json()
            med = requests.get(f"{b}/{uid}/media", params={
                "fields": "like_count,comments_count,timestamp", "limit": 50, "access_token": tok}, timeout=30).json()
            sem = [m for m in med.get("data", []) if m.get("timestamp", "")[:10] > DESDE.isoformat()]
            likes = sum(m.get("like_count", 0) for m in sem)
            coms = sum(m.get("comments_count", 0) for m in sem)
            out.append(f"  📸 Instagram: {u.get('followers_count', '?')} seguidores · {len(sem)} reels esta semana "
                       f"({likes} me gusta, {coms} comentarios)")
        except Exception as e:  # noqa: BLE001
            out.append(f"  ⚠️ Instagram: {e}")
    bot, canal = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if bot and canal:
        n = requests.get(f"https://api.telegram.org/bot{bot}/getChatMemberCount", params={"chat_id": canal},
                         timeout=30).json().get("result", "?")
        out.append(f"  📣 Canal de Telegram: {n} miembros")
    out += ["  👥 Copiadores y comisión: app Axi Copy Trading → tu señal",
            "  🤝 Referidos: portal de afiliados de Axi"]
    return out


def seccion_clics():
    try:
        r = requests.get("https://contador.rcmstats.workers.dev/resumen", params={"dias": 7}, timeout=30).json()
    except Exception as e:  # noqa: BLE001
        return [f"👆 CLICS: no pude leer el contador ({e})"]
    t = r.get("total", {})
    def suma(pre):
        return sum(v for k, v in t.items() if k.startswith(pre))
    out = ["👆 VISITAS Y CLICS (últimos 7 días)",
           f"  Página de Amazon: {t.get('visita:amazon', 0)} visitas → {suma('amz:')} clics a productos"]
    nombres = {}
    f = AQUI / "docs" / "productos.json"
    if f.exists():
        import json
        nombres = {p["asin"]: p["nombre"] for p in json.loads(f.read_text(encoding="utf-8"))}
    top = sorted(((v, k[4:]) for k, v in t.items() if k.startswith("amz:")), reverse=True)[:5]
    for v, asin in top:
        out.append(f"    • {nombres.get(asin, asin)[:40]}: {v}")
    out.append(f"  Página de Etsy: {t.get('visita:etsy', 0)} visitas → {suma('etsy:')} clics a anuncios")
    out.append(f"  Página de copy trading: {t.get('visita:copia', 0)} visitas → "
               f"{t.get('axi:abrir', 0)} abrir cuenta, {t.get('axi:copiar', 0)} copiar, "
               f"{t.get('tg:canal', 0)} canal, {t.get('tg:bot', 0)} bot")
    out.append("  (Las compras y ventas se ven en Amazon y Etsy; esto cuenta los toques en tus páginas)")
    return out


def armar():
    partes = [f"📋 REPORTE SEMANAL — {DESDE.strftime('%d/%m')} al {HOY.strftime('%d/%m/%Y')}"]
    for f in (seccion_fabricas, seccion_clics, seccion_amazon, seccion_etsy, seccion_trading):
        try:
            partes.append("\n".join(f()))
        except Exception as e:  # noqa: BLE001
            partes.append(f"⚠️ {f.__name__}: {e}")
    return "\n\n".join(p for p in partes if p)


if __name__ == "__main__":
    texto = armar()
    print(texto)
    dueno, bot = os.environ.get("TELEGRAM_OWNER_ID", "").strip(), os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if dueno and bot:
        d = requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", data={
            "chat_id": dueno, "text": texto[:4096], "disable_web_page_preview": "true"}, timeout=30).json()
        print("Enviado a tu Telegram" if d.get("ok") else f"No se pudo enviar: {d}")
    else:
        print(f"No envío: falta TELEGRAM_OWNER_ID ({bool(dueno)}) o TELEGRAM_BOT_TOKEN ({bool(bot)})")
