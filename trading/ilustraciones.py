"""Dibujos animados de trading para la clase semanal (cairo, antialiasing).

Cada dibujo es una función (ctx, w, h, p, t): p = avance de la entrada (0..1), t = segundos de la escena.
elegir(texto, k) escoge un dibujo según las palabras de la escena (o ninguno si no hay coincidencia).
"""
import math

import cairocffi as cairo
import numpy as np

ORO = (0.96, 0.77, 0.26)
ORO_C = (1.0, 0.88, 0.5)
VERDE = (0.18, 0.80, 0.44)
ROJO = (1.0, 0.35, 0.37)
GRIS = (0.60, 0.64, 0.70)
PANEL = (0.10, 0.13, 0.19)
BORDE = (0.17, 0.21, 0.29)
BLANCO = (1, 1, 1)
OSCURO = (0.05, 0.08, 0.13)


def L(es, en):
    import render
    return render.T(es, en)


def _e(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def _panel(c, w, h, a=1.0):
    import render
    if render.NEON:  # estilo neón: sin caja, el dibujo flota sobre la cuadrícula
        return
    _rrect(c, 4, 4, w - 8, h - 8, 26)
    c.set_source_rgba(*PANEL, 0.92 * a)
    c.fill_preserve()
    c.set_source_rgba(*BORDE, a)
    c.set_line_width(3)
    c.stroke()


def _texto(c, s, x, y, tam, col, centro=True, negrita=True):
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if negrita else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(tam)
    xb, _, ancho = c.text_extents(s)[:3]
    c.move_to(x - (ancho / 2 + xb if centro else 0), y)
    c.set_source_rgb(*col)
    c.show_text(s)


def _serie(n, seed, tendencia=0.0, vol=1.0):
    rng = np.random.default_rng(seed)
    v = np.cumsum(rng.normal(tendencia, vol, n))
    return v


def _velas_datos(n, seed, tendencia=0.15):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(tendencia, 1.0, n))
    o = np.r_[c[0] - 0.5, c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0.2, 1.0, n)
    l = np.minimum(o, c) - rng.uniform(0.2, 1.0, n)
    return o, h, l, c


def _dibujar_velas(c, x0, y0, x1, y1, datos, k_visibles, ancho=0.6):
    o, h, l, cl = datos
    n = len(cl)
    lo, hi = l.min(), h.max()
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)  # noqa: E731
    paso = (x1 - x0) / n
    for i in range(min(n, int(k_visibles))):
        x = x0 + paso * (i + 0.5)
        col = VERDE if cl[i] >= o[i] else ROJO
        c.set_source_rgb(*col)
        c.set_line_width(2.5)
        c.move_to(x, Y(h[i]))
        c.line_to(x, Y(l[i]))
        c.stroke()
        ya, yb = sorted((Y(o[i]), Y(cl[i])))
        c.rectangle(x - paso * ancho / 2, ya, paso * ancho, max(3, yb - ya))
        c.fill()
    return Y, paso


def _linea_parcial(c, pts, k, col, ancho=5):
    """Dibuja la polilínea hasta la fracción k (0..1)."""
    if k <= 0 or len(pts) < 2:
        return None
    n = (len(pts) - 1) * min(1.0, k)
    c.set_source_rgb(*col)
    c.set_line_width(ancho)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    i = 0
    while i + 1 <= n:
        c.line_to(*pts[i + 1])
        i += 1
    if i < len(pts) - 1:
        f = n - i
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
        c.line_to(x, y)
        fin = (x, y)
    else:
        fin = pts[-1]
    c.stroke()
    return fin


# ---------- dibujos ----------
def velas_media(c, w, h, p, t):
    _panel(c, w, h, p)
    datos = _velas_datos(28, 3)
    x0, y0, x1, y1 = 40, 60, w - 40, h - 40
    Y, paso = _dibujar_velas(c, x0, y0, x1, y1, datos, _e(t / 2.2) * 28)
    cl = datos[3]
    ma = np.convolve(cl, np.ones(5) / 5, mode="same")
    pts = [(x0 + paso * (i + 0.5), Y(v)) for i, v in enumerate(ma[2:-2], 2)]
    _linea_parcial(c, pts, _e((t - 0.8) / 2.0), ORO, 5)
    _texto(c, L("Media móvil", "Moving average"), 120, 44, 26, ORO, centro=False)


