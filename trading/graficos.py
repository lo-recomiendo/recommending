"""Gráficos animados de ejemplo (velas, niveles, flechas) para los reels educativos."""
import numpy as np
import cv2
from PIL import Image, ImageDraw

import render as R

VERDE_V = (46, 204, 113)
ROJO_V = (255, 90, 95)
ORO_V = (245, 197, 66)
GRIS_V = (154, 164, 178)
AZUL_V = (90, 160, 255)


def _velas(cierres, rng, ruido=0.25):
    out, prev = [], cierres[0]
    for c in cierres:
        o = prev
        h = max(o, c) + abs(rng.normal(0, ruido))
        l = min(o, c) - abs(rng.normal(0, ruido))
        out.append((o, h, l, c))
        prev = c
    return out


def _rango(rng, n, centro=0.0, ancho=1.2):
    x, out = centro, []
    for _ in range(n):
        x += rng.normal(0, 0.35) - (x - centro) * 0.35
        x = max(centro - ancho, min(centro + ancho, x))
        out.append(x)
    return out


def escenario(tipo):
    """Devuelve (velas, anotaciones). Precios ficticios: solo para ilustrar."""
    rng = np.random.default_rng(7)
    A = []  # anotaciones: ("h", precio, color, texto, desde_vela) | ("box", i0, i1, lo, hi, texto) | ("flecha", i, precio, arriba, texto, color)
    if tipo in ("rango", "breakout_up", "breakout_down", "falso", "sin_senal"):
        base = _rango(rng, 28 if tipo != "sin_senal" else 46)
        lo, hi = -1.45, 1.45
        if tipo == "rango":
            serie = base + _rango(rng, 10)
        elif tipo == "breakout_up":
            serie = base + list(np.cumsum([0.9, 0.8, 0.6, 0.5, 0.3, 0.4, 0.2, 0.3, 0.1, 0.3]) + base[-1])
        elif tipo == "breakout_down":
            serie = base + list(base[-1] - np.cumsum([0.9, 0.8, 0.6, 0.5, 0.3, 0.4, 0.2, 0.3, 0.1, 0.3]))
        elif tipo == "falso":
            serie = base + list(base[-1] + np.array([1.0, 1.4, 0.9, 0.2, -0.6, -1.2, -1.6, -1.9, -2.1, -2.0]))
        else:
            serie = base
        velas = _velas(serie, rng)
        A.append(("box", 0, 27 if tipo != "sin_senal" else len(velas) - 1, lo, hi,
                  R.T("Rango: el oro está quieto", "Range: gold is quiet") if tipo != "sin_senal" else R.T("No rompe el rango", "No breakout")))
        if tipo == "breakout_up":
            A += [("h", hi, VERDE_V, R.T("Entrada", "Entry"), 28), ("h", -0.2, ROJO_V, R.T("Stop loss", "Stop loss"), 28),
                  ("h", hi + 3.4, ORO_V, R.T("Take profit", "Take profit"), 28), ("flecha", 28, hi, True, R.T("COMPRA", "BUY"), VERDE_V)]
        elif tipo == "breakout_down":
            A += [("h", lo, ROJO_V, R.T("Entrada", "Entry"), 28), ("h", 0.2, ROJO_V, R.T("Stop loss", "Stop loss"), 28),
                  ("h", lo - 3.4, ORO_V, R.T("Take profit", "Take profit"), 28), ("flecha", 28, lo, False, R.T("VENTA", "SELL"), ROJO_V)]
        elif tipo == "falso":
            A += [("h", hi, VERDE_V, R.T("Entrada", "Entry"), 28), ("h", -0.2, ROJO_V, R.T("Stop loss", "Stop loss"), 28),
                  ("flecha", 28, hi, True, R.T("COMPRA", "BUY"), VERDE_V), ("nota", 37, -3.0, R.T("Ruptura falsa: pérdida controlada", "False breakout: controlled loss"), ROJO_V)]
        elif tipo == "sin_senal":
            A.append(("nota", 45, -2.1, R.T("Sin señal = el bot no opera", "No signal = no trade"), R.BLANCO))
        return velas, A
    if tipo in ("compra", "venta", "stoploss", "takeprofit"):
        sube = tipo in ("compra", "takeprofit")
        pasos = rng.normal(0.35 if sube else -0.35, 0.45, 26)
        if tipo == "stoploss":
            pasos = rng.normal(-0.3, 0.4, 26)
        serie = list(np.cumsum(np.r_[_rango(rng, 10), np.zeros(0)])) if False else _rango(rng, 10)
        serie += list(serie[-1] + np.cumsum(pasos))
        velas = _velas(serie, rng)
        e = velas[10][0]
        if tipo == "compra":
            A += [("h", e, AZUL_V, R.T("Entrada", "Entry"), 10), ("flecha", 10, e, True, R.T("COMPRA", "BUY"), VERDE_V),
                  ("nota", 30, serie[-1], R.T("Sube: ganas", "Price up: you win"), VERDE_V)]
        elif tipo == "venta":
            A += [("h", e, AZUL_V, R.T("Entrada", "Entry"), 10), ("flecha", 10, e, False, R.T("VENTA", "SELL"), ROJO_V),
                  ("nota", 30, serie[-1], R.T("Baja: ganas", "Price down: you win"), VERDE_V)]
        elif tipo == "stoploss":
            sl = e - 3.0
            velas = [v if i < 10 else (max(v[0], sl), max(v[1], sl), max(v[2], sl), max(v[3], sl))
                     for i, v in enumerate(velas)]
            A += [("h", e, AZUL_V, R.T("Entrada", "Entry"), 10), ("h", sl, ROJO_V, R.T("Stop loss", "Stop loss"), 10),
                  ("flecha", 10, e, True, R.T("COMPRA", "BUY"), VERDE_V)]
        else:
            tp = e + 5.0
            velas = [v if i < 10 else (min(v[0], tp), min(v[1], tp), min(v[2], tp), min(v[3], tp))
                     for i, v in enumerate(velas)]
            A += [("h", e, AZUL_V, R.T("Entrada", "Entry"), 10), ("h", tp, ORO_V, R.T("Take profit", "Take profit"), 10),
                  ("h", e - 2.5, ROJO_V, R.T("Stop loss", "Stop loss"), 10), ("flecha", 10, e, True, R.T("COMPRA", "BUY"), VERDE_V)]
        return velas, A
    if tipo == "noticia":
        serie = _rango(rng, 24, ancho=0.8) + [4.5, 3.2, 3.8, 2.9, 3.4, 3.0, 3.3]
        velas = _velas(serie, rng)
        A.append(("nota", 24, 4.6, R.T("Noticia: salto de precio", "News: price jump"), ORO_V))
        return velas, A
    if tipo == "rejilla":
        serie = list(np.cumsum(rng.normal(-0.32, 0.35, 34)) + 6)
        velas = _velas(serie, rng)
        for k, i in enumerate(range(4, 30, 5)):
            A.append(("h", velas[i][3], AZUL_V, R.T("Compra", "Buy") + f" {k + 1}" if k < 5 else "…", i))
        A.append(("nota", 26, serie[-1] - 1.0, R.T("Todas en contra a la vez", "All losing at once"), ROJO_V))
        return velas, A
    raise ValueError(tipo)


