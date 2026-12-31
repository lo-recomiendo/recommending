"""Reels "pro" gratis: video real de Pexels + producto recortado y animado + subtítulos palabra por palabra
+ efectos de sonido. Si no hay clave de Pexels o algo falla, usa un fondo animado hecho con la propia foto.

    crear_reel_pro(segmentos, imagenes, salida, voz_id, aviso, nombre_producto)
"""
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from video import W, H, FPS, _duracion, _ff, _fuente

AQUI = Path(__file__).parent
CACHE = AQUI / "salida" / "broll"
AMARILLO = (255, 225, 77)

# Qué buscar en Pexels según el producto: (escena del problema, escena del resultado)
ESCENAS = [  # (patrón, (consulta problema, consulta resultado), categoría Pixabay) — el primero que coincide gana
    (r"opener|jar ", ("opening jar kitchen", "cooking kitchen"), "food"),
    (r"chopper|slicer|dicer|spiral|knife|cutting board|peeler|grater", ("chopping vegetables kitchen", "fresh salad bowl"), "food"),
    (r"tumbler|bottle|cup|mug|jug|rambler|owala|stanley|yeti|hydro|flask", ("woman drinking water bottle", "woman gym water bottle"), "people"),
    (r"lunch|meal prep|bento", ("meal prep kitchen", "lunch office"), "food"),
    (r"pantry|organi[sz]|storage|container|bin|rack|shelf|drawer|caddy|basket", ("messy kitchen", "kitchen pantry"), "people"),
    (r"filter|purif", ("tap water glass", "glass of water"), "people"),
    (r"pan|pot|skillet|cook|air fryer|instant", ("cooking dinner kitchen", "family dinner table"), "food"),
    (r"lotion|cream|serum|skin|body", ("woman skincare", "woman applying cream"), "beauty"),
]
GENERAL = (("cooking kitchen", "kitchen family"), "food")


# ---------- Pexels ----------
def consultas(nombre):
    n = nombre.lower()
    for patron, q, cat in ESCENAS:
        if re.search(patron, n):
            return q, cat
    return GENERAL


def broll(consulta, semilla, minimo=4.0, categoria=""):
    """Video de stock para la consulta: prueba Pexels y luego Pixabay. None si no hay clave o falla."""
    return _pexels(consulta, semilla, minimo) or _pixabay(consulta, semilla, minimo, categoria)


def _pixabay(consulta, semilla, minimo, categoria=""):
    clave = os.getenv("PIXABAY_API_KEY", "").strip()
    if not clave:
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        r = requests.get("https://pixabay.com/api/videos/", timeout=30,
                         params={"key": clave, "q": consulta, "per_page": 20, "safesearch": "true",
                                 "order": "popular", **({"category": categoria} if categoria else {})})
        r.raise_for_status()
        hits = [h for h in r.json().get("hits", []) if h.get("duration", 0) >= minimo]
        if not hits:
            return None
        # prefiere los verticales; si no hay, uno horizontal se recorta al centro
        vert = [h for h in hits if (h["videos"].get("medium") or {}).get("height", 0) > (h["videos"].get("medium") or {}).get("width", 1)]
        lista = (vert or hits)[:5]  # solo los más relevantes
        h = lista[int(hashlib.md5(semilla.encode()).hexdigest(), 16) % len(lista)]
        v = next((h["videos"][k] for k in ("large", "medium", "small") if h["videos"].get(k, {}).get("url")), None)
        if not v:
            return None
        ruta = CACHE / f"pb{h['id']}_{v.get('height', 0)}.mp4"
        if not ruta.exists():
            ruta.write_bytes(requests.get(v["url"], timeout=120).content)
        print(f"  · B-roll Pixabay: '{consulta}' → video {h['id']}")
        return ruta
    except Exception as e:  # noqa: BLE001
        print(f"  ! Pixabay falló ({e})")
        return None