def rsi(c, w, h, p, t):
    _panel(c, w, h, p)
    x0, x1, y0, y1 = 70, w - 40, 70, h - 50
    Y = lambda v: y1 - v / 100 * (y1 - y0)  # noqa: E731
    c.set_source_rgba(*ROJO, 0.14)
    c.rectangle(x0, Y(100), x1 - x0, Y(70) - Y(100))
    c.fill()
    c.set_source_rgba(*VERDE, 0.14)
    c.rectangle(x0, Y(30), x1 - x0, Y(0) - Y(30))
    c.fill()
    for v, col in ((70, ROJO), (30, VERDE)):
        c.set_source_rgb(*col)
        c.set_line_width(2)
        c.set_dash([10, 8])
        c.move_to(x0, Y(v))
        c.line_to(x1, Y(v))
        c.stroke()
        c.set_dash([])
        _texto(c, str(v), 40, Y(v) + 9, 24, col)
    xs = np.linspace(x0, x1, 80)
    vals = 50 + 32 * np.sin(np.linspace(0, 4.2 * math.pi, 80)) + 6 * np.sin(np.linspace(0, 17, 80))
    fin = _linea_parcial(c, list(zip(xs, Y(vals))), _e(t / 3.0), ORO, 5)
    if fin:
        c.set_source_rgb(*ORO_C)
        c.arc(fin[0], fin[1], 10 + 3 * math.sin(t * 6), 0, 2 * math.pi)
        c.fill()
    _texto(c, "RSI", w / 2, 48, 32, BLANCO)
    _texto(c, L("sobrecompra", "overbought"), x1 - 110, Y(85) + 8, 22, ROJO)
    _texto(c, L("sobreventa", "oversold"), x1 - 110, Y(15) + 8, 22, VERDE)


def macd(c, w, h, p, t):
    _panel(c, w, h, p)
    x0, x1, ym = 50, w - 40, h / 2 + 20
    n = 26
    vals = np.sin(np.linspace(0.3, 2.5 * math.pi, n)) * (h * 0.30)
    paso = (x1 - x0) / n
    k = _e(t / 2.4)
    for i, v in enumerate(vals):
        crece = _e(k * n - i)
        if crece <= 0:
            continue
        col = VERDE if v >= 0 else ROJO
        c.set_source_rgba(*col, 0.85)
        c.rectangle(x0 + i * paso + 3, ym, paso - 6, -v * crece)
        c.fill()
    c.set_source_rgb(*GRIS)
    c.set_line_width(2)
    c.move_to(x0, ym)
    c.line_to(x1, ym)
    c.stroke()
    xs = np.linspace(x0, x1, 60)
    l1 = ym - np.sin(np.linspace(0, 2.5 * math.pi, 60)) * h * 0.32
    l2 = ym - np.sin(np.linspace(-0.5, 2.5 * math.pi - 0.5, 60)) * h * 0.30
    _linea_parcial(c, list(zip(xs, l1)), _e((t - 0.5) / 2.2), ORO, 4)
    _linea_parcial(c, list(zip(xs, l2)), _e((t - 0.7) / 2.2), (0.40, 0.65, 1.0), 4)
    _texto(c, "MACD", w / 2, 48, 32, BLANCO)


def bollinger(c, w, h, p, t):
    _panel(c, w, h, p)
    x0, x1, y0, y1 = 40, w - 40, 70, h - 40
    v = _serie(70, 8, 0.05, 1.0)
    v = np.convolve(v, np.ones(3) / 3, mode="same")
    m = np.convolve(v, np.ones(9) / 9, mode="same")
    sd = np.array([np.std(v[max(0, i - 8):i + 1]) + 0.8 for i in range(len(v))])
    hi, lo = m + 2 * sd, m - 2 * sd
    a, b = lo.min(), hi.max()
    xs = np.linspace(x0, x1, len(v))
    Y = lambda q: y1 - (q - a) / (b - a) * (y1 - y0)  # noqa: E731
    k = _e(t / 2.8)
    n = max(2, int(len(v) * k))
    c.set_source_rgba(0.40, 0.65, 1.0, 0.15)
    c.move_to(xs[0], Y(hi[0]))
    for i in range(1, n):
        c.line_to(xs[i], Y(hi[i]))
    for i in range(n - 1, -1, -1):
        c.line_to(xs[i], Y(lo[i]))
    c.close_path()
    c.fill()
    for serie, col, an in ((hi, (0.40, 0.65, 1.0), 3), (lo, (0.40, 0.65, 1.0), 3), (m, GRIS, 2), (v, ORO, 5)):
        _linea_parcial(c, list(zip(xs, Y(serie))), k, col, an)
    _texto(c, L("Bandas de Bollinger", "Bollinger Bands"), w / 2, 48, 30, BLANCO)


