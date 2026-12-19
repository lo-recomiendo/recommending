"""Fábrica de reels de Amazon -> Zernio.

Uso:
  python fabrica.py cuentas            # muestra los IDs de tus cuentas en Zernio
  python fabrica.py crear              # solo genera los videos en /salida (para revisarlos)
  python fabrica.py publicar           # genera + sube + programa en Zernio
  python fabrica.py publicar --ahora   # publica de inmediato en vez de programar
  python fabrica.py auto               # TODO automático: busca tendencias + crea + programa
  python fabrica.py buscar             # solo busca productos y los agrega a productos.csv
"""
import argparse
import csv
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

AQUI = Path(__file__).parent
load_dotenv(AQUI / ".env")

import guion  # noqa: E402
import tendencias  # noqa: E402
import feed  # noqa: E402
import video  # noqa: E402
import zernio  # noqa: E402

REGISTRO = AQUI / "salida" / "registro.csv"
PAGINA = AQUI / "docs" / "productos.json"


def agregar_a_pagina(p, g):
    """Pone el producto arriba de la página de links (docs/productos.json)."""
    tag = os.getenv("AMAZON_TAG", "")
    lista = json.loads(PAGINA.read_text(encoding="utf-8")) if PAGINA.exists() else []
    lista = [x for x in lista if x["asin"] != p["asin"]]
    lista.insert(0, {
        "asin": p["asin"], "nombre": p["nombre"],
        "beneficios": [b for b in p["beneficios"].split("|") if b][:3],
        "imagen": p.get("imagen_url") or "",
        "link": f"https://www.amazon.com/dp/{p['asin']}" + (f"?tag={tag}" if tag else ""),
        "fecha": datetime.now().strftime("%Y-%m-%d"),
    })
    PAGINA.parent.mkdir(exist_ok=True)
    PAGINA.write_text(json.dumps(lista[:300], ensure_ascii=False, indent=1), encoding="utf-8")
    feed.generar()


def productos():
    with open(AQUI / "productos.csv", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r.get("asin")]


def ya_hechos():
    if not REGISTRO.exists():
        return set()
    with open(REGISTRO, encoding="utf-8") as f:
        return {r["asin"] for r in csv.DictReader(f) if r["estado"] == "programado"}


CAMPOS_REG = ["fecha", "asin", "idioma", "nombre", "video", "estado", "cuando", "detalle"]


def anotar(fila):
    if REGISTRO.exists():
        with open(REGISTRO, encoding="utf-8") as f:
            filas = list(csv.DictReader(f))
            cabecera = filas and list(filas[0].keys())
        if filas and "idioma" not in cabecera:  # migra el registro viejo
            with open(REGISTRO, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=CAMPOS_REG, extrasaction="ignore")
                w.writeheader()
                w.writerows({**r, "idioma": r.get("idioma") or "en"} for r in filas)
    nuevo = not REGISTRO.exists()
    with open(REGISTRO, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_REG, extrasaction="ignore")
        if nuevo:
            w.writeheader()
        w.writerow(fila)


def horarios(n):
    """Reparte n publicaciones en las HORAS_PUBLICACION de los próximos días."""
    tz = ZoneInfo(os.getenv("ZONA_HORARIA", "America/New_York"))
    horas = [h.strip() for h in os.getenv("HORAS_PUBLICACION", "09:00,13:00,19:00").split(",")]
    ahora, dia, out = datetime.now(tz), datetime.now(tz).date(), []
    ocupados = set()
    if REGISTRO.exists():
        with open(REGISTRO, encoding="utf-8") as f:
            ocupados = {r["cuando"] for r in csv.DictReader(f) if r.get("estado") == "programado"}
    while len(out) < n:
        for h in horas:
            hh, mm = map(int, h.split(":"))
            t = datetime(dia.year, dia.month, dia.day, hh, mm, tzinfo=tz)
            if t > ahora + timedelta(minutes=20) and len(out) < n and t.isoformat() not in ocupados:
                out.append(t.isoformat())
        dia += timedelta(days=1)
    return out


