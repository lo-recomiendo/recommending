"""Una vez por semana: reel + historia de un producto de la tienda de Etsy (Recommending Prints).

Va rotando por los 27 anuncios (paquetes primero, alternando tipo y color) y nunca repite hasta dar la vuelta.
Las etiquetas en español y bilingües se publican en español; el resto en inglés.

    python etsy_semanal.py            # programa el de esta semana en Zernio
    python etsy_semanal.py muestra    # solo crea el video (no publica)
"""
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).parent
LISTA = AQUI / "assets" / "etsy" / "listados.json"
ESTADO = AQUI / "salida" / "etsy_semanal.json"

# Guiones por tipo de producto: (gancho, 3 puntos, cierre)
GUIONES = {
    "en": {
        "bundle": ("Organize your whole kitchen with one printable set",
                   ["Pantry and spice labels that all match",
                    "Plus meal planner, cleaning schedule and inventory",
                    "Print at home and start today"]),
        "pantry-labels": ("Messy pantry? Labels fix it fast",
                          ["Ready-made labels for your jars and bins",
                           "Clean design that looks great on any shelf",
                           "Print at home in minutes"]),
        "spice-labels": ("Can't find the right spice again?",
                         ["Matching labels for all your spice jars",
                          "Easy to read at a glance",
                          "Instant download, print at home"]),
        "cleaning-schedule": ("A clean home without thinking about it",
                              ["Daily, weekly and monthly tasks in one plan",
                               "Just check them off as you go",
                               "Print it and stick it on the fridge"]),
        "kitchen-inventory": ("Stop buying what you already have",
                              ["Track your freezer, fridge and pantry",
                               "Less food waste, smarter shopping",
                               "Printable and reusable every week"]),
        "meal-planner": ("What's for dinner this week? Solved",
                         ["Plan every meal of the week on one page",
                          "Grocery list included",
                          "Print as many as you need"]),
    },
    "es": {
        "spanish-pantry-labels": ("Tu despensa ordenada y en español",
                                  ["Etiquetas listas para frascos y envases",
                                   "Un diseño limpio que se ve bonito",
                                   "Las imprimes en casa en minutos"]),
        "bilingual-pantry-labels": ("Etiquetas para tu despensa en español e inglés",
                                    ["Perfectas para familias bilingües",
                                     "Cada etiqueta con los dos idiomas",
                                     "Descarga al instante e imprime en casa"]),
        "bilingual-spice-labels": ("Tus especias en español e inglés",
                                   ["Etiquetas que combinan en todos tus frascos",
                                    "Fáciles de leer de un vistazo",
                                    "Descarga al instante e imprime en casa"]),
    },
}
CIERRE = {"en": "Link in my bio, instant download on Etsy",
          "es": "Link en mi perfil, descarga al instante en Etsy"}
HASHTAGS = {"en": "#etsy #printables #kitchenorganization #pantryorganization #organizedhome #etsyfinds",
            "es": "#etsy #imprimibles #organizacion #cocinaorganizada #despensa #hogarorganizado"}


def tipo_de(slug):
    return slug.rsplit("-", 1)[0]


def siguiente():
    lista = json.loads(LISTA.read_text(encoding="utf-8"))
    est = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {"indice": 0}
    return lista[est["indice"] % len(lista)], est, len(lista)


def guion(item):
    tipo = tipo_de(item["slug"])
    idioma = "es" if tipo in GUIONES["es"] else "en"
    gancho, puntos = GUIONES[idioma][tipo]
    segmentos = [gancho, *puntos, CIERRE[idioma]]
    precio = f" · ${item['precio']}" if item.get("precio") else ""
    if idioma == "es":
        caption = (f"{item['titulo']} 🖨️{precio}\n" + "\n".join(f"✅ {p}" for p in puntos) +
                   f"\n\n🛒 Consíguelo en Etsy: {item['url']}\n👉 Link también en mi perfil\n\n{HASHTAGS['es']}")
    else:
        caption = (f"{item['titulo']} 🖨️{precio}\n" + "\n".join(f"✅ {p}" for p in puntos) +
                   f"\n\n🛒 Get it on Etsy: {item['url']}\n👉 Link also in my bio\n\n{HASHTAGS['en']}")
    return idioma, segmentos, caption


def crear(item):
    import video2
    idioma, segmentos, caption = guion(item)
    voz = os.getenv("VOZ_ES", "es-US-PalomaNeural") if idioma == "es" else os.getenv("VOZ_EN", "en-US-AriaNeural")
    (AQUI / "salida").mkdir(exist_ok=True)
    ruta = AQUI / "salida" / f"etsy-{item['slug']}.mp4"
    fotos = [str(AQUI / f) for f in item["fotos"]]
    aviso = "Mi tienda en Etsy" if idioma == "es" else "My Etsy shop"
    video2.crear_reel_pro(segmentos, fotos, ruta, voz, aviso, item["titulo"], os.getenv("MUSICA") or None)
    hist = video2.crear_historia_pro(ruta, ruta.with_name(ruta.stem + "_historia.mp4"),
                                     "LINK EN MI PERFIL ↑" if idioma == "es" else "LINK IN BIO ↑")
    return ruta, hist, idioma, caption


def main():
    item, est, total = siguiente()
    print(f"▶ Etsy semanal {est['indice'] % total + 1}/{total}: {item['titulo']}", flush=True)
    ruta, hist, idioma, caption = crear(item)
    if len(sys.argv) > 1 and sys.argv[1] == "muestra":
        d = AQUI / "docs" / "muestra"
        d.mkdir(parents=True, exist_ok=True)
        ruta.replace(d / "etsy-reel.mp4")
        hist.replace(d / "etsy-historia.mp4")
        print("✓ muestra lista: docs/muestra/etsy-reel.mp4")
        return
    import zernio
    tz = ZoneInfo(os.getenv("ZONA_HORARIA", "America/New_York"))
    h, m = map(int, os.getenv("HORA_ETSY", "11:45").split(":"))
    cuando = datetime.now(tz).replace(hour=h, minute=m, second=0, microsecond=0)
    if cuando < datetime.now(tz) + timedelta(minutes=20):
        cuando += timedelta(days=1)
    tags = [t.lstrip("#") for t in HASHTAGS[idioma].split()]
    res = zernio.publicar(zernio.subir_video(ruta), caption, caption, item["titulo"], cuando.isoformat(), tags)
    print(f"  ✓ reel programado {cuando.isoformat()} ({(res.get('post') or res).get('_id', '')})")
    if os.getenv("ZERNIO_INSTAGRAM_ID"):
        try:
            zernio.publicar_historia(zernio.subir_video(hist), (cuando + timedelta(minutes=5)).isoformat())
            print("  ✓ historia programada")
        except Exception as e:  # noqa: BLE001
            print(f"  ! historia falló: {e}")
    est["indice"] += 1
    est["ultimo"] = {"fecha": datetime.now(tz).isoformat(timespec="seconds"), "slug": item["slug"]}
    ESTADO.write_text(json.dumps(est, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