def soporte_resistencia(c, w, h, p, t):
    _panel(c, w, h, p)
    x0, x1 = 40, w - 40
    ys, yr = h - 80, 100
    for y, col, txt in ((yr, ROJO, L("Resistencia", "Resistance")), (ys, VERDE, L("Soporte", "Support"))):
        c.set_source_rgba(*col, 0.18)
        c.rectangle(x0, y - 16, (x1 - x0) * _e(t / 0.8), 32)
        c.fill()
        _texto(c, txt, x1 - 100, y - 24 if y == yr else y + 46, 24, col)
    xs = np.linspace(x0 + 20, x1 - 20, 9)
    pts = [(x, ys if i % 2 == 0 else yr) for i, x in enumerate(xs)]
    pts = [(x, y + (-10 if y == ys else 10)) for x, y in pts]
    fin = _linea_parcial(c, pts, _e(t / 3.2), ORO, 5)
    if fin:
        c.set_source_rgb(*ORO_C)
        c.arc(fin[0], fin[1], 12, 0, 2 * math.pi)
        c.fill()


def breakout(c, w, h, p, t):
    _panel(c, w, h, p)
    datos = _velas_datos(30, 21, 0.0)
    o, hh, l, cl = [np.array(x) for x in datos]
    cl[22:] = cl[22:] + np.linspace(2, 9, 8)
    o[22:] = o[22:] + np.linspace(1.5, 8, 8)
    hh[22:] = np.maximum(o[22:], cl[22:]) + 0.6
    l[22:] = np.minimum(o[22:], cl[22:]) - 0.4
    x0, y0, x1, y1 = 40, 70, w - 40, h - 40
    Y, paso = _dibujar_velas(c, x0, y0, x1, y1, (o, hh, l, cl), _e(t / 2.6) * 30)
    top = Y(max(hh[:22]))
    c.set_source_rgba(*ORO, 0.9)
    c.set_line_width(3)
    c.set_dash([12, 8])
    c.move_to(x0, top)
    c.line_to(x1, top)
    c.stroke()
    c.set_dash([])
    if t > 2.0:
        a = _e((t - 2.0) / 0.5)
        x = x0 + paso * 24
        c.set_source_rgba(*VERDE, a)
        c.move_to(x, top - 30)
        c.line_to(x - 26, top + 10)
        c.line_to(x + 26, top + 10)
        c.close_path()
        c.fill()
        _texto(c, "Breakout!", x + 10, top - 50, 30, VERDE)


def robot(c, w, h, p, t):
    cx, cy = w / 2, h / 2 + 30 + 8 * math.sin(t * 2)
    s = 0.7 + 0.3 * _e(t / 0.6)
    c.save()
    c.translate(cx, cy)
    c.scale(s, s)
    c.set_source_rgb(*GRIS)
    c.set_line_width(6)
    c.move_to(0, -150)
    c.line_to(0, -110)
    c.stroke()
    brillo = 0.5 + 0.5 * math.sin(t * 5)
    c.set_source_rgb(ORO[0], ORO[1] * (0.7 + 0.3 * brillo), ORO[2])
    c.arc(0, -160, 16, 0, 2 * math.pi)
    c.fill()
    _rrect(c, -150, -110, 300, 210, 40)
    c.set_source_rgb(0.16, 0.20, 0.28)
    c.fill_preserve()
    c.set_source_rgb(*ORO)
    c.set_line_width(5)
    c.stroke()
    parpadeo = 0.12 if (t % 3.0) > 2.85 else 1.0
    for ex in (-60, 60):
        c.save()
        c.translate(ex, -30)
        c.scale(1, parpadeo)
        c.arc(0, 0, 26, 0, 2 * math.pi)
        c.restore()
        c.set_source_rgb(0.4, 0.85, 1.0)
        c.fill()
    c.set_source_rgb(*BLANCO)
    c.set_line_width(5)
    c.arc(0, 30, 40, 0.2 * math.pi, 0.8 * math.pi)
    c.stroke()
    _rrect(c, -110, 110, 220, 70, 18)
    c.set_source_rgb(*OSCURO)
    c.fill()
    xs = np.linspace(-95, 95, 12)
    ys = 160 - np.array([0, 8, 4, 16, 10, 22, 18, 30, 26, 36, 32, 44])
    _linea_parcial(c, list(zip(xs, ys)), _e(t / 2.0), VERDE, 4)
    c.restore()


def oro(c, w, h, p, t):
    def barra(x, y, ww, hh):
        c.move_to(x + ww * 0.15, y)
        c.line_to(x + ww * 0.85, y)
        c.line_to(x + ww, y + hh)
        c.line_to(x, y + hh)
        c.close_path()
        g = cairo.LinearGradient(x, y, x, y + hh)
        g.add_color_stop_rgb(0, *ORO_C)
        g.add_color_stop_rgb(1, 0.78, 0.55, 0.10)
        c.set_source(g)
        c.fill()
    bw, bh = 170, 70
    base = h - 60
    pos = [(-1.5, 0), (-0.5, 0), (0.5, 0), (-1.0, 1), (0.0, 1), (-0.5, 2)]
    for k, (i, fila) in enumerate(pos):
        a = _e((t - k * 0.2) / 0.4)
        if a <= 0:
            continue
        y = base - (fila + 1) * bh - (1 - a) * 120
        barra(w / 2 + i * bw + 4, y, bw - 8, bh - 6)
    # destello
    x = (t * 260) % (w + 300) - 150
    g = cairo.LinearGradient(x - 60, 0, x + 60, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.5, 1, 1, 1, 0.35)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g)
    c.set_operator(cairo.OPERATOR_ATOP)  # el brillo solo cae sobre las barras
    c.rectangle(0, base - 3 * bh - 10, w, 3 * bh + 10)
    c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    _texto(c, "XAU/USD", w / 2, 60, 40, ORO)


