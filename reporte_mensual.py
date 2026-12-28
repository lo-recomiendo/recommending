"""Reporte mensual de los canales (YouTube Recommending y AT Algo Gold Breakout), enviado a tu Telegram
por @ATAlgoTradingbot (solo a ti). Corre el día 1 de cada mes y compara con el mes anterior.

Usa datos públicos de YouTube (vistas, me gusta y comentarios por video, suscriptores del canal) y el
contador de clics de tus páginas. Guarda una foto de los números en salida/mensual.json para comparar.
"""
import collections
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import requests

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI / "trading"))
sys.path.insert(0, str(AQUI))
HOY = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()
FIN = HOY.replace(day=1) - dt.timedelta(days=1)  # último día del mes anterior
INI = FIN.replace(day=1)
if os.getenv("REPORTE_MES_ACTUAL") == "1":  # para probar a mitad de mes: del día 1 hasta hoy
    INI, FIN = HOY.replace(day=1), HOY
DIAS = (FIN - INI).days + 1
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
CANALES = {
    "recommending": ("🛒 RECOMMENDING (Amazon)", "UCbh1q8sEBeNxCIv5I06qYaA"),
    "atalgo": ("📈 AT ALGO GOLD BREAKOUT", "UCViZm1x47wGQSHLh7AB_0UA"),
}
HISTORIAL = AQUI / "salida" / "mensual.json"
API = "https://www.googleapis.com/youtube/v3"


def _n(x):
    return f"{int(x):,}"


def _dif(ahora, antes):
    if antes is None:
        return ""
    d = ahora - antes
    return f" ({'+' if d >= 0 else ''}{_n(d)} vs. mes anterior)"


