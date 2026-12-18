"""Busca solo los productos en tendencia de Amazon USA y los agrega a productos.csv.

Fuentes (FUENTE en .env):
  rainforest -> Movers & Shakers / Best Sellers reales de Amazon (Rainforest API, de pago, 100 llamadas gratis)
  creators   -> Amazon Creators API (gratis, pero Amazon exige 10 ventas en los últimos 30 días)
  brightdata -> Bright Data (5,000 registros gratis cada mes)
  auto       -> creators si tienes credenciales; si no, brightdata; si no, rainforest
  csv        -> no busca nada, tú llenas productos.csv
"""
import csv
import os
import time
from pathlib import Path

import requests

AQUI = Path(__file__).parent
IMGS = AQUI / "assets" / "productos"
CSV = AQUI / "productos.csv"
CAMPOS = ["asin", "nombre", "beneficios", "imagenes", "hashtags", "imagen_url"]

PAGINAS_DEF = ",".join(f"https://www.amazon.com/gp/movers-and-shakers/{c}" for c in [
    "kitchen",               # Cocina (4.5% de comisión) -> prioridad, 2 de cada 3
    "home-garden/3610841"])  # Home Storage & Organization (3%)
PALABRAS_DEF = ("kitchen organizer,pantry organization,spice rack,kitchen drawer organizer,kitchen gadgets,"
                "fridge organizer,under sink organizer,kitchen storage containers,drawer organizer,closet organization")
HASHTAGS_BASE = "#kitchenorganization #kitchengadgets #amazonkitchen #amazonfinds"


NICHO_DEF = ("organiz,organis,storage,drawer,closet,cabinet,shelf,shelv,rack,bin,basket,divider,hanger,"
             "holder,caddy,container,pantry,stackable,under sink,lazy susan,hook,label,tray,turntable,"
             "spice,utensil,chopper,slicer,peeler,opener,measuring,dispenser,kitchen gadget,cutting board,"
             "colander,strainer,grater,lid,canister,jar")


def _es_del_nicho(titulo):
    import re
    t = titulo.lower()
    return any(p.strip() and re.search(r"\b" + re.escape(p.strip()), t)
               for p in os.getenv("PALABRAS_NICHO", NICHO_DEF).split(","))


def _g(d, *ruta, defecto=None):
    """Lee claves anidadas sin romperse (acepta camelCase o PascalCase)."""
    for k in ruta:
        if isinstance(d, list):
            d = d[k] if len(d) > k else None
        elif isinstance(d, dict):
            d = d.get(k, d.get(k[:1].upper() + k[1:]) if isinstance(k, str) else None)
        if d is None:
            return defecto
    return d


def _bajar(url, destino):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    destino.write_bytes(r.content)
    return destino


def _corto(texto, palabras=12):
    t = texto.split(":")[-1] if len(texto.split(":")[0]) < 40 else texto  # quita "TÍTULO EN MAYÚSCULAS:"
    w = t.replace("|", " ").split()
    return " ".join(w[:palabras]).rstrip(",.;") if w else ""


def _nombre(titulo):
    """'Brand Mini Projector 4K, WiFi Bluetooth, 300 ANSI...' -> 'Brand Mini Projector 4K'"""
    import re
    t = re.split(r"\s[-|–(]\s?|,|\(", titulo)[0]
    w = t.split()[:7]
    while w and w[-1].lower() in {"for", "with", "and", "to", "of", "the", "a", "in", "&"}:
        w.pop()
    return " ".join(w)


# ---------------- Rainforest ----------------
COLA = AQUI / "salida" / "cola_tendencias.json"
CREDITOS = {"quedan": None}
RESERVA = int(os.getenv("RAINFOREST_RESERVA", "10"))


def _rf(params):
    p = {"api_key": os.environ["RAINFOREST_API_KEY"], **params}
    if "url" not in p:  # Rainforest: se usa url O amazon_domain, nunca los dos
        p["amazon_domain"] = "amazon.com"
    r = requests.get("https://api.rainforestapi.com/request", params=p, timeout=90)
    if r.status_code >= 400:
        raise RuntimeError(f"Rainforest {r.status_code}: {r.text[:200]}")
    d = r.json()
    q = _g(d, "request_info", "credits_remaining")
    if q is not None:
        CREDITOS["quedan"] = q
        print(f"  · Rainforest: quedan {q} créditos", flush=True)
    return d