def escudo(c, w, h, p, t):
    cx, cy = w / 2, h / 2 + 20
    for k in range(3):
        r = ((t * 70 + k * 60) % 180) + 60
        c.set_source_rgba(*VERDE, max(0, 0.5 - r / 360))
        c.set_line_width(4)
        c.arc(cx, cy, r, 0, 2 * math.pi)
        c.stroke()
    s = 0.6 + 0.4 * _e(t / 0.5)
    c.save()
    c.translate(cx, cy)
    c.scale(s, s)
    c.move_to(0, -130)
    c.curve_to(70, -100, 110, -100, 115, -90)
    c.curve_to(115, 20, 70, 100, 0, 140)
    c.curve_to(-70, 100, -115, 20, -115, -90)
    c.curve_to(-110, -100, -70, -100, 0, -130)
    c.close_path()
    g = cairo.LinearGradient(0, -130, 0, 140)
    g.add_color_stop_rgb(0, 0.22, 0.85, 0.52)
    g.add_color_stop_rgb(1, 0.08, 0.50, 0.28)
    c.set_source(g)
    c.fill()
    _linea_parcial(c, [(-50, 0), (-12, 40), (55, -40)], _e((t - 0.4) / 0.6), BLANCO, 16)
    c.restore()
    _texto(c, L("Stop loss = protección", "Stop loss = protection"), w / 2, h - 18, 28, VERDE)


def lupa(c, w, h, p, t):
    _panel(c, w, h, p)
    datos = _velas_datos(26, 5)
    _dibujar_velas(c, 40, 60, w - 40, h - 40, datos, 26)
    x = 140 + (w - 280) * (0.5 + 0.5 * math.sin(t * 0.9))
    y = h / 2 + 20 * math.sin(t * 1.7)
    c.set_source_rgba(1, 1, 1, 0.10)
    c.arc(x, y, 80, 0, 2 * math.pi)
    c.fill()
    c.set_source_rgb(*ORO)
    c.set_line_width(10)
    c.arc(x, y, 80, 0, 2 * math.pi)
    c.stroke()
    c.set_line_width(18)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x + 58, y + 58)
    c.line_to(x + 120, y + 120)
    c.stroke()


def reloj(c, w, h, p, t):
    cx, cy, r = w / 2, h / 2 + 10, min(w, h) * 0.36
    c.set_source_rgb(0.16, 0.20, 0.28)
    c.arc(cx, cy, r, 0, 2 * math.pi)
    c.fill_preserve()
    c.set_source_rgb(*ORO)
    c.set_line_width(8)
    c.stroke()
    for i in range(12):
        a = i / 12 * 2 * math.pi
        c.set_line_width(5 if i % 3 == 0 else 2)
        c.move_to(cx + math.cos(a) * r * 0.82, cy + math.sin(a) * r * 0.82)
        c.line_to(cx + math.cos(a) * r * 0.94, cy + math.sin(a) * r * 0.94)
        c.stroke()
    for vel, largo, ancho, col in ((0.25, 0.5, 9, BLANCO), (2.0, 0.75, 5, ORO_C)):
        a = t * vel - math.pi / 2
        c.set_source_rgb(*col)
        c.set_line_width(ancho)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(cx, cy)
        c.line_to(cx + math.cos(a) * r * largo, cy + math.sin(a) * r * largo)
        c.stroke()
    c.set_source_rgb(*ORO)
    c.arc(cx, cy, 12, 0, 2 * math.pi)
    c.fill()


def balanza(c, w, h, p, t):
    cx, top = w / 2, 90
    ang = 0.18 * math.sin(t * 1.4)
    c.set_source_rgb(*GRIS)
    c.set_line_width(8)
    c.move_to(cx, top)
    c.line_to(cx, h - 50)
    c.stroke()
    c.move_to(cx - 90, h - 45)
    c.line_to(cx + 90, h - 45)
    c.stroke()
    largo = 230
    xa, ya = cx - math.cos(ang) * largo, top + math.sin(ang) * largo
    xb, yb = cx + math.cos(ang) * largo, top - math.sin(ang) * largo
    c.set_source_rgb(*ORO)
    c.move_to(xa, ya)
    c.line_to(xb, yb)
    c.stroke()
    for x, y, col, txt in ((xa, ya, VERDE, L("Ganancia", "Profit")), (xb, yb, ROJO, L("Riesgo", "Risk"))):
        c.set_source_rgb(*GRIS)
        c.set_line_width(3)
        c.move_to(x, y)
        c.line_to(x - 60, y + 110)
        c.move_to(x, y)
        c.line_to(x + 60, y + 110)
        c.stroke()
        c.set_source_rgb(*col)
        c.arc(x, y + 110, 70, 0, math.pi)
        c.fill()
        _texto(c, txt, x, y + 222, 28, col)
    c.set_source_rgb(*ORO)
    c.arc(cx, top, 14, 0, 2 * math.pi)
    c.fill()


