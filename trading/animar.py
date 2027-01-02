"""Animaciones para la clase semanal (video largo): texto que entra línea por línea, títulos que aparecen
con número de lección, partículas doradas de fondo y barra de progreso de la clase.

Todo se compone en uint8 con OpenCV; las capas de texto se dibujan una sola vez por escena.
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

import ilustraciones as IL
import render as R

ORO_RGB = (245, 197, 66)


def _ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _capa_texto(texto, fuente, color):
    """Devuelve (rgb uint8, alfa float32 0..1) de una línea de texto, recortada a su tamaño."""
    w = int(fuente.getlength(texto)) + 20
    h = int(fuente.size * 1.45)
    im = Image.new("RGBA", (max(w, 4), h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, h // 2), texto, font=fuente, fill=color, anchor="lm")
    a = np.asarray(im)
    return np.ascontiguousarray(a[:, :, :3]), a[:, :, 3].astype(np.float32) / 255.0


def _pegar(fr, rgb, alfa, x, y, opacidad=1.0):
    """Pega una capa con alfa sobre el cuadro (en su lugar), recortando bordes."""
    h, w = alfa.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(R.W, x + w), min(R.H, y + h)
    if x1 <= x0 or y1 <= y0 or opacidad <= 0:
        return
    a = alfa[y0 - y:y1 - y, x0 - x:x1 - x] * opacidad
    a3 = a[:, :, None]
    roi = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = (roi * (1 - a3) + rgb[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) * a3).astype(np.uint8)


def _pegar_premult(fr, rgb, alfa, rgb_f, x, y):
    """Pega una capa premultiplicada (cairo): fondo*(1-a) + color."""
    h, w = alfa.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(R.W, x + w), min(R.H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    a3 = alfa[y0 - y:y1 - y, x0 - x:x1 - x, None]
    roi = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = np.clip(roi * (1 - a3) + rgb_f[y0 - y:y1 - y, x0 - x:x1 - x], 0, 255).astype(np.uint8)


# ---------- partículas doradas de fondo ----------
class _Particulas:
    NIVELES = 8

    def __init__(self, n=24, seed=11):
        rng = np.random.default_rng(seed)
        self.p = [(rng.uniform(0, R.W), rng.uniform(430, 1480), int(rng.integers(8, 26)), rng.uniform(10, 30),
                   rng.uniform(0, 6.28), rng.uniform(0.18, 0.45)) for _ in range(n)]
        self.cache = {}

    def _sprite(self, r, nivel):
        k = (r, nivel)
        if k not in self.cache:
            y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
            g = np.exp(-(x * x + y * y) / (2 * (r / 2.3) ** 2)) * (nivel / self.NIVELES)
            self.cache[k] = np.clip(g[:, :, None] * np.array(ORO_RGB, np.float32), 0, 255).astype(np.uint8)
        return self.cache[k]

    def aplicar(self, fr, t):
        for x0, y0, r, vel, ph, a in self.p:
            y = 430 + ((y0 - vel * t) - 430) % 1050
            x = x0 + 22 * math.sin(t * 0.5 + ph)
            nivel = max(1, int(round(a * (0.65 + 0.35 * math.sin(t * 1.1 + ph)) * self.NIVELES)))
            s = self._sprite(r, nivel)
            xi, yi = int(x) - r, int(y) - r
            x1, y1 = min(R.W, xi + s.shape[1]), min(R.H, yi + s.shape[0])
            xa, ya = max(0, xi), max(0, yi)
            if x1 <= xa or y1 <= ya:
                continue
            fr[ya:y1, xa:x1] = cv2.add(fr[ya:y1, xa:x1], s[ya - yi:y1 - yi, xa - xi:x1 - xi])


PARTICULAS = _Particulas()


def _barra(fr, n, total, t, k_local):
    """Barra de progreso de la clase: un segmento por lección; el actual se llena durante la lección."""
    y, alto, margen, sep = 1468, 10, 150, 14
    ancho = (R.W - 2 * margen - sep * (total - 1)) / total
    for i in range(total):
        x0 = int(margen + i * (ancho + sep))
        x1 = int(x0 + ancho)
        cv2.rectangle(fr, (x0, y), (x1, y + alto), (42, 51, 70), -1)
        if i + 1 < n:
            cv2.rectangle(fr, (x0, y), (x1, y + alto), (150, 120, 40), -1)
        elif i + 1 == n:
            xm = int(x0 + (x1 - x0) * min(1.0, k_local))
            cv2.rectangle(fr, (x0, y), (xm, y + alto), ORO_RGB, -1)


class _LineaNeon:
    """Línea de precio luminosa que avanza por la pantalla (verde cuando sube, roja cuando baja),
    con tarjetas de operación que aparecen y se desvanecen a los lados."""
    PUNTOS = 34       # puntos visibles en pantalla
    VEL = 1.6         # puntos por segundo
    Y0, Y1 = 760, 1440

    def __init__(self, seed=5):
        rng = np.random.default_rng(seed)
        pasos = rng.normal(0.18, 1.0, 4000)
        pasos += np.repeat(rng.normal(0, 0.9, 4000 // 25), 25)  # tramos de tendencia
        self.v = np.cumsum(pasos)
        self.tarjetas = None

    def _hacer_tarjetas(self):
        out = []
        for txt, sub, col in (("XAUUSD", R.T("Ruptura ▲", "Breakout ▲"), (46, 204, 113)),
                              ("XAUUSD", "Stop loss ✓", (255, 90, 95)),
                              ("XAU/USD", R.T("Riesgo fijo", "Fixed risk"), (46, 204, 113)),
                              ("GOLD", R.T("Sin martingala", "No martingale"), (245, 197, 66))):
            im = Image.new("RGBA", (330, 118), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((2, 2, 327, 115), 18, fill=(17, 21, 28, 235), outline=(40, 46, 58, 255), width=2)
            d.rectangle((16, 22, 22, 96), fill=col + (255,))
            d.text((40, 38), txt, font=R.F(34), fill=(235, 238, 245), anchor="lm")
            d.text((40, 82), sub, font=R.F(28, False), fill=col, anchor="lm")
            a = np.asarray(im)
            out.append((np.ascontiguousarray(a[:, :, :3]), a[:, :, 3].astype(np.float32) / 255.0))
        self.tarjetas = out

    def aplicar(self, fr, t):
        i0 = t * self.VEL
        k = int(i0)
        f = i0 - k
        seg = self.v[k:k + self.PUNTOS + 2]
        lo, hi = seg.min(), seg.max()
        if hi - lo < 1e-6:
            hi = lo + 1
        xs = (np.arange(len(seg)) - f) * (R.W / self.PUNTOS)
        ys = self.Y1 - (seg - lo) / (hi - lo) * (self.Y1 - self.Y0)
        capa = np.zeros_like(fr)
        n_vis = int(self.PUNTOS * 0.78)  # la punta va al 78 % del ancho
        for j in range(min(n_vis, len(seg) - 1)):
            p1, p2 = (int(xs[j]), int(ys[j])), (int(xs[j + 1]), int(ys[j + 1]))
            col = (46, 204, 113) if seg[j + 1] >= seg[j] else (255, 90, 95)
            for ancho, k_col in ((26, 0.16), (12, 0.38), (5, 1.0)):
                cv2.line(capa, p1, p2, tuple(int(c * k_col) for c in col), ancho, cv2.LINE_AA)
        jx, jy = int(xs[n_vis]), int(ys[n_vis])
        col = (46, 204, 113) if seg[n_vis] >= seg[n_vis - 1] else (255, 90, 95)
        r = int(14 + 4 * math.sin(t * 6))
        cv2.circle(capa, (jx, jy), r + 14, tuple(int(c * 0.25) for c in col), -1, cv2.LINE_AA)
        cv2.circle(capa, (jx, jy), r, col, -1, cv2.LINE_AA)
        fr[:] = cv2.addWeighted(fr, 1.0, capa, 0.55, 0)
        self.solo_tarjetas(fr, t)

    def solo_tarjetas(self, fr, t):
        # tarjetas: una cada 3,5 s, entra y sale con fundido, alternando lados
        if self.tarjetas is None:
            self._hacer_tarjetas()
        n = int(t // 3.5)
        local = t - n * 3.5
        a = min(1.0, local / 0.5, max(0.0, (3.2 - local) / 0.5))
        if a > 0:
            rgb, al = self.tarjetas[n % len(self.tarjetas)]
            x = 40 if n % 2 == 0 else R.W - 370
            y = 1240 if n % 2 == 0 else 1090
            _pegar(fr, rgb, al, x, y + int((1 - a) * 20), 0.9 * a)


LINEA = _LineaNeon()


def efecto(escena, fr, t):
    """Se aplica a cada cuadro (render.EFECTO): línea de precio neón (o partículas) y barra de progreso."""
    fr = np.array(fr, copy=True)
    if R.NEON and type(escena).__name__ not in ("Grafico", "Curva"):  # esas ya tienen su propio gráfico
        if getattr(escena, "dib", None):  # con dibujo: el dibujo es el protagonista, sin línea ni tarjetas
            pass
        elif type(escena).__name__ in ("CTA", "CTAEdu", "Aviso", "Tarjetas", "AnimTitulo"):  # títulos, mucho texto o botón: nada encima
            pass
        else:
            LINEA.aplicar(fr, getattr(escena, "t0", 0.0) + t)
    elif not R.NEON:
        PARTICULAS.aplicar(fr, getattr(escena, "t0", 0.0) + t)
    prog = getattr(escena, "progreso", None)
    if prog:
        n, total, k0, k1 = prog
        dur = max(0.1, getattr(escena, "dur", 1.0))
        _barra(fr, n, total, t, k0 + (k1 - k0) * min(1.0, t / dur))
    return fr


# ---------- escenas animadas ----------
class AnimTexto(R.Escena):
    """Como render.Texto, pero cada línea entra deslizándose hacia arriba, una tras otra."""

    def estatica(self):
        im = R._lienzo()
        self.base = np.asarray(im.convert("RGB"))
        lineas = []
        y = 520 if self.kw.get("dibujo") else 560
        if self.kw.get("titulo"):
            f = R.F(70)
            for ln in R._envolver(self.kw["titulo"], 18):
                lineas.append((ln, f, R.ORO, y))
                y += int(f.size * 1.25)
            y += 50
        f = R.F(52)
        for ln in R._envolver(self.kw["cuerpo"], 26):
            lineas.append((ln, f, R.BLANCO, y))
            y += int(f.size * 1.35)
        self.capas = []
        for ln, f, col, yy in lineas:
            rgb, a = _capa_texto(ln, f, col)
            self.capas.append((rgb, a, (R.W - a.shape[1]) // 2, yy - a.shape[0] // 2))
        # dibujo animado debajo del texto, si hay espacio
        self.dib = None
        if self.kw.get("dibujo"):
            arriba = int(y) + 10
            alto = 1430 - arriba
            if alto >= 300:
                alto = min(alto, 520)
                self.dib = (self.kw["dibujo"], 880, alto, (R.W - 880) // 2, 1430 - alto - max(0, (1430 - arriba - alto) // 2))
        return im

    def cuadro(self, est, t):
        fr = self.base.copy()
        n = len(self.capas)
        dur = getattr(self, "dur", 3.0)
        paso = min(0.55, (dur * 0.55) / max(1, n))
        for k, (rgb, a, x, y) in enumerate(self.capas):
            e = _ease((t - k * paso) / 0.45)
            if e > 0:
                _pegar(fr, rgb, a, x, y + int((1 - e) * 46), e)
        if self.dib:
            nombre, w, h, x, y = self.dib
            td = t - 0.35
            e = _ease(td / 0.5)
            if e > 0:
                rgb, a = IL.render(nombre, w, h, td)
                _pegar_premult(fr, rgb, a * e, rgb.astype(np.float32) * e, x, y + int((1 - e) * 60))
        return fr


class AnimTitulo(R.Escena):
    """Título que crece al entrar, con línea dorada que se extiende y número de lección opcional."""

    def estatica(self):
        im = R._lienzo()
        self.base = np.asarray(im.convert("RGB"))
        f = R.F(84)
        y = 760
        self.capas = []
        for ln in R._envolver(self.kw["titulo"], 16):
            rgb, a = _capa_texto(ln, f, R.BLANCO)
            self.capas.append((rgb, a, y))
            y += int(f.size * 1.25)
        self.y_linea = y - 30
        self.sub = None
        if self.kw.get("sub"):
            rgb, a = _capa_texto(self.kw["sub"], R.F(44, False), R.VERDE if R.NEON else R.ORO)
            self.sub = (rgb, a, self.y_linea + 70)
        self.num = None
        if self.kw.get("num"):
            d = 170
            c = Image.new("RGBA", (d, d), (0, 0, 0, 0))
            dc = ImageDraw.Draw(c)
            dc.ellipse((4, 4, d - 4, d - 4), fill=ORO_RGB + (255,))
            dc.text((d / 2, d / 2 + 4), str(self.kw["num"]), font=R.F(96), fill="#0E1420", anchor="mm")
            arr = np.asarray(c)
            self.num = (np.ascontiguousarray(arr[:, :, :3]), arr[:, :, 3].astype(np.float32) / 255.0)
        return im

    def cuadro(self, est, t):
        fr = self.base.copy()
        if getattr(self, "t0", 0.0) == 0.0:
            t = max(t, 1.3)  # primera escena: el título ya completo desde el primer cuadro (es la portada en Instagram)
        if self.num:
            e = _ease(t / 0.4)
            if e > 0:
                s = 0.5 + 0.5 * e + 0.08 * math.sin(min(1.0, t / 0.6) * math.pi)
                rgb, a = self.num
                tam = max(4, int(a.shape[0] * s))
                rgb2 = cv2.resize(rgb, (tam, tam), interpolation=cv2.INTER_LINEAR)
                a2 = cv2.resize(a, (tam, tam), interpolation=cv2.INTER_LINEAR)
                _pegar(fr, rgb2, a2, (R.W - tam) // 2, 560 - tam // 2, e)
        e = _ease((t - 0.15) / 0.5)
        if e > 0:
            s = 0.86 + 0.14 * e
            for rgb, a, y in self.capas:
                w, h = max(4, int(a.shape[1] * s)), max(4, int(a.shape[0] * s))
                rgb2 = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_LINEAR)
                a2 = cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)
                _pegar(fr, rgb2, a2, (R.W - w) // 2, y - h // 2, e)
        e = _ease((t - 0.45) / 0.6)
        if e > 0:
            mitad = int(260 * e)
            cv2.rectangle(fr, (R.W // 2 - mitad, self.y_linea), (R.W // 2 + mitad, self.y_linea + 6), ORO_RGB, -1)
        if self.sub:
            e = _ease((t - 0.7) / 0.5)
            if e > 0:
                rgb, a, y = self.sub
                _pegar(fr, rgb, a, (R.W - a.shape[1]) // 2, y - a.shape[0] // 2 + int((1 - e) * 30), e)
        return fr


def animar_escenas(escenas):
    """Convierte las escenas normales de un reel en sus versiones animadas:
    Titulo -> AnimTitulo y Texto -> AnimTexto con un dibujo de trading según lo que dice la escena."""
    usados, out = [], []
    for e in escenas:
        if type(e) is R.Titulo:
            n = AnimTitulo(e.voz, **e.kw)
        elif type(e) is R.Texto:
            kw = dict(e.kw)
            if "dibujo" not in kw:
                d = IL.elegir(e.voz + " " + kw.get("titulo", "") + " " + kw.get("cuerpo", ""), len(usados), usados)
                if d:
                    kw["dibujo"] = d
                    usados.append(d)
            n = AnimTexto(e.voz, **kw)
        else:
            n = e
        out.append(n)
    return out
