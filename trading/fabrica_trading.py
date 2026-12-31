"""Fábrica de reels de AT Algo Gold Breakout.

  python trading/fabrica_trading.py verificar            -> prueba el token (no publica)
  python trading/fabrica_trading.py generar semanal      -> crea reel + historia con resultados reales
  python trading/fabrica_trading.py generar educativo    -> crea reel + historia del siguiente tema
  python trading/fabrica_trading.py publicar             -> espera a que el video esté en la web y lo publica
"""
import csv
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import contenido  # noqa: E402
import render  # noqa: E402

RAIZ = AQUI.parent
CARPETA = RAIZ / "docs" / "trading" / "v"
SITIO = os.environ.get("SITIO", "https://lo-recomiendo.github.io/recommending/")
PENDIENTE = AQUI / "pendiente.json"
ESTADO = AQUI / "estado.json"
REGISTRO = AQUI / "registro.csv"
GUARDAR = 10  # videos que se dejan en la web


def _estado():
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {"educativo": 0}


MAX_HISTORIA = 55.0  # Instagram corta las historias de más de 60 s


def historia(reel, salida, durs=None):
    capa = Image.new("RGBA", (render.W, render.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    txt, f = render.T("LINK EN MI PERFIL ↑", "LINK IN MY BIO ↑"), render.F(44)
    w = d.textlength(txt, font=f)
    y = 1585  # abajo, entre el aviso de riesgo y la barra de respuesta de Instagram: no tapa el logo ni textos
    d.rounded_rectangle(((render.W - w) / 2 - 30, y, (render.W + w) / 2 + 30, y + 80), 40, fill=render.ORO)
    d.text((render.W / 2, y + 40), txt, font=f, fill="#0E1420", anchor="mm")
    png = salida.with_suffix(".png")
    capa.save(png)
    total = sum(durs) if durs else None
    if total and total > MAX_HISTORIA:
        # corta al final de la última escena completa que entre en 55 s, con fundido (no corta frases)
        fin, t = 0.0, 0.0
        for d0 in durs:
            if t + d0 > MAX_HISTORIA:
                break
            t += d0
            fin = t
        fin = fin or MAX_HISTORIA
        fade = max(0.0, fin - 0.5)
        render._ff("-i", str(reel), "-i", str(png), "-filter_complex",
                   f"[0:v][1]overlay=0:0,fade=t=out:st={fade:.2f}:d=0.5,format=yuv420p[v];"
                   f"[0:a]afade=t=out:st={fade:.2f}:d=0.5[a]", "-map", "[v]", "-map", "[a]", "-t", f"{fin:.2f}",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "128k",
                   "-movflags", "+faststart", str(salida))
    else:
        render._ff("-i", str(reel), "-i", str(png), "-filter_complex", "[0][1]overlay=0:0,format=yuv420p",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "copy",
                   "-movflags", "+faststart", str(salida))
    png.unlink()


def _pendiente(lang):
    return PENDIENTE if lang == "es" else AQUI / f"pendiente-{lang}.json"


def generar(tipo, stats=None, lang="es"):
    """lang="en" hace la versión en inglés del mismo contenido (para educativo: el tema que salió hoy en español)."""
    CARPETA.mkdir(parents=True, exist_ok=True)
    hoy = dt.date.today().isoformat()
    est = _estado()
    render.set_lang(lang)
    C = contenido
    if lang == "en":
        import contenido_en as C
    suf = "" if lang == "es" else f"-{lang}"
    if tipo == "semanal":
        import stats as st
        s = stats or st.obtener()
        escenas, caption = C.semanal(s)
        nombre = f"{hoy}-semanal{suf}"
        (CARPETA.parent / "stats.json").write_text(json.dumps(
            {k: s.get(k) for k in ("fecha", "inicio", "total", "semana", "dd", "mensual")}), encoding="utf-8")
    elif tipo == "mensual":
        import stats as st
        s = stats or st.obtener()
        hasta = st.hoy_caracas().replace(day=1) - dt.timedelta(days=1)
        desde = hasta.replace(day=1) - dt.timedelta(days=1)
        escenas, caption = C.mensual(s, desde, hasta)
        nombre = f"{hoy}-mensual{suf}"
    else:
        if lang == "es":
            i = est["educativo"]
            est["educativo"] = i + 1
        else:
            i = est["educativo"] - 1  # el mismo tema que acaba de salir en español
        escenas, caption = C.educativo(i)
        nombre = f"{hoy}-tema{contenido.indice_tema(i) + 1}{suf}"
    reel = CARPETA / f"{nombre}.mp4"
    print(f"Generando {reel.name} ...")
    import animar  # mismas animaciones y dibujos que la clase semanal
    escenas = animar.animar_escenas(escenas)
    render.EFECTO = animar.efecto
    try:
        render.crear(escenas, reel)
    finally:
        render.EFECTO = None
    hist = CARPETA / f"{nombre}-historia.mp4"
    historia(reel, hist, getattr(render.crear, "duraciones", None))
    _pendiente(lang).write_text(json.dumps({"tipo": tipo, "lang": lang, "reel": reel.name, "historia": hist.name,
                                     "caption": caption}, ensure_ascii=False, indent=2), encoding="utf-8")
    ESTADO.write_text(json.dumps(est), encoding="utf-8")
    # deja solo los últimos videos en la web
    vids = sorted(CARPETA.glob("*.mp4"))
    for v in vids[:-2 * GUARDAR]:
        v.unlink()
    print(f"Listo: {reel.name} + {hist.name}")
    return reel


def _esperar(url):
    for _ in range(40):
        try:
            if requests.head(url, timeout=20, allow_redirects=True).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(15)
    raise RuntimeError(f"El video no apareció en la web: {url}")


def publicar(lang="es"):
    import instagram
    pend = _pendiente(lang)
    if not pend.exists():
        print("Nada pendiente.")
        return
    import telegram
    p = json.loads(pend.read_text(encoding="utf-8"))
    errores, mid, link = [], "", ""
    if telegram.activo():  # el canal recibe la versión en español y la en inglés
        try:
            telegram.enviar_video(CARPETA / p["reel"], p["caption"], lang)
        except Exception as e:  # noqa: BLE001
            errores.append(f"telegram: {e}")
    base = SITIO.rstrip("/") + "/trading/v/"
    try:
        _esperar(base + p["reel"])
        _esperar(base + p["historia"])
        mid, link = instagram.publicar(base + p["reel"], p["caption"], "REELS")
        try:
            instagram.publicar(base + p["historia"], tipo="STORIES")
        except Exception as e:  # noqa: BLE001
            print(f"  ! historia falló: {e}")
    except Exception as e:  # noqa: BLE001
        errores.append(f"instagram: {e}")
    import youtube
    yt = ""
    if youtube.activo():
        try:
            yt = youtube.subir(CARPETA / p["reel"], p["caption"], lang)
        except Exception as e:  # noqa: BLE001
            print(f"  ! youtube: {e}")  # no frena Instagram ni Telegram
    for e in errores:
        print(f"  ! {e}")
    nuevo = not REGISTRO.exists()
    with REGISTRO.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "tipo", "video", "instagram"])
        w.writerow([dt.date.today().isoformat(), p["tipo"] + ("" if lang == "es" else f"-{lang}"), p["reel"],
                    link or mid, yt])
    pend.unlink()
    if errores:
        sys.exit(1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "verificar":
        import instagram
        instagram.verificar()
        import youtube
        if youtube.activo():
            youtube.verificar()
    elif cmd == "generar":
        generar(sys.argv[2] if len(sys.argv) > 2 else "educativo", lang=sys.argv[3] if len(sys.argv) > 3 else "es")
    elif cmd == "diario":
        import stats as st
        import telegram
        s = st.desde_myfxbook()
        dia = st.hoy_caracas()
        txt = contenido.diario(s, dia)
        if txt is None:
            print(f"Sin operaciones el {dia}: no publico nada.")
        else:
            print(txt)
            telegram.enviar_texto(txt)
    elif cmd == "bienvenida":
        import telegram
        telegram.enviar_texto(contenido.BIENVENIDA, fijar=True)
    elif cmd == "publicar":
        publicar(sys.argv[2] if len(sys.argv) > 2 else "es")
    else:
        print(__doc__)