def telefono(c, w, h, p, t):
    cx, cy = w / 2, h / 2 + 10
    pw, ph = 190, 330
    _rrect(c, cx - pw / 2, cy - ph / 2, pw, ph, 30)
    c.set_source_rgb(0.16, 0.20, 0.28)
    c.fill_preserve()
    c.set_source_rgb(*GRIS)
    c.set_line_width(5)
    c.stroke()
    _rrect(c, cx - pw / 2 + 14, cy - ph / 2 + 40, pw - 28, ph - 80, 12)
    c.set_source_rgb(*OSCURO)
    c.fill()
    xs = np.linspace(cx - 70, cx + 70, 10)
    ys = cy + 70 - np.array([0, 15, 8, 30, 22, 48, 40, 70, 60, 92])
    _linea_parcial(c, list(zip(xs, ys)), _e(t / 2.0), VERDE, 5)
    _rrect(c, cx - 60, cy + 95, 120, 40, 20)
    c.set_source_rgb(*ORO)
    c.fill()
    _texto(c, L("COPIAR", "COPY"), cx, cy + 124, 22, OSCURO)
    for lado in (-1, 1):
        k = (t * 0.8 + (0.5 if lado > 0 else 0)) % 1.0
        x = cx + lado * (pw / 2 + 40 + k * 110)
        c.set_source_rgba(*ORO, 1 - k)
        c.move_to(x, cy - 20)
        c.line_to(x - lado * 30, cy - 45)
        c.line_to(x - lado * 30, cy + 5)
        c.close_path()
        c.fill()


def interes_compuesto(c, w, h, p, t):
    _panel(c, w, h, p)
    n = 12
    x0, x1, base = 60, w - 50, h - 50
    vals = 1.12 ** np.arange(n)
    vals = vals / vals.max() * (h - 150)
    paso = (x1 - x0) / n
    for i, v in enumerate(vals):
        a = _e((t - i * 0.15) / 0.5)
        if a <= 0:
            continue
        g = cairo.LinearGradient(0, base - v, 0, base)
        g.add_color_stop_rgb(0, *ORO_C)
        g.add_color_stop_rgb(1, 0.70, 0.50, 0.10)
        c.set_source(g)
        c.rectangle(x0 + i * paso + 5, base - v * a, paso - 10, v * a)
        c.fill()
    _texto(c, L("Interés compuesto", "Compound interest"), w / 2, 50, 30, BLANCO)


def drawdown(c, w, h, p, t):
    _panel(c, w, h, p)
    v = np.array([0, 2, 3, 5, 4, 7, 9, 10, 8, 6, 5, 6, 8, 11, 12, 14], float)
    x0, x1, y0, y1 = 50, w - 50, 80, h - 50
    xs = np.linspace(x0, x1, len(v))
    ys = y1 - (v - v.min()) / (v.max() - v.min()) * (y1 - y0)
    k = _e(t / 2.6)
    _linea_parcial(c, list(zip(xs, ys)), k, ORO, 6)
    if k > 0.7:
        a = _e((k - 0.7) / 0.3)
        c.set_source_rgba(*ROJO, a)
        c.set_line_width(4)
        c.move_to(xs[7], ys[7])
        c.line_to(xs[7], ys[10])
        c.stroke()
        _texto(c, "Drawdown", xs[7] + 80, ys[10] + 40, 28, ROJO)


# ---------- dibujos nuevos (temas que antes no tenían dibujo propio) ----------
def billetera(c, w, h, p, t):
    """Dinero: billetera con monedas que entran (depositar, retirar, dólares)."""
    cx, cy = w / 2, h / 2 + 40
    for k in range(4):
        f = ((t * 0.7 + k * 0.25) % 1.0)
        y = cy - 230 + f * 170
        c.set_source_rgba(*ORO, 1 - f * 0.6)
        c.arc(cx - 60 + k * 40, y, 26, 0, 2 * math.pi)
        c.fill()
        _texto(c, "$", cx - 60 + k * 40, y + 10, 28, OSCURO)
    _rrect(c, cx - 190, cy - 70, 380, 200, 28)
    g = cairo.LinearGradient(0, cy - 70, 0, cy + 130)
    g.add_color_stop_rgb(0, 0.20, 0.55, 0.38)
    g.add_color_stop_rgb(1, 0.08, 0.32, 0.20)
    c.set_source(g)
    c.fill()
    _rrect(c, cx + 70, cy - 5, 140, 70, 18)
    c.set_source_rgb(0.10, 0.25, 0.16)
    c.fill()
    c.set_source_rgb(*ORO)
    c.arc(cx + 120, cy + 30, 14, 0, 2 * math.pi)
    c.fill()
    _texto(c, L("Tu dinero, en tu cuenta", "Your money, in your account"), w / 2, h - 18, 28, VERDE)