def _get(tok, ruta, **params):
    r = requests.get(f"{API}/{ruta}", params=params, headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    r.raise_for_status()
    return r.json()


def _limpio(titulo):
    t = re.sub(r"#\S+", "", titulo)
    t = re.sub(r"^[^\wÁÉÍÓÚáéíóúÑñ¿¡]+", "", t)
    return re.sub(r"\s+", " ", t).strip()


def datos_canal(tok, cid):
    c = _get(tok, "channels", part="statistics,contentDetails", id=cid)["items"][0]
    st = c["statistics"]
    subidas = c["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    while True:
        p = _get(tok, "playlistItems", part="contentDetails", playlistId=subidas, maxResults=50,
                 **({"pageToken": token} if token else {}))
        viejo = False
        for it in p.get("items", []):
            f = dt.date.fromisoformat(it["contentDetails"].get("videoPublishedAt", "2000-01-01")[:10])
            if INI <= f <= FIN:
                ids.append(it["contentDetails"]["videoId"])
            elif f < INI:
                viejo = True
        token = p.get("nextPageToken")
        if viejo or not token:
            break
    videos = []
    for k in range(0, len(ids), 50):
        v = _get(tok, "videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k + 50]))
        for it in v.get("items", []):
            s = it["statistics"]
            videos.append({"titulo": it["snippet"]["title"], "vistas": int(s.get("viewCount", 0)),
                           "likes": int(s.get("likeCount", 0)), "coms": int(s.get("commentCount", 0)),
                           "idioma": it["snippet"].get("defaultAudioLanguage", "")[:2],
                           "largo": "PT" in it["contentDetails"]["duration"] and (
                               "H" in it["contentDetails"]["duration"]
                               or int(re.search(r"(\d+)M", it["contentDetails"]["duration"]).group(1)
                                      if re.search(r"(\d+)M", it["contentDetails"]["duration"]) else 0) >= 3)})
    return {"subs": int(st.get("subscriberCount", 0)), "vistas_total": int(st.get("viewCount", 0)),
            "videos_total": int(st.get("videoCount", 0)), "videos": videos}


def seccion_canal(clave, d, antes):
    nombre, _ = CANALES[clave]
    vids = d["videos"]
    vistas = sum(v["vistas"] for v in vids)
    likes = sum(v["likes"] for v in vids)
    coms = sum(v["coms"] for v in vids)
    a = (antes or {}).get(clave, {})
    out = [nombre,
           f"  Suscriptores: {_n(d['subs'])}{_dif(d['subs'], a.get('subs'))}",
           f"  Videos publicados en el mes: {len(vids)}",
           f"  Vistas de esos videos: {_n(vistas)} · promedio {vistas / max(1, len(vids)):.0f} por video",
           f"  Me gusta: {_n(likes)} · Comentarios: {_n(coms)}"]
    if "vistas_total" in a:
        out.append(f"  Vistas totales del canal: {_n(d['vistas_total'])}{_dif(d['vistas_total'], a['vistas_total'])}")
    idi = collections.defaultdict(lambda: [0, 0])
    for v in vids:
        if v["idioma"] in ("es", "en"):
            idi[v["idioma"]][0] += 1
            idi[v["idioma"]][1] += v["vistas"]
    if len(idi) == 2:
        out.append("  Por idioma: " + " · ".join(
            f"{'español' if k == 'es' else 'inglés'} {c[1] / max(1, c[0]):.0f} vistas/video" for k, c in sorted(idi.items())))
    largos = [v for v in vids if v["largo"]]
    if largos:
        out.append(f"  Clases largas: {len(largos)} · {sum(v['vistas'] for v in largos) / len(largos):.0f} vistas cada una")
    top = sorted(vids, key=lambda v: v["vistas"], reverse=True)
    if top:
        out.append("  🏆 Lo más visto:")
        out += [f"    {i}. {_limpio(v['titulo'])[:48]} — {_n(v['vistas'])}" for i, v in enumerate(top[:5], 1)]
        cola = [v for v in top if v["vistas"] == 0]
        if cola:
            out.append(f"  😴 Sin vistas: {len(cola)} videos")
    return out, vistas


def seccion_clics():
    try:
        r = requests.get("https://contador.rcmstats.workers.dev/resumen", params={"dias": DIAS}, timeout=30).json()
    except Exception as e:  # noqa: BLE001
        return [f"👆 CLICS: no pude leer el contador ({e})"], {}
    t = r.get("total", {})
    suma = lambda pre: sum(v for k, v in t.items() if k.startswith(pre))  # noqa: E731
    nombres = {}
    f = AQUI / "docs" / "productos.json"
    if f.exists():
        nombres = {p["asin"]: p["nombre"] for p in json.loads(f.read_text(encoding="utf-8"))}
    out = [f"👆 CLICS EN TUS PÁGINAS (últimos {DIAS} días)",
           f"  Amazon: {t.get('visita:amazon', 0)} visitas → {suma('amz:')} clics a productos"]
    top = sorted(((v, k[4:]) for k, v in t.items() if k.startswith("amz:")), reverse=True)[:5]
    out += [f"    • {nombres.get(a, a)[:42]}: {v}" for v, a in top]
    out.append(f"  Copy trading: {t.get('visita:copia', 0) + t.get('visita:copy', 0)} visitas a la guía → "
               f"{t.get('axi:abrir', 0)} abrir cuenta, {t.get('axi:copiar', 0)} copiar")
    out.append(f"  Etsy: {t.get('visita:etsy', 0)} visitas → {suma('etsy:')} clics")
    return out, t


def seccion_trading():
    out = ["💹 RESULTADOS DEL BOT"]
    try:
        import stats as st
        s = st.desde_myfxbook()
        out += [f"  {MESES[INI.month - 1].capitalize()}: {st.ganancia_entre(s, INI - dt.timedelta(days=1), FIN):+.2f} %".replace(".", ","),
                f"  Desde el inicio: {s['total']:+.2f} %".replace(".", ",") + " · Caída máx.: " + f"{s['dd']:.2f} %".replace(".", ",")]
    except Exception as e:  # noqa: BLE001
        out.append(f"  ⚠️ Myfxbook: {e}")
    bot, canal = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if bot and canal:
        n = requests.get(f"https://api.telegram.org/bot{bot}/getChatMemberCount", params={"chat_id": canal},
                         timeout=30).json().get("result", "?")
        out.append(f"  📣 Canal de Telegram: {n} miembros")
    out.append("  👥 Copiadores: app Axi Copy Trading · 🤝 Referidos: portal de afiliados de Axi")
    return out


def consejos(datos):
    out = ["💡 PARA EL PRÓXIMO MES"]
    rec = datos.get("recommending")
    if rec and rec["videos"]:
        top = sorted(rec["videos"], key=lambda v: v["vistas"], reverse=True)[:3]
        out.append("  Amazon: busca más productos parecidos a " + ", ".join(_limpio(v["titulo"])[:28] for v in top) + ".")
    at = datos.get("atalgo")
    if at and at["videos"]:
        cortos = [v for v in at["videos"] if not v["largo"]]
        top = sorted(cortos, key=lambda v: v["vistas"], reverse=True)[:3]
        if top:
            out.append("  AT Algo: los temas que más atrajeron fueron " + "; ".join(_limpio(v["titulo"])[:32] for v in top)
                       + ". Dime y hago más lecciones de esos temas.")
    out.append("  💵 Ventas de Amazon: https://affiliate-program.amazon.com/p/reporting/earnings")
    out.append("  📊 YouTube Studio: https://studio.youtube.com")
    return out


def armar():
    antes = {}
    if HISTORIAL.exists():
        hist = json.loads(HISTORIAL.read_text(encoding="utf-8"))
        previos = sorted(k for k in hist if k < INI.isoformat()[:7])
        antes = hist[previos[-1]] if previos else {}
    titulo = (f"📋 REPORTE MENSUAL — {MESES[INI.month - 1]} {INI.year}"
              + (f" (del {INI.day} al {FIN.day})" if os.getenv("REPORTE_MES_ACTUAL") == "1" else ""))
    partes, datos, foto = [titulo], {}, {}
    try:
        import youtube
        tok = youtube._token()
        for clave, (_, cid) in CANALES.items():
            try:
                d = datos_canal(tok, cid)
                datos[clave] = d
                lineas, vistas = seccion_canal(clave, d, antes)
                partes.append("\n".join(lineas))
                foto[clave] = {"subs": d["subs"], "vistas_total": d["vistas_total"], "vistas_mes": vistas,
                               "videos_mes": len(d["videos"])}
            except Exception as e:  # noqa: BLE001
                partes.append(f"⚠️ {CANALES[clave][0]}: {e}")
    except Exception as e:  # noqa: BLE001
        partes.append(f"⚠️ YouTube: {e}")
    for f in (seccion_clics, seccion_trading):
        try:
            r = f()
            partes.append("\n".join(r[0] if isinstance(r, tuple) else r))
        except Exception as e:  # noqa: BLE001
            partes.append(f"⚠️ {f.__name__}: {e}")
    partes.append("\n".join(consejos(datos)))
    if os.getenv("REPORTE_MES_ACTUAL") != "1" and foto:
        hist = json.loads(HISTORIAL.read_text(encoding="utf-8")) if HISTORIAL.exists() else {}
        hist[INI.isoformat()[:7]] = foto
        HISTORIAL.parent.mkdir(exist_ok=True)
        HISTORIAL.write_text(json.dumps(hist, indent=1, ensure_ascii=False), encoding="utf-8")
    return "\n\n".join(partes)


def enviar(texto):
    dueno, bot = os.environ.get("TELEGRAM_OWNER_ID", "").strip(), os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not (dueno and bot):
        print(f"No envío: falta TELEGRAM_OWNER_ID ({bool(dueno)}) o TELEGRAM_BOT_TOKEN ({bool(bot)})")
        return
    trozos, actual = [], ""
    for p in texto.split("\n\n"):  # Telegram admite 4096 caracteres por mensaje
        if len(actual) + len(p) + 2 > 3900:
            trozos.append(actual)
            actual = ""
        actual += ("\n\n" if actual else "") + p
    trozos.append(actual)
    for t in trozos:
        d = requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", data={
            "chat_id": dueno, "text": t, "disable_web_page_preview": "true"}, timeout=30).json()
        print("Enviado a tu Telegram" if d.get("ok") else f"No se pudo enviar: {d}")


if __name__ == "__main__":
    texto = armar()
    print(texto)
    enviar(texto)
