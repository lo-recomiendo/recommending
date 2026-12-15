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


def historia(reel, salida):
    capa = Image.new("RGBA", (render.W, render.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    txt, f = "LINK EN MI PERFIL ↑", render.F(60)
    w = d.textlength(txt, font=f)
    y = 1640
    d.rounded_rectangle(((render.W - w) / 2 - 46, y, (render.W + w) / 2 + 46, y + 112), 56, fill=render.ORO)
    d.text((render.W / 2, y + 56), txt, font=f, fill="#0E1420", anchor="mm")
    png = salida.with_suffix(".png")
    capa.save(png)
    render._ff("-i", str(reel), "-i", str(png), "-filter_complex", "[0][1]overlay=0:0,format=yuv420p",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "copy",
               "-movflags", "+faststart", str(salida))
    png.unlink()


def generar(tipo, stats=None):
    CARPETA.mkdir(parents=True, exist_ok=True)
    hoy = dt.date.today().isoformat()
    est = _estado()
    if tipo == "semanal":
        import stats as st
        s = stats or st.obtener()
        escenas, caption = contenido.semanal(s)
        nombre = f"{hoy}-semanal"
        (CARPETA.parent / "stats.json").write_text(json.dumps(
            {k: s.get(k) for k in ("fecha", "inicio", "total", "semana", "dd", "mensual")}), encoding="utf-8")
    elif tipo == "mensual":
        import stats as st
        s = stats or st.obtener()
        hasta = st.hoy_caracas().replace(day=1) - dt.timedelta(days=1)
        desde = hasta.replace(day=1) - dt.timedelta(days=1)
        escenas, caption = contenido.mensual(s, desde, hasta)
        nombre = f"{hoy}-mensual"
    else:
        i = est["educativo"]
        escenas, caption = contenido.educativo(i)
        nombre = f"{hoy}-tema{contenido.indice_tema(i) + 1}"
        est["educativo"] = i + 1
    reel = CARPETA / f"{nombre}.mp4"
    print(f"Generando {reel.name} ...")
    render.crear(escenas, reel)
    hist = CARPETA / f"{nombre}-historia.mp4"
    historia(reel, hist)
    PENDIENTE.write_text(json.dumps({"tipo": tipo, "reel": reel.name, "historia": hist.name,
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


def publicar():
    import instagram
    if not PENDIENTE.exists():
        print("Nada pendiente.")
        return
    import telegram
    p = json.loads(PENDIENTE.read_text(encoding="utf-8"))
    errores, mid, link = [], "", ""
    if telegram.activo():
        try:
            telegram.enviar_video(CARPETA / p["reel"], p["caption"])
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
    for e in errores:
        print(f"  ! {e}")
    nuevo = not REGISTRO.exists()
    with REGISTRO.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "tipo", "video", "instagram"])
        w.writerow([dt.date.today().isoformat(), p["tipo"], p["reel"], link or mid])
    PENDIENTE.unlink()
    if errores:
        sys.exit(1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "verificar":
        import instagram
        instagram.verificar()
    elif cmd == "generar":
        generar(sys.argv[2] if len(sys.argv) > 2 else "educativo")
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
        publicar()
    else:
        print(__doc__)