def comentarios(c, w, h, p, t):
    """Burbujas de chat que aparecen (dudas, comentarios, preguntas)."""
    burbujas = [(w * 0.30, h * 0.30, 300, 90, VERDE, "?"), (w * 0.66, h * 0.52, 280, 90, ORO, "..."),
                (w * 0.36, h * 0.74, 320, 90, (0.35, 0.55, 0.95), "?")]
    for i, (x, y, bw, bh, col, s) in enumerate(burbujas):
        a = _e((t - i * 0.5) / 0.4)
        if a <= 0:
            continue
        c.save()
        c.translate(x, y)
        c.scale(a, a)
        _rrect(c, -bw / 2, -bh / 2, bw, bh, 40)
        c.set_source_rgba(*col, 0.9)
        c.fill()
        c.move_to(-bw / 2 + 40, bh / 2 - 4)
        c.line_to(-bw / 2 + 20, bh / 2 + 30)
        c.line_to(-bw / 2 + 80, bh / 2 - 4)
        c.close_path()
        c.fill()
        _texto(c, s, 0, 16, 48, OSCURO)
        c.restore()


def emociones(c, w, h, p, t):
    """Pulso: línea agitada en rojo (miedo, ambición) que se calma en verde (disciplina)."""
    _panel(c, w, h, p)
    x0, x1, cy = 50, w - 50, h / 2
    n = 90
    xs = np.linspace(x0, x1, n)
    pts = []
    for i, x in enumerate(xs):
        f = i / n
        amp = 120 * (1 - f) ** 1.5 + 6
        pts.append((x, cy + amp * math.sin(i * 1.3 + t * 6) * (1 if i % 2 else -0.6)))
    k = _e(t / 2.2)
    mitad = int(n * 0.55)
    _linea_parcial(c, pts[:mitad + 1], min(1, k / 0.55), ROJO, 6)
    if k > 0.55:
        _linea_parcial(c, pts[mitad:], (k - 0.55) / 0.45, VERDE, 6)
    _texto(c, L("Miedo · Ambición", "Fear · Greed"), w * 0.28, 60, 28, ROJO)
    if k > 0.6:
        _texto(c, L("Disciplina", "Discipline"), w * 0.75, 60, 30, VERDE)


def alerta(c, w, h, p, t):
    """Señal de advertencia que late (estafas, errores, cuidado)."""
    cx, cy = w / 2, h / 2 + 10
    for k in range(3):
        r = ((t * 80 + k * 70) % 210) + 80
        c.set_source_rgba(*ROJO, max(0, 0.45 - r / 470))
        c.set_line_width(5)
        c.arc(cx, cy, r, 0, 2 * math.pi)
        c.stroke()
    s = (0.6 + 0.4 * _e(t / 0.5)) * (1 + 0.04 * math.sin(t * 6))
    c.save()
    c.translate(cx, cy)
    c.scale(s, s)
    c.move_to(0, -150)
    c.line_to(150, 115)
    c.line_to(-150, 115)
    c.close_path()
    c.set_source_rgb(*ORO)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_width(24)
    c.stroke_preserve()
    c.fill()
    _rrect(c, -14, -70, 28, 110, 12)
    c.set_source_rgb(*OSCURO)
    c.fill()
    c.arc(0, 78, 16, 0, 2 * math.pi)
    c.fill()
    c.restore()
    _texto(c, L("¡Cuidado!", "Watch out!"), w / 2, h - 18, 30, ROJO)


def martingala(c, w, h, p, t):
    """Lotes que se duplican tras cada pérdida hasta reventar."""
    _panel(c, w, h, p)
    lotes = [0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28]
    x0, x1, base = 60, w - 50, h - 60
    paso = (x1 - x0) / len(lotes)
    for i, l in enumerate(lotes):
        a = _e((t - i * 0.3) / 0.35)
        if a <= 0:
            continue
        v = (h - 170) * (i + 1) / len(lotes) * (1.0 if i < 7 else 1.0)
        v = (h - 170) * (2 ** i) / 2 ** 7
        col = ROJO if i >= 5 else ORO
        c.set_source_rgb(*col)
        c.rectangle(x0 + i * paso + 6, base - max(6, v) * a, paso - 12, max(6, v) * a)
        c.fill()
        _texto(c, f"{l:g}", x0 + i * paso + paso / 2, base + 34, 20, GRIS)
    _texto(c, L("x2 después de cada pérdida", "x2 after every loss"), w / 2, 50, 28, ROJO)


