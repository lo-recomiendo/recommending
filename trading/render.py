"""Dibuja reels verticales 1080x1920 para AT Algo Gold Breakout (oscuro + dorado)."""
import subprocess
import sys
import textwrap
from pathlib import Path

import cv2
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))
from video import _duracion, _ff, voz  # noqa: E402

W, H, FPS = 1080, 1920, 30
ORO, VERDE, ROJO, GRIS, BLANCO = "#F5C542", "#2ECC71", "#FF5A5F", "#9AA4B2", "#FFFFFF"
VOZ = "es-MX-JorgeNeural"
VOCES = {"es": "es-MX-JorgeNeural", "en": "en-US-GuyNeural"}
LANG = "es"


def set_lang(lang):
    """Cambia el idioma de todo lo que se dibuja y de la voz ("es" o "en")."""
    global LANG, VOZ, BASE
    LANG, VOZ, BASE = lang, VOCES[lang], None


def T(es, en):
    return en if LANG == "en" else es
NOMBRE = "AT Algo Gold Breakout"
FADE = 0.25
EFECTO = None  # función (escena, cuadro, t) -> cuadro; la clase semanal la usa para animaciones


def F(tam, negrita=True):
    return ImageFont.truetype(str(RAIZ / "assets" / ("DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf")), tam)


def pct(v, signo=True):
    s = f"{v:+.2f}" if signo else f"{v:.2f}"
    return s + "%" if LANG == "en" else s.replace(".", ",") + " %"


def pct_voz(v):
    if LANG == "en":
        return f"{'minus ' if v < 0 else ''}{abs(v):.2f} percent"
    n = f"{abs(v):.2f}".replace(".", ",")
    return f"{'menos ' if v < 0 else ''}{n} por ciento"


# ---------- fondo fijo (cabecera + pie) ----------
NEON = os.getenv("ESTILO_NEON", "1") == "1"  # fondo casi negro con cuadrícula y línea de precio luminosa