class Grafico(R.Escena):
    """Texto arriba + gráfico de velas que se dibuja de izquierda a derecha."""
    X0, Y0, X1, Y1 = 90, 700, R.W - 210, 1400

    def estatica(self):
        im = R._lienzo()
        d = ImageDraw.Draw(im)
        R._centrado(d, R._envolver(self.kw["cuerpo"], 30), 480, R.F(46), R.BLANCO, 1.3)
        d.text((R.W / 2, self.Y1 + 50), R.T("Ejemplo ilustrativo", "Illustrative example"), font=R.F(26, False), fill=R.GRIS, anchor="mm")
        tipo = self.kw["tipo"]
        if tipo == "martingala":
            return self._martingala(im)
        if tipo == "drawdown":
            return self._drawdown(im)
        velas, anot = escenario(tipo)
        precios = [p for v in velas for p in v[1:3]] + [a[1] for a in anot if a[0] == "h"] + \
                  [p for a in anot if a[0] == "box" for p in a[3:5]]
        lo, hi = min(precios), max(precios)
        pad = (hi - lo) * 0.12
        lo, hi = lo - pad, hi + pad
        n = len(velas)
        paso = (self.X1 - self.X0) / n
        X = lambda i: self.X0 + paso * (i + 0.5)
        Y = lambda p: self.Y1 - (p - lo) / (hi - lo) * (self.Y1 - self.Y0)
        d.rectangle((self.X0, self.Y0, self.X1, self.Y1), outline="#232B3B", width=2)
        self.vacio = np.array(im)
        full = im.copy()
        df = ImageDraw.Draw(full, "RGBA")
        for a in anot:
            if a[0] == "box":
                _, i0, i1, blo, bhi, txt = a
                df.rectangle((X(i0) - paso / 2, Y(bhi), X(i1) + paso / 2, Y(blo)), fill=(245, 197, 66, 28),
                             outline=(245, 197, 66, 160), width=3)
                df.text((X(i0), Y(bhi) - 12), txt, font=R.F(30, False), fill=ORO_V, anchor="ld")
        cw = max(4, paso * 0.62)
        for i, (o, h, l, c) in enumerate(velas):
            col = VERDE_V if c >= o else ROJO_V
            df.line((X(i), Y(h), X(i), Y(l)), fill=col, width=3)
            y0, y1 = sorted((Y(o), Y(c)))
            df.rectangle((X(i) - cw / 2, y0, X(i) + cw / 2, max(y1, y0 + 3)), fill=col)
        for a in anot:
            if a[0] == "h":
                _, p, col, txt, i = a
                x = X(i) - paso / 2
                for xx in range(int(x), self.X1, 22):
                    df.line((xx, Y(p), min(xx + 12, self.X1), Y(p)), fill=col, width=3)
                df.text((self.X1 + 8, Y(p)), txt, font=R.F(24), fill=col, anchor="lm")
            elif a[0] == "flecha":
                _, i, p, arriba, txt, col = a
                y = Y(p) + (70 if arriba else -70)
                df.polygon([(X(i), Y(p) + (14 if arriba else -14)), (X(i) - 22, y), (X(i) + 22, y)], fill=col)
                df.text((X(i), y + (30 if arriba else -30)), txt, font=R.F(34), fill=col, anchor="mm")
            elif a[0] == "nota":
                _, i, p, txt, col = a
                df.text((min(X(i), self.X1 - 10), Y(p) - 40), txt, font=R.F(34), fill=col, anchor="rm"
                        if X(i) > R.W / 2 else "lm")
        self.lleno = np.array(full.convert("RGB"))
        return im

    def cuadro(self, est, t):
        if not hasattr(self, "lleno"):
            return est
        k = min(1.0, t / 2.6)
        x = int(self.X0 + (R.W - self.X0) * (1 - (1 - k) ** 2))
        fr = self.vacio.copy()
        fr[:, :x] = self.lleno[:, :x]
        return Image.fromarray(fr)

    def _martingala(self, im):
        d = ImageDraw.Draw(im)
        tams = [1, 2, 4, 8, 16, 32]
        bw = (self.X1 - self.X0) / len(tams)
        for i, t in enumerate(tams):
            h = (self.Y1 - self.Y0 - 80) * t / tams[-1]
            x = self.X0 + i * bw + bw * 0.15
            d.rectangle((x, self.Y1 - h, x + bw * 0.7, self.Y1), fill=ROJO_V if i else GRIS_V)
            d.text((x + bw * 0.35, self.Y1 - h - 30), f"x{t}", font=R.F(34), fill=R.BLANCO, anchor="mm")
            d.text((x + bw * 0.35, self.Y1 + 22), (R.T("pérdida", "loss") + f" {i + 1}") if i else R.T("inicio", "start"), font=R.F(22, False),
                   fill=R.GRIS, anchor="mm")
        d.text((self.X0, self.Y0), R.T("Tamaño de cada operación", "Size of each trade"), font=R.F(30, False), fill=R.GRIS, anchor="la")
        return im

    def _drawdown(self, im):
        d = ImageDraw.Draw(im)
        v = np.array([0, 2, 3, 5, 4, 7, 9, 10, 8, 6, 5, 6, 8, 11, 12, 14], float)
        xs = np.linspace(self.X0, self.X1, len(v))
        ys = self.Y1 - (v - v.min() + 1) / (v.max() - v.min() + 2) * (self.Y1 - self.Y0)
        pts = np.stack([xs, ys], 1).astype(np.int32)
        arr = np.array(im)
        cv2.polylines(arr, [pts], False, ORO_V, 7, cv2.LINE_AA)
        im = Image.fromarray(arr)
        d = ImageDraw.Draw(im)
        d.line((xs[7], ys[7], xs[7], ys[10]), fill=ROJO_V, width=5)
        d.line((xs[7], ys[7], xs[10], ys[7]), fill=ROJO_V, width=2)
        d.text((xs[9], ys[10] + 70), R.T("Drawdown: caída desde el máximo", "Drawdown: drop from the peak"), font=R.F(32), fill=ROJO_V,
               anchor="mm")
        d.text((xs[7], ys[7] - 30), R.T("Máximo", "Peak"), font=R.F(28), fill=R.BLANCO, anchor="mm")
        return im