def checklist(c, w, h, p, t):
    """Lista que se va marcando (pasos, resumen, requisitos)."""
    _panel(c, w, h, p)
    n = 4
    y0 = 70
    paso = (h - 120) / n
    for i in range(n):
        y = y0 + i * paso + paso / 2
        a = _e((t - i * 0.55) / 0.4)
        _rrect(c, 70, y - 30, 60, 60, 12)
        c.set_source_rgb(*BORDE)
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.18)
        _rrect(c, 160, y - 12, (w - 260) * (0.95 - 0.15 * (i % 2)), 24, 12)
        c.fill()
        if a > 0:
            _linea_parcial(c, [(82, y), (97, y + 16), (122, y - 18)], a, VERDE, 9)


def compra_venta(c, w, h, p, t):
    """Flechas de comprar (sube) y vender (baja)."""
    for lado, col, txt, sgn in ((-1, VERDE, L("COMPRA", "BUY"), -1), (1, ROJO, L("VENTA", "SELL"), 1)):
        cx = w / 2 + lado * w * 0.22
        off = 18 * math.sin(t * 2.5 + (0 if lado < 0 else math.pi))
        a = _e(t / 0.5)
        c.save()
        c.translate(cx, h / 2 + off)
        c.scale(a, a * sgn * -1)
        c.move_to(0, -150)
        c.line_to(110, -20)
        c.line_to(40, -20)
        c.line_to(40, 120)
        c.line_to(-40, 120)
        c.line_to(-40, -20)
        c.line_to(-110, -20)
        c.close_path()
        c.set_source_rgb(*col)
        c.fill()
        c.restore()
        _texto(c, txt, cx, h - 14, 30, col)


def broker(c, w, h, p, t):
    """Edificio de un broker regulado con sello de verificado."""
    cx, base = w / 2, h - 50
    a = _e(t / 0.6)
    c.set_source_rgb(0.20, 0.25, 0.34)
    c.move_to(cx - 230, base - 260 * a)
    c.line_to(cx, base - 360 * a)
    c.line_to(cx + 230, base - 260 * a)
    c.close_path()
    c.fill()
    for i in range(5):
        x = cx - 190 + i * 95
        c.rectangle(x - 18, base - 250 * a, 36, 220 * a)
        c.fill()
    c.rectangle(cx - 240, base - 30, 480, 30)
    c.fill()
    b = _e((t - 0.8) / 0.4)
    if b > 0:
        c.set_source_rgb(*VERDE)
        c.arc(cx + 190, base - 300, 55 * b, 0, 2 * math.pi)
        c.fill()
        _linea_parcial(c, [(cx + 165, base - 300), (cx + 183, base - 280), (cx + 215, base - 320)], b, BLANCO, 10)
    _texto(c, "BROKER", cx, base - 280 * a + 6, 30, ORO)


DIBUJOS = {
    "velas_media": velas_media, "rsi": rsi, "macd": macd, "bollinger": bollinger,
    "soporte": soporte_resistencia, "breakout": breakout, "robot": robot, "oro": oro, "escudo": escudo,
    "lupa": lupa, "reloj": reloj, "balanza": balanza, "telefono": telefono, "compuesto": interes_compuesto,
    "drawdown": drawdown, "billetera": billetera, "comentarios": comentarios, "emociones": emociones,
    "alerta": alerta, "martingala": martingala, "checklist": checklist, "compra_venta": compra_venta,
    "broker": broker,
}