def _pexels(consulta, semilla, minimo):
    clave = os.getenv("PEXELS_API_KEY", "").strip()
    if not clave:
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": clave}, timeout=30,
                         params={"query": consulta, "orientation": "portrait", "size": "medium", "per_page": 15})
        r.raise_for_status()
        videos = [v for v in r.json().get("videos", []) if v.get("duration", 0) >= minimo]
        if not videos:
            return None
        v = videos[int(hashlib.md5(semilla.encode()).hexdigest(), 16) % len(videos)]
        archivos = [f for f in v.get("video_files", []) if f.get("height") and f.get("width")
                    and f["height"] > f["width"] and f.get("file_type") == "video/mp4"]
        if not archivos:
            return None
        f = min(archivos, key=lambda f: abs(f["height"] - 1920))
        ruta = CACHE / f"{v['id']}_{f['height']}.mp4"
        if not ruta.exists():
            ruta.write_bytes(requests.get(f["link"], timeout=120).content)
        print(f"  · B-roll Pexels: '{consulta}' → video {v['id']} ({v.get('user', {}).get('name', '')})")
        return ruta
    except Exception as e:  # noqa: BLE001
        print(f"  ! Pexels falló ({e})")
        return None


def cuadros_video(ruta, segundos):
    """Generador de cuadros RGB 1080x1920 de un video (se repite si es corto)."""
    n = int(round(segundos * FPS))
    p = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", str(ruta), "-t", f"{segundos:.3f}",
         "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    tam = W * H * 3
    ultimo = None
    for _ in range(n):
        b = p.stdout.read(tam)
        if len(b) < tam:
            break
        ultimo = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        yield ultimo
    p.stdout.close()
    p.wait()