def _listas_guardadas(paginas):
    """Las listas de tendencia se guardan y se reusan 7 días: así se gasta 1 crédito por lista a la semana."""
    import json
    from datetime import date
    cola = {}
    if COLA.exists():
        try:
            cola = json.loads(COLA.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cola = {}
    dias = int(os.getenv("DIAS_LISTA", "7"))
    out = []
    for url in paginas:
        g = cola.get(url)
        vieja = not g or (date.today() - date.fromisoformat(g["fecha"])).days >= dias
        if vieja and (CREDITOS["quedan"] is None or CREDITOS["quedan"] > 0):
            try:
                lista = _lista_tendencia(url)
                if lista:
                    g = {"fecha": date.today().isoformat(), "lista": lista}
                    cola[url] = g
            except Exception as e:  # noqa: BLE001
                print(f"  ! {url}: {e} (uso la lista guardada)")
        out.append(list((g or {}).get("lista", [])))
    COLA.parent.mkdir(parents=True, exist_ok=True)
    COLA.write_text(json.dumps(cola, ensure_ascii=False), encoding="utf-8")
    return out


def _lista_tendencia(url):
    """Movers & Shakers por url; si falla, Best Sellers de la misma categoría."""
    try:
        lista = _rf({"type": "bestsellers", "url": url}).get("bestsellers", [])
        if lista:
            return lista
    except Exception as e:  # noqa: BLE001
        print(f"  ! {url}: {e}")
    partes = url.split("/movers-and-shakers/")[-1].strip("/").split("/")
    cat = partes[0]
    print(f"  ↪ plan B: Best Sellers de {cat}")
    return _rf({"type": "bestsellers", "category_id": f"bestsellers_{cat}"}).get("bestsellers", [])


def _rainforest(n, excluir):
    paginas = [u.strip() for u in os.getenv("PAGINAS_TENDENCIA", PAGINAS_DEF).split(",") if u.strip()]
    candidatos = []
    min_est, min_res = float(os.getenv("MIN_ESTRELLAS", "4.2")), int(os.getenv("MIN_RESENAS", "200"))
    for lista in _listas_guardadas(paginas):
        # filtra con los datos de la lista (gratis) antes de pedir la ficha (cuesta 1 crédito)
        lista = [x for x in lista if (x.get("rating") or 5) >= min_est and (x.get("ratings_total") or min_res) >= min_res]
        validos = [x for x in lista if x.get("asin") and x["asin"] not in excluir]
        # primero los que son de organización (por el título), luego el resto
        validos.sort(key=lambda x: not _es_del_nicho(x.get("title", "")))
        if os.getenv("SOLO_NICHO", "1") == "1":
            validos = [x for x in validos if _es_del_nicho(x.get("title", ""))]
        candidatos.append(validos)
    # alterna categorías para que no salgan 3 productos de cocina seguidos
    # prioridad a la primera categoría (cocina): 2 de cada 3 candidatos salen de ahí
    orden, i, resto = [], 0, candidatos[1:] or [[]]
    while any(candidatos) and len(orden) < n * 8:
        c = candidatos[0] if (i % 3 != 2 and candidatos and candidatos[0]) else resto[(i // 3) % len(resto)]
        if not c:
            c = next((x for x in candidatos if x), [])
        if c:
            orden.append(c.pop(0))
        i += 1

    out = []
    for item in orden:
        if len(out) >= n:
            break
        prod = {}
        if CREDITOS["quedan"] is None or CREDITOS["quedan"] > RESERVA:
            try:
                prod = _rf({"type": "product", "asin": item["asin"]}).get("product", {})
            except Exception as e:  # noqa: BLE001
                print(f"  ! {item['asin']}: {e} (uso los datos de la lista)")
        if not prod:  # sin créditos: título y foto de la lista, sin gastar nada
            prod = {"title": item.get("title"), "rating": item.get("rating") or 5,
                    "ratings_total": item.get("ratings_total") or 10**6, "images": [{"link": item.get("image")}]}
        if (prod.get("rating") or 0) < float(os.getenv("MIN_ESTRELLAS", "4.2")) or \
           (prod.get("ratings_total") or 0) < int(os.getenv("MIN_RESENAS", "200")):
            continue  # evita productos malos: más devoluciones = menos comisión
        urls = [x.get("link") for x in prod.get("images", []) if x.get("link")] or \
               [_g(prod, "main_image", "link") or item.get("image")]
        out.append({"asin": item["asin"], "titulo": prod.get("title") or item.get("title", ""),
                    "puntos": prod.get("feature_bullets") or [], "imagenes": [u for u in urls if u][:4]})
    return out


# ---------------- Bright Data (5,000 registros gratis al mes) ----------------
BD_COLA = AQUI / "salida" / "cola_brightdata.json"
BD_PAGINAS_DEF = ",".join([  # solo categorías de cocina y organización: todo lo que sale es del nicho
    "https://www.amazon.com/Best-Sellers-Kitchen-Dining/zgbs/kitchen",
    "https://www.amazon.com/Best-Sellers-Kitchen-Dining-Kitchen-Utensils-Gadgets/zgbs/kitchen/289754",
    "https://www.amazon.com/Best-Sellers-Home-Kitchen-Kitchen-Storage-Organization/zgbs/home-garden/510136",
    "https://www.amazon.com/Best-Sellers-Home-Kitchen-Home-Storage-Organization/zgbs/home-garden/3610841",
])


def _bd_descubrir(url, limite):
    """Productos completos (título, fotos, puntos, estrellas) de una página de tendencia. 1 crédito por producto.
    Si la url no es una página de Best Sellers, se toma como palabra clave."""
    import time as _t
    h = {"Authorization": f"Bearer {os.environ['BRIGHTDATA_API_KEY'].strip()}"}
    if url.startswith("http"):
        modo, entrada = "best_sellers_url", {"category_url": url}
    else:
        modo, entrada = "keyword", {"keyword": url}
    r = requests.post("https://api.brightdata.com/datasets/v3/scrape", headers=h, timeout=120,
                      params={"dataset_id": "gd_l7q7dkf244hwjntr0", "type": "discover_new",
                              "discover_by": modo, "include_errors": "true", "format": "json"},
                      json={"input": [entrada], "limit_per_input": limite})
    if r.status_code == 400:
        print(f"  ! Bright Data 400 ({modo}): {r.text[:600]}")
    if r.status_code == 202:  # tarda más de 1 minuto: se espera el resultado
        sid = r.json()["snapshot_id"]
        for _ in range(60):
            _t.sleep(10)
            est = requests.get(f"https://api.brightdata.com/datasets/v3/progress/{sid}", headers=h, timeout=30).json()
            if est.get("status") == "ready":
                break
            if est.get("status") == "failed":
                raise RuntimeError(f"Bright Data falló: {est}")
        r = requests.get(f"https://api.brightdata.com/datasets/v3/snapshot/{sid}", headers=h, timeout=120,
                         params={"format": "json"})
    if r.status_code >= 400:
        raise RuntimeError(f"Bright Data {r.status_code}: {r.text[:200]}")
    d = r.json()
    filas = d if isinstance(d, list) else d.get("data", [])
    return [x for x in filas if isinstance(x, dict) and x.get("asin") and not x.get("error")]


def _brightdata(n, excluir):
    import json
    from datetime import date
    cola = {}
    if BD_COLA.exists():
        try:
            cola = json.loads(BD_COLA.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cola = {}
    dias, limite = int(os.getenv("BD_DIAS_LISTA", "4")), int(os.getenv("BD_LIMITE", "60"))
    listas = []
    for url in [u.strip() for u in os.getenv("BD_PAGINAS", BD_PAGINAS_DEF).split(",") if u.strip()]:
        g = cola.get(url)
        if not g or (date.today() - date.fromisoformat(g["fecha"])).days >= dias:
            try:
                filas = _bd_descubrir(url, limite)
                print(f"  · Bright Data: {len(filas)} productos de {url}")
                if filas:
                    g = {"fecha": date.today().isoformat(), "lista": filas}
                    cola[url] = g
            except Exception as e:  # noqa: BLE001
                print(f"  ! {url}: {e} (uso la lista guardada)")
        listas.append(list((g or {}).get("lista", [])))
    BD_COLA.parent.mkdir(parents=True, exist_ok=True)
    BD_COLA.write_text(json.dumps(cola, ensure_ascii=False), encoding="utf-8")

    min_est, min_res = float(os.getenv("MIN_ESTRELLAS", "4.2")), int(os.getenv("MIN_RESENAS", "200"))
    candidatos = []
    for lista in listas:
        v = [x for x in lista if x["asin"] not in excluir and (x.get("rating") or 0) >= min_est
             and (x.get("reviews_count") or 0) >= min_res]
        if os.getenv("BD_SOLO_NICHO", "0") == "1":
            v = [x for x in v if _es_del_nicho(x.get("title", ""))]
        candidatos.append(v)
    out, i = [], 0
    while len(out) < n and any(candidatos):  # turnándose entre las categorías
        c = candidatos[i % len(candidatos)]
        i += 1
        if not c:
            continue
        it = c.pop(0)
        if any(o["asin"] == it["asin"] for o in out):
            continue
        fotos = [u for u in (it.get("images") or []) if isinstance(u, str)] or [it.get("image_url") or it.get("image")]
        out.append({"asin": it["asin"], "titulo": it.get("title", ""),
                    "puntos": it.get("features") or [], "imagenes": [u for u in fotos if u][:4]})
    return out


# ---------------- Amazon Creators API ----------------
def _token():
    r = requests.post("https://api.amazon.com/auth/o2/token", timeout=30, json={
        "grant_type": "client_credentials", "client_id": os.environ["AMAZON_CREDENTIAL_ID"],
        "client_secret": os.environ["AMAZON_CREDENTIAL_SECRET"], "scope": "creatorsapi::default"})
    r.raise_for_status()
    return r.json()["access_token"]


def _creators(n, excluir):
    tok = _token()
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "x-marketplace": "www.amazon.com"}
    todos = {}
    for kw in [k.strip() for k in os.getenv("PALABRAS_TENDENCIA", PALABRAS_DEF).split(",") if k.strip()]:
        body = {"partnerTag": os.environ["AMAZON_TAG"], "marketplace": "www.amazon.com", "keywords": kw,
                "itemCount": 10, "minReviewsRating": 4, "deliveryFlags": ["Prime"],
                "resources": ["itemInfo.title", "itemInfo.features", "images.primary.large",
                              "images.variants.large", "browseNodeInfo.websiteSalesRank"]}
        try:
            r = requests.post("https://creatorsapi.amazon/catalog/v1/searchItems", headers=h, json=body, timeout=60)
            r.raise_for_status()
        except Exception as e:  # noqa: BLE001
            print(f"  ! '{kw}': {e}")
            continue
        for it in _g(r.json(), "searchResult", "items", defecto=[]):
            asin = it.get("asin") or it.get("ASIN")
            if not asin or asin in excluir:
                continue
            rango = _g(it, "browseNodeInfo", "websiteSalesRank", "salesRank", defecto=10**9)
            imgs = [_g(it, "images", "primary", "large", "url")] + \
                   [_g(v, "large", "url") for v in _g(it, "images", "variants", defecto=[])]
            todos[asin] = {"asin": asin, "rango": rango,
                           "titulo": _g(it, "itemInfo", "title", "displayValue", defecto=""),
                           "puntos": _g(it, "itemInfo", "features", "displayValues", defecto=[]),
                           "imagenes": [u for u in imgs if u][:4]}
        time.sleep(1.1)  # respeta el límite de 1 llamada/seg
    # el que más vende (rango más bajo) primero
    return sorted(todos.values(), key=lambda x: x["rango"])[:n]


# ---------------- agregar al CSV ----------------
def buscar(n, excluir):
    fuente = os.getenv("FUENTE", "auto")
    if fuente == "csv":
        return 0
    if fuente == "auto":
        fuente = ("creators" if os.getenv("AMAZON_CREDENTIAL_ID") else
                  "brightdata" if os.getenv("BRIGHTDATA_API_KEY") else "rainforest")
    if fuente == "rainforest" and not os.getenv("RAINFOREST_API_KEY"):
        raise SystemExit("Falta RAINFOREST_API_KEY (o AMAZON_CREDENTIAL_ID) en .env")
    print(f"🔎 Buscando {n} productos en tendencia ({fuente})...")
    if fuente == "creators":
        items = _creators(n, excluir)
    elif fuente == "brightdata":
        try:
            items = _brightdata(n, excluir)
        except Exception as e:  # noqa: BLE001
            print(f"  ! Bright Data: {e}")
            items = []
        if len(items) < n and os.getenv("RAINFOREST_API_KEY"):  # respaldo con lo que quede de Rainforest
            items += _rainforest(n - len(items), set(excluir) | {x["asin"] for x in items})
    else:
        items = _rainforest(n, excluir)

    IMGS.mkdir(parents=True, exist_ok=True)
    nuevas = []
    for it in items:
        rutas = []
        for i, u in enumerate(it["imagenes"]):
            try:
                rutas.append(_bajar(u, IMGS / f"{it['asin']}_{i}.jpg").relative_to(AQUI).as_posix())
            except Exception:  # noqa: BLE001
                pass
        if not rutas:
            continue
        puntos = [_corto(p) for p in it["puntos"] if _corto(p)][:3] or [_corto(it["titulo"])]
        nombre = _nombre(it["titulo"])
        nuevas.append({"asin": it["asin"], "nombre": nombre, "beneficios": "|".join(puntos),
                       "imagenes": ";".join(rutas), "hashtags": HASHTAGS_BASE,
                       "imagen_url": it["imagenes"][0] if it["imagenes"] else ""})
        print(f"  + {it['asin']} · {nombre}")

    if CSV.exists() and CSV.stat().st_size > 0:
        with open(CSV, encoding="utf-8-sig") as f:
            viejas = list(csv.DictReader(f))
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore")
            w.writeheader()
            w.writerows(viejas)
    existe = CSV.exists() and CSV.stat().st_size > 0
    with open(CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if not existe:
            w.writeheader()
        w.writerows(nuevas)
    return len(nuevas)