def fabricar(p, idioma, voz_id):
    imgs = [AQUI / x.strip() for x in p["imagenes"].split(";") if x.strip()]
    faltan = [str(i) for i in imgs if not i.exists()]
    if not imgs or faltan:
        raise FileNotFoundError(f"faltan imágenes: {faltan or 'ninguna en el CSV'}")
    g = guion.crear_guion(p, idioma)
    nombre = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{p['asin']}_{p['nombre']}")[:60]
    salida = AQUI / "salida" / f"{nombre}.mp4"
    aviso = "#ad · Link de afiliado" if idioma == "es" else "#ad · Affiliate link"
    if os.getenv("REELS_PRO", "0") == "1":
        try:
            import video2
            video2.crear_reel_pro(g["segmentos"], imgs, salida, voz_id, aviso, p["nombre"], os.getenv("MUSICA") or None)
        except Exception as e:  # noqa: BLE001  si algo falla, el reel clásico sale igual
            print(f"  ! reel pro falló ({e}); uso el clásico", flush=True)
            video.crear_reel(g["segmentos"], imgs, salida, voz_id, aviso, os.getenv("MUSICA") or None)
    else:
        video.crear_reel(g["segmentos"], imgs, salida, voz_id, aviso, os.getenv("MUSICA") or None)
    (salida.with_suffix(".txt")).write_text(g["caption_final"], encoding="utf-8")
    return salida, g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["cuentas", "buscar", "crear", "publicar", "auto", "muestra"])
    ap.add_argument("--ahora", action="store_true", help="publicar ya, sin programar")
    ap.add_argument("--max", type=int, default=int(os.getenv("REELS_POR_DIA", "3")), help="máximo de reels por corrida")
    a = ap.parse_args()

    if a.accion == "muestra":  # reel + historia de prueba con el último producto, sin publicar nada
        import shutil
        import video2
        # usa el último producto ya guardado (no gasta créditos de Rainforest)
        p = dict(productos()[-1])
        img = AQUI / "assets" / "productos" / f"{p['asin']}_muestra.jpg"
        img.parent.mkdir(parents=True, exist_ok=True)
        tendencias._bajar(p["imagen_url"], img)
        p["imagenes"] = img.relative_to(AQUI).as_posix()
        idioma = os.getenv("IDIOMA_MUESTRA", "en")
        voz = os.getenv("VOZ_ES", "es-US-PalomaNeural") if idioma == "es" else os.getenv("VOZ_EN", "en-US-AriaNeural")
        os.environ["REELS_PRO"] = "1"
        (AQUI / "salida").mkdir(exist_ok=True)
        ruta, g = fabricar(p, idioma, voz)
        d = AQUI / "docs" / "muestra"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(ruta, d / f"reel-{idioma}.mp4")
        video2.crear_historia_pro(ruta, d / f"historia-{idioma}.mp4", "LINK EN MI PERFIL ↑" if idioma == "es" else "LINK IN BIO ↑")
        print(f"✓ muestra lista: docs/muestra/reel-{idioma}.mp4 ({p['nombre']})")
        return

    if a.accion == "cuentas":
        for c in zernio.cuentas():
            print(f"{c.get('platform', '?'):10} {c.get('_id')}  {c.get('username') or c.get('name', '')}"
                  f"  profileId={c.get('profileId')}")
        return

    ids = [os.getenv(f"ZERNIO_{x}_ID") for x in ("INSTAGRAM", "TIKTOK", "YOUTUBE", "FACEBOOK")]
    if a.accion in ("publicar", "auto") and not any(ids):
        print("⚠ Aún no hay IDs de cuentas. Copia estos IDs a los Secrets y vuelve a correr:\n")
        for c in zernio.cuentas():
            print(f"  ZERNIO_{str(c.get('platform', '?')).upper()}_ID = {c.get('_id')}"
                  f"   ({c.get('username') or c.get('name', '')})   ZERNIO_PROFILE_ID = {c.get('profileId')}")
        return

    if a.accion in ("buscar", "auto"):
        publicados = zernio.asins_recientes() if os.getenv("ZERNIO_API_KEY") else set()
        if publicados:
            print(f"  · {len(publicados)} productos ya publicados en Zernio (no se repiten)")
        vistos = {p["asin"] for p in productos()} | publicados
        pendientes_ya = [p for p in productos() if p["asin"] not in ya_hechos() | publicados]
        falta = a.max if a.accion == "buscar" else max(0, a.max - len(pendientes_ya))
        if falta:
            tendencias.buscar(falta, vistos)
        if a.accion == "buscar":
            return
        a.accion = "publicar"

    # Rotación de idiomas por reel del día, ej. "en,en,es" = 2 en inglés + 1 en español
    idiomas = [x.strip() for x in os.getenv("IDIOMAS", os.getenv("IDIOMA", "en,en,es")).split(",") if x.strip()]
    voces = {"en": os.getenv("VOZ_EN", "en-US-AriaNeural"), "es": os.getenv("VOZ_ES", "es-US-PalomaNeural")}
    (AQUI / "salida").mkdir(exist_ok=True)
    hechos = ya_hechos()
    if os.getenv("ZERNIO_API_KEY") and a.accion == "publicar":
        hechos = hechos | zernio.asins_recientes()
    pendientes = [p for p in productos() if p["asin"] not in hechos][: a.max]
    if not pendientes:
        print("Nada nuevo en productos.csv")
        return
    cuandos = [None] * len(pendientes) if a.ahora else horarios(len(pendientes))

    for i, (p, cuando) in enumerate(zip(pendientes, cuandos)):
        idioma = idiomas[i % len(idiomas)]
        voz_id = voces.get(idioma, voces["en"])
        print(f"▶ [{idioma}] {p['asin']} · {p['nombre']}", flush=True)
        base = {"fecha": datetime.now().isoformat(timespec="seconds"), "asin": p["asin"], "idioma": idioma,
                "nombre": p["nombre"], "cuando": cuando or "ahora"}
        try:
            ruta, g = fabricar(p, idioma, voz_id)
            print(f"  ✓ video: {ruta.name}")
            if a.accion == "crear":
                anotar({**base, "video": ruta.name, "estado": "creado", "detalle": ""})
                continue
            url = zernio.subir_video(ruta)
            tags = [t.lstrip("#") for t in g["hashtags_final"].split()]
            res = zernio.publicar(url, g["caption_final"], g["caption_con_link"], p["nombre"], cuando, tags)
            post_id = (res.get("post") or res).get("_id", "")
            print(f"  ✓ Zernio: {'publicado' if not cuando else 'programado ' + cuando} ({post_id})")
            anotar({**base, "video": ruta.name, "estado": "programado", "detalle": post_id})
            agregar_a_pagina(p, g)
            if os.getenv("ZERNIO_INSTAGRAM_ID") and os.getenv("HISTORIAS", "1") == "1":
                try:  # la historia sale 5 min después del reel; si falla, el reel sigue igual
                    texto = "LINK EN MI PERFIL ↑" if idioma == "es" else "LINK IN BIO ↑"
                    destino = ruta.with_name(ruta.stem + "_historia.mp4")
                    if ruta.with_suffix(".json").exists():
                        import video2
                        hist = video2.crear_historia_pro(ruta, destino, texto)
                    else:
                        hist = video.crear_historia(ruta, destino, texto)
                    cuando_h = (datetime.fromisoformat(cuando) + timedelta(minutes=5)).isoformat() if cuando else None
                    rh = zernio.publicar_historia(zernio.subir_video(hist), cuando_h)
                    hp = AQUI / "salida" / "historias.csv"
                    nuevo_h = not hp.exists()
                    with open(hp, "a", newline="", encoding="utf-8") as fh:
                        wh = csv.DictWriter(fh, fieldnames=["post_id", "historia_id", "cuando"])
                        if nuevo_h:
                            wh.writeheader()
                        wh.writerow({"post_id": post_id, "historia_id": (rh.get("post") or rh).get("_id", ""),
                                     "cuando": cuando_h or "ahora"})
                    print(f"  ✓ historia: {cuando_h or 'ahora'}", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"  ! historia falló: {e}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  ✗ {e}")
            anotar({**base, "video": "", "estado": "error", "detalle": str(e)[:300]})


if __name__ == "__main__":
    main()