def _base():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    if NEON:
        top, bot = np.array([14, 17, 22], np.float32), np.array([7, 8, 11], np.float32)
    else:
        top, bot = np.array([18, 24, 38], np.float32), np.array([6, 8, 14], np.float32)
    grad = (top * (1 - y) + bot * y).astype(np.uint8)
    im = Image.fromarray(np.repeat(grad[:, None, :], W, axis=1).reshape(H, W, 3))
    d = ImageDraw.Draw(im)
    if NEON:  # cuadrícula tenue
        for x in range(0, W, 90):
            d.line((x, 0, x, H), fill=(22, 26, 33), width=1)
        for yy in range(0, H, 90):
            d.line((0, yy, W, yy), fill=(22, 26, 33), width=1)
    logo = Image.open(RAIZ / "docs" / "copia" / "logo.png").convert("RGBA").resize((150, 150), Image.LANCZOS)
    mask = Image.new("L", (150, 150), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 149, 149), fill=255)
    im.paste(logo, ((W - 150) // 2, 120), mask)
    d.text((W / 2, 310), NOMBRE, font=F(54), fill=ORO, anchor="mm")
    d.text((W / 2, 362), T("Bot de trading en oro · XAUUSD", "Gold trading bot · XAUUSD"), font=F(32, False), fill=GRIS, anchor="mm")
    d.line((140, 410, W - 140, 410), fill="#2A3346", width=3)
    d.text((W / 2, 1530), T("⚠ Alto riesgo · No es asesoría financiera", "⚠ High risk · Not financial advice"), font=F(30, False), fill=GRIS, anchor="mm")
    return im


BASE = None


def _lienzo():
    global BASE
    if BASE is None:
        BASE = _base()
    return BASE.copy()


def _centrado(d, lineas, y, fuente, color, salto=1.25):
    for ln in lineas:
        d.text((W / 2, y), ln, font=fuente, fill=color, anchor="mm")
        y += int(fuente.size * salto)
    return y


def _envolver(texto, ancho):
    out = []
    for parrafo in texto.split("\n"):
        out += textwrap.wrap(parrafo, ancho) or [""]
    return out


# ---------- escenas ----------
class Escena:
    def __init__(self, voz_txt, **kw):
        self.voz, self.kw = voz_txt, kw

    def estatica(self):
        return _lienzo()

    def cuadro(self, est, t):
        return est


class Titulo(Escena):
    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        y = _centrado(d, _envolver(self.kw["titulo"], 16), 760, F(84), BLANCO)
        if self.kw.get("sub"):
            _centrado(d, _envolver(self.kw["sub"], 30), y + 60, F(44, False), ORO)
        return im


class Numero(Escena):
    """Etiqueta + número grande que cuenta hacia arriba."""

    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        d.text((W / 2, 640), self.kw["etiqueta"], font=F(52), fill=GRIS, anchor="mm")
        if self.kw.get("sub"):
            _centrado(d, _envolver(self.kw["sub"], 30), 1130, F(44, False), BLANCO)
        return im

    def cuadro(self, est, t):
        v = self.kw["valor"]
        k = min(1.0, t / 1.2)
        k = 1 - (1 - k) ** 3
        im = est.copy()
        color = VERDE if v >= 0 else ROJO
        ImageDraw.Draw(im).text((W / 2, 880), pct(v * k, self.kw.get("signo", True)),
                                font=F(170), fill=color, anchor="mm")
        return im


class Curva(Escena):
    """Curva de crecimiento que se dibuja de izquierda a derecha."""
    X0, Y0, X1, Y1 = 110, 600, W - 90, 1280

    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        d.text((W / 2, 500), self.kw["etiqueta"], font=F(48), fill=BLANCO, anchor="mm")
        vals = np.array(self.kw["valores"], np.float32)
        lo, hi = min(0.0, float(vals.min())), max(1.0, float(vals.max()))
        pad = (hi - lo) * 0.1
        lo, hi = lo - pad, hi + pad
        self._ys = lambda v: self.Y1 - (v - lo) / (hi - lo) * (self.Y1 - self.Y0)
        for g in np.linspace(lo, hi, 5)[1:-1]:
            yy = self._ys(g)
            d.line((self.X0, yy, self.X1, yy), fill="#232B3B", width=2)
            d.text((self.X0 - 12, yy), f"{g:.0f}%", font=F(26, False), fill=GRIS, anchor="rm")
        d.line((self.X0, self._ys(0), self.X1, self._ys(0)), fill="#3A4559", width=3)
        self.vacio = np.array(im)
        xs = np.linspace(self.X0, self.X1, len(vals))
        pts = np.stack([xs, [self._ys(v) for v in vals]], 1).astype(np.int32)
        lleno = self.vacio.copy()
        poly = np.vstack([pts, [[self.X1, int(self._ys(0))], [self.X0, int(self._ys(0))]]])
        capa = lleno.copy()
        cv2.fillPoly(capa, [poly], (245, 197, 66))
        lleno = cv2.addWeighted(capa, 0.18, lleno, 0.82, 0)
        cv2.polylines(lleno, [pts], False, (245, 197, 66), 7, cv2.LINE_AA)
        self.lleno = lleno
        self.fin = pts[-1]
        return im

    def cuadro(self, est, t):
        k = min(1.0, t / 2.5)
        k = 1 - (1 - k) ** 2
        x = int(self.X0 + (self.X1 - self.X0) * k) + 8
        fr = self.vacio.copy()
        fr[:, :x] = self.lleno[:, :x]
        if k >= 1:
            im = Image.fromarray(fr)
            d = ImageDraw.Draw(im)
            v = self.kw["valores"][-1]
            d.text((W / 2, 1400), pct(v), font=F(90), fill=VERDE if v >= 0 else ROJO, anchor="mm")
            return im
        return Image.fromarray(fr)


class Tarjetas(Escena):
    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        items = self.kw["items"]
        cw, ch, gap = 420, 300, 40
        x0 = (W - 2 * cw - gap) / 2
        for i, (et, val, color) in enumerate(items):
            x = x0 + (i % 2) * (cw + gap)
            y = 560 + (i // 2) * (ch + gap)
            d.rounded_rectangle((x, y, x + cw, y + ch), 32, fill="#161D2B", outline="#2A3346", width=3)
            d.text((x + cw / 2, y + 115), val, font=F(70), fill=color, anchor="mm")
            yy = y + 210
            for ln in _envolver(et, 18):
                d.text((x + cw / 2, yy), ln, font=F(34, False), fill=GRIS, anchor="mm")
                yy += 42
        return im


class Texto(Escena):
    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        y = 560
        if self.kw.get("titulo"):
            y = _centrado(d, _envolver(self.kw["titulo"], 18), y, F(70), ORO) + 50
        _centrado(d, _envolver(self.kw["cuerpo"], 26), y, F(52), BLANCO, 1.35)
        return im


class CTA(Escena):
    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        y = _centrado(d, T(["Cópiala en", "Axi Copy Trading"], ["Copy it on", "Axi Copy Trading"]), 600, F(76), BLANCO)
        y = _centrado(d, _envolver(T(f"Busca “{NOMBRE}” y toca Copiar", f"Search “{NOMBRE}” and tap Copy"), 28), y + 50, F(44, False), ORO)
        txt = T("LINK EN MI PERFIL ↑", "LINK IN MY BIO ↑")
        f = F(64)
        w = d.textlength(txt, font=f)
        d.rounded_rectangle(((W - w) / 2 - 50, y + 90, (W + w) / 2 + 50, y + 210), 60, fill=ORO)
        d.text((W / 2, y + 150), txt, font=f, fill="#0E1420", anchor="mm")
        return im


class Aviso(Escena):
    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        y = _centrado(d, [T("⚠ Aviso de riesgo", "⚠ Risk warning")], 620, F(66), ROJO) + 60
        _centrado(d, _envolver(self.kw.get("cuerpo",
                  T("El trading con CFDs y apalancamiento es de alto riesgo y puedes perder tu dinero. "
                    "Resultados pasados no garantizan resultados futuros. Copia solo lo que puedas permitirte perder.",
                    "Trading leveraged CFDs is high risk and you can lose your money. "
                    "Past performance does not guarantee future results. Only copy what you can afford to lose.")),
                  28), y, F(46, False), BLANCO, 1.4)
        return im


# ---------- ensamblado ----------
def crear(escenas, salida):
    salida = Path(salida)
    tmp = salida.with_suffix("")
    tmp.mkdir(parents=True, exist_ok=True)
    audios, durs = [], []
    for i, e in enumerate(escenas):
        a = tmp / f"a{i}.mp3"
        voz(e.voz, VOZ, a)
        audios.append(a)
        durs.append(_duracion(a) + 0.45)
    durs[-1] += 0.8
    crear.duraciones = list(durs)  # para armar capítulos en videos largos

    # audio: cada voz rellenada con silencio hasta su duración
    partes = []
    for i, (a, dur) in enumerate(zip(audios, durs)):
        p = tmp / f"p{i}.wav"
        _ff("-i", str(a), "-af", "apad,aresample=44100", "-ac", "2", "-t", f"{dur:.3f}", str(p))
        partes.append(p)
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
    audio = tmp / "audio.wav"
    _ff("-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(audio))

    video = tmp / "video.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    previo = None
    t_total = 0.0
    for e, dur in zip(escenas, durs):
        e.dur, e.t0 = dur, t_total
        t_total += dur
        est = e.estatica()
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            fr = e.cuadro(est, t)
            fr = fr if isinstance(fr, np.ndarray) else np.asarray(fr.convert("RGB"))
            if EFECTO is not None:
                fr = EFECTO(e, fr, t)
            if previo is not None and t < FADE:
                fr = cv2.addWeighted(previo, 1 - t / FADE, fr, t / FADE, 0)
            proc.stdin.write(np.ascontiguousarray(fr).tobytes())
            ultimo = fr
        previo = ultimo
    proc.stdin.close()
    proc.wait()

    _ff("-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(salida))
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return salida


class CTAEdu(Escena):
    """Cierre de los reels educativos: primero seguir aprendiendo, luego copiar con el link."""

    def estatica(self):
        im = _lienzo()
        d = ImageDraw.Draw(im)
        y = _centrado(d, [T("Mañana aprendes:", "Tomorrow you learn:")], 560, F(48, False), GRIS)
        y = _centrado(d, _envolver(self.kw["siguiente"], 20), y + 10, F(66), ORO) + 70
        y = _centrado(d, _envolver(T("¿Quieres que el bot opere por ti? Abre tu cuenta en Axi y copia ",
                                     "Want the bot to trade for you? Open your Axi account and copy ")
                                   + f"“{NOMBRE}”", 30), y, F(42, False), BLANCO, 1.3)
        txt, f = T("LINK EN MI PERFIL ↑", "LINK IN MY BIO ↑"), F(60)
        w = d.textlength(txt, font=f)
        d.rounded_rectangle(((W - w) / 2 - 46, y + 50, (W + w) / 2 + 46, y + 162), 56, fill=ORO)
        d.text((W / 2, y + 106), txt, font=f, fill="#0E1420", anchor="mm")
        return im