def fondo_foto(img_path, segundos):
    """Fondo animado hecho con la foto del producto (desenfocada y oscura, con zoom lento)."""
    im = ImageOps.fit(Image.open(img_path).convert("RGB"), (W, H))
    small = im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(10)).resize((W, H))
    base = (np.asarray(small).astype(np.float32) * 0.45).astype(np.uint8)
    n = int(round(segundos * FPS))
    for i in range(n):
        z = 1.0 + 0.08 * i / max(1, n)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        yield cv2.warpAffine(base, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def fondo_kb(img_path, segundos, acercar=True):
    """Foto del producto en uso a pantalla completa, con zoom lento (efecto Ken Burns)."""
    im = Image.open(img_path).convert("RGB")
    # la foto entera (sin cortar los lados) sobre una copia desenfocada de ella misma
    fondo = ImageOps.fit(im, (W // 4, H // 4)).filter(ImageFilter.GaussianBlur(8)).resize((W, H))
    fondo = Image.fromarray(cv2.convertScaleAbs(np.asarray(fondo), alpha=0.6))
    foto = ImageOps.contain(im, (W - 40, int(H * 0.52)))
    fondo.paste(foto, ((W - foto.width) // 2, int(H * 0.46) - foto.height // 2))
    base = np.ascontiguousarray(np.asarray(fondo))
    n = int(round(segundos * FPS))
    for i in range(n):
        z = 1.0 + 0.06 * (i / max(1, n) if acercar else 1 - i / max(1, n))
        M = cv2.getRotationMatrix2D((W / 2, H * 0.45), 0, z)
        yield cv2.warpAffine(base, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def fondo_estudio(prep, segundos):
    """Fondo de estudio liso con el color del producto y una luz suave que se mueve."""
    rgba = prep[0]
    m = rgba[:, :, 3] > 128
    col = rgba[:, :, :3][m].mean(axis=0) if m.any() else np.array([60, 90, 110])
    col = np.clip(col * 0.55 + np.array([40, 40, 45]), 25, 170)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    grad = (col[None, None, :] * (1.15 - 0.75 * yy)).astype(np.float32)
    base = np.broadcast_to(grad, (H, W, 3)).astype(np.uint8)
    luz = np.zeros((H // 4, W // 4), np.uint8)
    cv2.circle(luz, (W // 8, H // 8), W // 5, 70, -1)
    luz = cv2.GaussianBlur(luz, (0, 0), 25)
    n = int(round(segundos * FPS))
    for i in range(n):
        dx = int(60 * np.sin(i / FPS * 0.8))
        M = np.float32([[4, 0, dx], [0, 4, -H * 0.12]])
        l = cv2.warpAffine(luz, M, (W, H))
        yield cv2.add(base, cv2.merge([l, l, l]))


# ---------- producto recortado ----------
def completo(img_path):
    """True si el producto no toca los bordes (todo el borde de la foto es blanco = se ve entero)."""
    a = np.asarray(Image.open(img_path).convert("L"))
    borde = np.concatenate([a[:4].ravel(), a[-4:].ravel(), a[:, :4].ravel(), a[:, -4:].ravel()])
    return (borde > 232).mean() > 0.97


def recorte(img_path, ancho=880):
    """Quita el fondo blanco típico de Amazon. Si la foto no tiene fondo blanco, la hace tarjeta con bordes redondos."""
    im = Image.open(img_path).convert("RGB")
    im.thumbnail((ancho, int(H * 0.5)))
    a = np.asarray(im)
    blanco = (a.min(axis=2) > 232).astype(np.uint8)
    h, w = blanco.shape
    mascara = np.zeros((h + 2, w + 2), np.uint8)
    relleno = blanco.copy()
    for (x, y) in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if relleno[y, x] == 1:
            cv2.floodFill(relleno, mascara, (x, y), 2)
    fondo = relleno == 2
    if fondo.mean() > 0.15 and completo(img_path):
        alfa = np.where(fondo, 0, 255).astype(np.uint8)
        alfa = cv2.GaussianBlur(alfa, (5, 5), 0)
        rgba = np.dstack([a, alfa])
        sombra = True
    else:  # tarjeta
        alfa = np.zeros((h, w), np.uint8)
        cv2.rectangle(alfa, (0, 0), (w - 1, h - 1), 255, -1)
        r = 36
        for cx, cy in [(r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)]:
            alfa[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1] = 0
            cv2.circle(alfa, (cx, cy), r, 255, -1)
        alfa[r:h - r, :] = 255
        alfa[:, r:w - r] = 255
        rgba = np.dstack([a, alfa])
        sombra = True
    return rgba, sombra


def preparar(rgba, sombra=True):
    """Prepara el producto una sola vez: capa RGBA con margen y su sombra difuminada."""
    pad = 60
    r = cv2.copyMakeBorder(rgba, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    sh = None
    if sombra:
        a = r[:, :, 3]
        small = cv2.resize(a, (a.shape[1] // 4, a.shape[0] // 4))
        small = cv2.GaussianBlur(small, (0, 0), 5)
        sh = cv2.resize(small, (a.shape[1], a.shape[0]))
        sh = np.roll(sh, (22, 10), axis=(0, 1))
        sh = (sh.astype(np.float32) * 0.55).astype(np.uint8)
    return r, sh


def _mezclar(roi, rgb, alfa8):
    a = cv2.merge([alfa8, alfa8, alfa8])
    inv = cv2.bitwise_not(a)
    roi[:] = cv2.add(cv2.multiply(roi, inv, scale=1 / 255), cv2.multiply(rgb, a, scale=1 / 255))


def pegar(fondo, prep, cx, cy, escala, angulo, opacidad=1.0):
    """Pega el producto transformado sobre el cuadro (in place), trabajando solo en su recuadro."""
    rgba, sh = prep
    h, w = rgba.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angulo, escala)
    esq = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0 = int(max(0, np.floor(esq[:, 0].min() + cx - w / 2)))
    y0 = int(max(0, np.floor(esq[:, 1].min() + cy - h / 2)))
    x1 = int(min(W, np.ceil(esq[:, 0].max() + cx - w / 2)))
    y1 = int(min(H, np.ceil(esq[:, 1].max() + cy - h / 2)))
    if x1 <= x0 or y1 <= y0:
        return
    M[0, 2] += cx - w / 2 - x0
    M[1, 2] += cy - h / 2 - y0
    tam = (x1 - x0, y1 - y0)
    capa = cv2.warpAffine(rgba, M, tam, flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    roi = fondo[y0:y1, x0:x1]
    if sh is not None:
        s = cv2.warpAffine(sh, M, tam, borderValue=0)
        if opacidad < 1:
            s = cv2.convertScaleAbs(s, alpha=opacidad)
        _mezclar(roi, np.zeros_like(roi), s)
    alfa = capa[:, :, 3]
    if opacidad < 1:
        alfa = cv2.convertScaleAbs(alfa, alpha=opacidad)
    _mezclar(roi, np.ascontiguousarray(capa[:, :, :3]), alfa)


# ---------- voz con tiempos por palabra ----------
async def _voz_palabras(texto, voz_id, ruta):
    import edge_tts
    try:
        com = edge_tts.Communicate(texto, voz_id, rate="+8%", boundary="WordBoundary")
    except TypeError:
        com = edge_tts.Communicate(texto, voz_id, rate="+8%")
    palabras = []
    with open(ruta, "wb") as f:
        async for c in com.stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                palabras.append((c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7, c["text"]))
    return palabras


def voz_palabras(texto, voz_id, ruta):
    """Devuelve [(inicio, fin, palabra)]. Si la voz falla, silencio con tiempos estimados."""
    pal = []
    try:
        pal = asyncio.run(_voz_palabras(texto, voz_id, ruta))
        if not (ruta.exists() and ruta.stat().st_size > 1000):
            raise RuntimeError("audio vacío")
    except Exception as e:  # noqa: BLE001
        print(f"  ! voz falló ({e}); uso silencio")
        seg = max(1.8, len(texto.split()) * 0.38)
        _ff("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{seg:.2f}", "-q:a", "4", str(ruta))
        pal = []
    if not pal:  # reparte el tiempo según el largo de cada palabra
        total = _duracion(ruta)
        ws = texto.split()
        largos = [len(x) + 2 for x in ws]
        t, pal = 0.0, []
        for wd, l in zip(ws, largos):
            d = total * l / sum(largos)
            pal.append((t, t + d, wd))
            t += d
    return pal


# ---------- subtítulos estilo karaoke ----------
def capa_subtitulo(palabras_txt, activa, grande=False):
    """PNG RGBA con el texto; la palabra 'activa' en amarillo."""
    f = _fuente(84 if grande else 70)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    # arma líneas de máximo ~20 caracteres conservando el índice de cada palabra
    lineas, actual = [], []
    for i, wd in enumerate(palabras_txt):
        prueba = " ".join(palabras_txt[j] for j in actual + [i])
        if actual and len(prueba) > (17 if grande else 21):
            lineas.append(actual)
            actual = []
        actual.append(i)
    if actual:
        lineas.append(actual)
    alto = int(f.size * 1.22)
    y = int(H * (0.125 if grande else 0.78)) - len(lineas) * alto // 2
    esp = d.textlength(" ", font=f)
    for ln in lineas:
        ancho = sum(d.textlength(palabras_txt[i], font=f) for i in ln) + esp * (len(ln) - 1)
        x = (W - ancho) / 2
        for i in ln:
            col = AMARILLO if i == activa else (255, 255, 255)
            d.text((x, y), palabras_txt[i], font=f, fill=col, stroke_width=8, stroke_fill=(0, 0, 0))
            x += d.textlength(palabras_txt[i], font=f) + esp
        y += alto
    return np.asarray(capa)


def paginas_subtitulo(palabras_txt, grande=False, max_lineas=3):
    """Parte las palabras en páginas que caben en max_lineas líneas (como karaoke), para que un texto
    largo no se salga de la pantalla ni quede tapado. Devuelve listas de índices."""
    limite = 17 if grande else 21
    paginas, pag, lineas, linea = [], [], 0, ""
    for i, wd in enumerate(palabras_txt):
        prueba = (linea + " " + wd).strip()
        if linea and len(prueba) > limite:
            lineas += 1
            linea = wd
            if lineas >= max_lineas:
                paginas.append(pag)
                pag, lineas = [], 0
        else:
            linea = prueba
        pag.append(i)
    if pag:
        paginas.append(pag)
    return paginas


def recortar_capa(rgba):
    """Guarda solo el recuadro con contenido de una capa RGBA (para pegarla rápido en cada cuadro)."""
    m = rgba[:, :, 3] > 0
    if not m.any():
        return None
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    c = rgba[y0:y1, x0:x1]
    return y0, y1, x0, x1, np.ascontiguousarray(c[:, :, :3]), np.ascontiguousarray(c[:, :, 3])


def sobreponer(fondo, capa):
    if capa is None:
        return
    y0, y1, x0, x1, rgb, alfa = capa
    _mezclar(fondo[y0:y1, x0:x1], rgb, alfa)


def capa_aviso(aviso, etiqueta_ia=False):
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    fa = _fuente(34)
    ancho = d.textlength(aviso, font=fa) + 40
    x0, y0 = (W - ancho) / 2, H - 110
    d.rounded_rectangle((x0, y0, x0 + ancho, y0 + 60), 14, fill=(0, 0, 0, 150))
    d.text((W / 2, y0 + 30), aviso, font=fa, fill="#FFFFFF", anchor="mm")
    return np.asarray(capa)


# ---------- efectos de sonido ----------
def whoosh(ruta):
    _ff("-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:a=0.6:r=44100",
        "-af", "highpass=f=400,lowpass=f=4000,afade=t=in:d=0.18,afade=t=out:st=0.2:d=0.25,volume=0.5",
        "-ac", "2", str(ruta))


# ---------- reel ----------
def crear_reel_pro(segmentos, imagenes, salida, voz_id, aviso, nombre_producto, musica=None):
    salida = Path(salida)
    tmp = salida.with_suffix("")
    tmp.mkdir(parents=True, exist_ok=True)
    (q_problema, q_resultado), cat = consultas(nombre_producto)
    semilla = salida.stem

    # 1) voces con tiempos
    voces, pals, durs = [], [], []
    for i, texto in enumerate(segmentos):
        a = tmp / f"v{i}.mp3"
        pals.append(voz_palabras(texto, voz_id, a))
        voces.append(a)
        durs.append(_duracion(a) + (0.35 if i < len(segmentos) - 1 else 0.9))

    # 2) fondos: fotos del producto en uso (las que no tienen fondo blanco) y estudio liso.
    #    El video de stock solo se usa si BROLL=1, porque a veces no tiene que ver con el producto.
    enteras = [im for im in imagenes if completo(im)]
    en_uso = [im for im in imagenes if im not in enteras]
    cut = [preparar(*recorte(im)) for im in (enteras or imagenes)]
    aviso_rgba = recortar_capa(capa_aviso(aviso))
    usar_broll = os.getenv("BROLL", "0") == "1"
    v_problema = broll(q_problema, semilla, categoria=cat) if usar_broll else None
    v_resultado = broll(q_resultado, semilla + "r", categoria=cat) if usar_broll else None

    # 3) render
    video = tmp / "video.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    ultimo = len(segmentos) - 1
    tiempos = []
    t_acum = 0.0
    for k, (texto, dur, pal) in enumerate(zip(segmentos, durs, pals)):
        tiempos.append(t_acum)
        t_acum += dur
        n = int(round(dur * FPS))
        prep = cut[k % len(cut)]
        # modo "foto": foto en uso a pantalla completa; modo "producto": recorte sobre estudio/video
        if k == 0:
            modo = "foto" if (en_uso or v_problema) else "producto"
            fuente = (cuadros_video(v_problema, dur) if v_problema else
                      fondo_kb(en_uso[0], dur) if en_uso else fondo_estudio(prep, dur))
        elif k == ultimo:
            modo = "producto"
            fuente = cuadros_video(v_resultado, dur) if v_resultado else fondo_estudio(prep, dur)
        elif k % 2 == 0 and len(en_uso) > 1:
            modo = "foto"
            fuente = fondo_kb(en_uso[(k // 2) % len(en_uso)], dur, acercar=False)
        else:
            modo = "producto"
            base = v_problema or v_resultado
            fuente = cuadros_video(base, dur) if base else fondo_estudio(prep, dur)
        palabras_txt = [p[2] for p in pal] or texto.split()
        paginas = paginas_subtitulo(palabras_txt, grande=(k == 0), max_lineas=2 if k == 0 else 3)
        cache_sub = {}
        rgba = prep
        ult_fr = None
        for f in range(n):
            t = f / FPS
            try:
                fr = next(fuente).copy()
                ult_fr = fr
            except StopIteration:
                fr = (ult_fr if ult_fr is not None else np.zeros((H, W, 3), np.uint8)).copy()
            if modo == "foto":  # oscurece un poco para leer el texto
                fr = cv2.convertScaleAbs(fr, alpha=0.8)
            elif k == ultimo:
                if v_resultado:
                    fr = cv2.convertScaleAbs(fr, alpha=0.72)
                pegar(fr, rgba, W / 2, H * 0.44, 0.85 + 0.03 * np.sin(t * 2), 0)
            else:  # producto protagonista: entra con rebote, flota y gira suave
                if v_problema or v_resultado:
                    peq = cv2.GaussianBlur(cv2.resize(fr, (W // 4, H // 4)), (0, 0), 3)
                    fr = cv2.convertScaleAbs(cv2.resize(peq, (W, H)), alpha=0.55)
                pop = min(1.0, t / 0.35)
                esc = (0.6 + 0.4 * (1 - (1 - pop) ** 3)) * (1.0 + 0.04 * np.sin(t * 1.8))
                ang = 3.0 * np.sin(t * 1.3) * (1 if k % 2 else -1)
                pegar(fr, rgba, W / 2, H * 0.44 + 14 * np.sin(t * 2.2), esc, ang, opacidad=pop)
            activa = next((i for i, p in enumerate(pal) if p[0] <= t < p[1] + 0.05), -1) if pal else -1
            if activa < 0 and pal and t >= pal[-1][1]:
                activa = len(pal) - 1  # al final deja visible la última página
            pag = next((pg for pg in paginas if activa in pg), paginas[0] if paginas else [])
            clave = (pag[0] if pag else 0, activa)
            if clave not in cache_sub:
                local = [palabras_txt[i] for i in pag]
                cache_sub[clave] = recortar_capa(capa_subtitulo(local, activa - pag[0] if activa in pag else -1,
                                                                grande=(k == 0)))
            sobreponer(fr, cache_sub[clave])
            sobreponer(fr, aviso_rgba)
            proc.stdin.write(np.ascontiguousarray(fr).tobytes())
    proc.stdin.close()
    proc.wait()

    # 4) audio: voces + whoosh en cada cambio de escena (+ música opcional)
    partes = []
    for i, (a, dur) in enumerate(zip(voces, durs)):
        p = tmp / f"p{i}.wav"
        _ff("-i", str(a), "-af", "apad,aresample=44100", "-ac", "2", "-t", f"{dur:.3f}", str(p))
        partes.append(p)
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
    voz_total = tmp / "voz.wav"
    _ff("-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(voz_total))
    wh = tmp / "whoosh.wav"
    whoosh(wh)
    entradas = ["-i", str(voz_total)]
    filtros, etiquetas = [], ["[0]"]
    for j, t0 in enumerate(tiempos[1:], start=1):
        entradas += ["-i", str(wh)]
        ms = max(0, int((t0 - 0.15) * 1000))
        filtros.append(f"[{j}]adelay={ms}|{ms}[w{j}]")
        etiquetas.append(f"[w{j}]")
    if musica and Path(musica).exists():
        entradas += ["-stream_loop", "-1", "-i", str(musica)]
        m = len(etiquetas)
        filtros.append(f"[{m}]volume=0.10[mus]")
        etiquetas.append("[mus]")
    filtros.append("".join(etiquetas) + f"amix=inputs={len(etiquetas)}:duration=first:normalize=0[a]")
    audio = tmp / "audio.m4a"
    _ff(*entradas, "-filter_complex", ";".join(filtros), "-map", "[a]", "-c:a", "aac", "-b:a", "160k", str(audio))

    _ff("-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
        "-shortest", "-movflags", "+faststart", str(salida))
    # tiempos de cada escena (la historia usa la escena del producto)
    salida.with_suffix(".json").write_text(json.dumps({"escenas": tiempos, "duraciones": durs}), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    return salida


def crear_historia_pro(reel, salida, texto="LINK IN BIO ↑"):
    """Historia: el momento del producto (escena 2, ~7 s) con una flecha animada hacia la bio."""
    reel = Path(reel)
    # se corta justo en el cambio de escena para que la voz nunca quede a mitad de frase
    inicio, largo = 0.0, _duracion(reel)
    meta = reel.with_suffix(".json")
    if meta.exists():
        m = json.loads(meta.read_text(encoding="utf-8"))
        esc, dur = m["escenas"], m["duraciones"]
        if len(esc) > 2:
            inicio, largo, k = esc[1], 0.0, 1
            while k < len(dur) - 1 and (largo < 7.0 or k < 2):  # al menos la escena del producto, ~7-15 s
                if largo + dur[k] > 15.0 and largo > 0:
                    break
                largo += dur[k]
                k += 1
    fade = max(0.0, largo - 0.35)
    # letrero arriba, justo debajo del nombre de la cuenta (no tapa el producto ni los subtítulos)
    capa = Image.new("RGBA", (W, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = _fuente(46)
    w = d.textlength(texto, font=f)
    d.rounded_rectangle(((W - w) / 2 - 30, 40, (W + w) / 2 + 30, 120), 40, fill=(255, 225, 77, 235))
    d.text((W / 2, 80), texto, font=f, fill="#0E2433", anchor="mm")
    png = Path(salida).with_suffix(".png")
    capa.save(png)
    _ff("-ss", f"{inicio:.2f}", "-t", f"{largo:.2f}", "-i", str(reel), "-loop", "1", "-i", str(png),
        "-filter_complex", f"[0:v][1]overlay=x=0:y='170+8*sin(2*PI*t*1.4)':shortest=1,format=yuv420p[v];"
        f"[0:a]afade=t=out:st={fade:.2f}:d=0.35[a]", "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(salida))
    png.unlink(missing_ok=True)
    return salida