# Palabras clave (raíces: coinciden al inicio de una palabra). El orden es la prioridad en caso de empate.
PALABRAS = [
    ("martingala", ["martingal", "lote", "lot", "duplic", "dobla", "double", "doubling", "multiplic"]),
    ("rsi", ["rsi", "sobrecompra", "sobreventa", "overbought", "oversold"]),
    ("macd", ["macd", "momentum", "impulso"]),
    ("bollinger", ["bollinger", "volatil"]),
    ("breakout", ["breakout", "rompe", "rompi", "ruptura", "break"]),
    ("soporte", ["soporte", "resistencia", "support", "resistance", "rebota", "bounce", "rango", "range"]),
    ("alerta", ["estafa", "scam", "fraud", "cuidado", "careful", "señal de alerta", "red flag", "peligr", "danger",
                "error", "mistake", "advert", "warning", "promet", "promis", "garantiz", "guarante"]),
    ("emociones", ["emoci", "emotion", "miedo", "fear", "ambici", "greed", "nervi", "nervous", "ansie", "anxi",
                   "calma", "calm", "disciplin", "venganza", "revenge", "impulsiv", "frustr", "cansa", "tired",
                   "duda,", "paciencia", "patience", "psicolog", "psycholog"]),
    ("escudo", ["stop loss", "stop", "protege", "protect", "riesgo", "risk", "seguro", "safe"]),
    ("drawdown", ["drawdown", "caída", "caida", "drop", "pérdida", "perdida", "loss", "losses", "pierde", "lose",
                  "rojo", "red", "baja", "bajar"]),
    ("compra_venta", ["compra", "comprar", "buy", "vend", "sell", "corto", "en corto", "going short", "cfd"]),
    ("broker", ["broker", "regulad", "regulat", "plataforma", "platform", "licencia", "license"]),
    ("billetera", ["dinero", "money", "deposit", "retir", "withdraw", "dólar", "dolar", "dollar", "monto", "amount",
                   "capital", "fondos", "funds", "pagar", "pay", "invert", "invest", "$"]),
    ("compuesto", ["compuesto", "compound", "crece", "crecimiento", "grow", "interés", "interest"]),
    ("balanza", ["ganancia", "profit", "comisión", "comision", "fee", "vs", "beneficio", "reward", "compar"]),
    ("checklist", ["paso", "step", "resumen", "summary", "lista", "checklist", "requisit", "requirement",
                   "documento", "document", "primero", "segundo", "tercer"]),
    ("comentarios", ["comentario", "comment", "pregunta", "question", "duda", "doubt", "escríbe", "escribe"]),
    ("reloj", ["horario", "hora", "horas", "hour", "time", "tiempo", "días", "dias", "days", "semana", "week",
               "mes", "meses", "month", "año", "year", "milisegundo", "millisecond", "duerme", "sleep", "24"]),
    ("oro", ["oro", "gold", "xau", "onza", "ounce"]),
    ("robot", ["bot", "algoritm", "automát", "automat", "regla", "rule", "código", "code", "programa", "program", "servidor", "server", "vps", "computadora", "computer", "nube", "cloud"]),
    ("telefono", ["copia", "copiar", "copy", "app", "tu cuenta", "su cuenta", "una cuenta", "la cuenta", "mi cuenta", "cuenta en", "account", "axi", "celular", "phone"]),
    ("lupa", ["revisa", "check", "mira", "look", "myfxbook", "verific", "analiz", "analy", "backtest", "historial",
              "history", "estadístic", "statistic"]),
    ("velas_media", ["vela", "candle", "media móvil", "moving average", "tendencia", "trend", "gráfico", "grafico",
                     "chart", "precio", "price"]),
]
# Palabras muy comunes (días, meses...) cuentan la mitad para no tapar el tema principal
PESO = {"reloj": 0.5}
ROTACION = ["velas_media", "robot", "oro", "rsi", "lupa", "macd", "escudo", "bollinger", "balanza", "reloj"]


def _puntos(texto):
    """Puntaje de cada dibujo según cuántas palabras clave de la escena coinciden (al inicio de palabra)."""
    import re
    t = " " + re.sub(r"\s+", " ", texto.lower()) + " "
    pts = {}
    for orden, (n, pals) in enumerate(PALABRAS):
        k = 0
        for pal in pals:
            if pal == "$":
                k += t.count("$") > 0
            else:
                k += len(re.findall(r"(?<![a-záéíóúñü0-9])" + re.escape(pal), t))
        if k:
            pts[n] = (k * PESO.get(n, 1.0), -orden)
    return pts


def elegir(texto, k=0, usados=None):
    """Elige el dibujo que corresponde a lo que se narra. Si nada coincide devuelve None
    (la escena queda sin dibujo y se ve la línea de precio). Evita repetir el dibujo de la escena anterior
    y no usa el mismo más de 3 veces en un video, salvo que sea el único que corresponde."""
    usados = usados or []
    t0 = texto.lower().lstrip()
    if t0.startswith(("en resumen", "resumen", "quick recap", "in short", "recap")):
        return "checklist"  # escena de repaso: lista que se marca
    pts = _puntos(texto)
    if not pts:
        return None
    orden = sorted(pts, key=lambda n: pts[n], reverse=True)
    for n in orden:
        if (not usados or usados[-1] != n) and usados.count(n) < 3:
            return n
    return None


def render(nombre, w, h, t, lang="es"):
    """Devuelve (rgb uint8 premultiplicado, alfa float32) del dibujo en el segundo t."""
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(sup)
    DIBUJOS[nombre](c, w, h, _e(t / 0.5), t)
    sup.flush()
    a = np.frombuffer(sup.get_data(), np.uint8).reshape(h, sup.get_stride() // 4, 4)[:, :w]
    return np.ascontiguousarray(a[:, :, 2::-1]), a[:, :, 3].astype(np.float32) / 255.0
