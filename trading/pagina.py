"""Actualiza los resultados y la curva de la guía de copia (docs/copia y docs/copy) con los datos de Myfxbook.

Uso: python trading/pagina.py   (necesita MYFXBOOK_EMAIL, MYFXBOOK_PASSWORD y MYFXBOOK_CUENTA)
Solo muestra datos reales de la cuenta. Usa lo último que tenga Myfxbook aunque lleve días sin sincronizar;
la fecha que se muestra es la del último dato de la curva. Si Myfxbook no responde, no toca la página.
"""
import datetime as dt
import math
import re
import sys
from pathlib import Path

import cairocffi as cairo

sys.path.insert(0, str(Path(__file__).parent))
import stats as st  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent / "docs"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _pct(v, signo=True, lang="es"):
    s = f"{v:+.2f}%" if signo else f"{abs(v):.2f}%"
    return s.replace(".", ",") if lang == "es" else s


def _fecha(d, lang):
    d = dt.date.fromisoformat(d)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}" if lang == "es" else f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def _mes_anio(d, lang):
    d = dt.date.fromisoformat(d)
    return f"{MESES[d.month - 1]} {d.year}" if lang == "es" else f"{MONTHS[d.month - 1]} {d.year}"


def _bloque(s, lang):
    es = lang == "es"
    mes = st.mes_en_curso(s)
    m = int(s["fecha"][5:7]) - 1
    cierres = s.get("cierres") or []
    gan = sum(1 for _, p in cierres if p > 0)
    filas = [
        ("Ganancia desde el inicio" if es else "Gain since start", _pct(s["total"], lang=lang), "g" if s["total"] >= 0 else "r"),
    ]
    if mes is not None:
        filas.append((f"En lo que va de {MESES[m]}" if es else f"{MONTHS[m]} so far", _pct(mes, lang=lang),
                      "g" if mes >= 0 else "r"))
    filas += [
        ("Últimos 7 días" if es else "Last 7 days", _pct(s["semana"], lang=lang), "g" if s["semana"] >= 0 else "r"),
        ("Drawdown máximo" if es else "Max drawdown", _pct(s["dd"], False, lang), "r"),
    ]
    # (número de operaciones y % ganadoras no se muestran: el historial de la API de Myfxbook puede venir incompleto)
    if len(filas) % 2:  # la cuadrícula es de 2 columnas
        filas.append(("Mercado" if es else "Market", "Oro (XAUUSD)" if es else "Gold (XAUUSD)", ""))
    al = s["curva"][-1][0] if s.get("curva") else s["fecha"]  # fecha del último dato real
    intro = (f"Datos de la cuenta real en Myfxbook al {_fecha(al, lang)} (inicio: {_mes_anio(s['inicio'], lang)}). "
             "Se actualiza todos los días." if es else
             f"Live account data from Myfxbook as of {_fecha(al, lang)} (started {_mes_anio(s['inicio'], lang)}). "
             "Updated daily.")
    celdas = "\n".join(f'    <div><div class="k">{k}</div><div class="v{" " + c if c else ""}">{v}</div></div>'
                       for k, v, c in filas)
    return f'  <p class="small" style="margin-top:0">{intro}</p>\n  <div class="grid">\n{celdas}\n  </div>\n</div>'


def curva(s, salida):
    W, H = 1185, 630
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(sup)
    c.set_source_rgb(0.05, 0.07, 0.11)
    c.paint()
    pts = [(dt.date.fromisoformat(d), v) for d, v in s["curva"]]
    x0, x1, y0, y1 = 90, W - 40, 40, H - 70
    t0, t1 = pts[0][0], pts[-1][0]
    lo, hi = min(0, min(v for _, v in pts)), max(v for _, v in pts)
    paso = 10 if hi - lo > 30 else 5
    lo, hi = math.floor(lo / paso) * paso, math.ceil(hi / paso) * paso
    X = lambda d: x0 + (d - t0).days / max(1, (t1 - t0).days) * (x1 - x0)  # noqa: E731
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)  # noqa: E731
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(18)
    for v in range(int(lo), int(hi) + 1, paso):
        c.set_source_rgba(1, 1, 1, 0.08)
        c.set_line_width(1)
        c.move_to(x0, Y(v))
        c.line_to(x1, Y(v))
        c.stroke()
        c.set_source_rgb(0.6, 0.64, 0.7)
        c.move_to(20, Y(v) + 6)
        c.show_text(f"{v}%")
    d = t0.replace(day=1)
    while d <= t1:
        if d >= t0:
            c.move_to(X(d) - 18, H - 35)
            c.show_text(MESES[d.month - 1][:3].capitalize())
        d = (d + dt.timedelta(days=32)).replace(day=1)
    c.move_to(X(pts[0][0]), Y(lo))
    for p, v in pts:
        c.line_to(X(p), Y(v))
    c.line_to(X(pts[-1][0]), Y(lo))
    c.close_path()
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 0.96, 0.77, 0.26, 0.35)
    g.add_color_stop_rgba(1, 0.96, 0.77, 0.26, 0.0)
    c.set_source(g)
    c.fill()
    c.set_source_rgb(0.96, 0.77, 0.26)
    c.set_line_width(4)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for i, (p, v) in enumerate(pts):
        (c.move_to if i == 0 else c.line_to)(X(p), Y(v))
    c.stroke()
    xe, ye = X(pts[-1][0]), Y(pts[-1][1])
    c.arc(xe, ye, 8, 0, 2 * math.pi)
    c.fill()
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(24)
    txt = f"{pts[-1][1]:+.2f}%"
    ancho = c.text_extents(txt)[2]
    c.move_to(min(xe - ancho / 2, W - ancho - 10), max(30, ye - 20))
    c.show_text(txt)
    sup.write_to_png(str(salida))


def actualizar(s):
    for carpeta, lang, h2 in (("copia", "es", "Resultados verificados"), ("copy", "en", "Verified results")):
        p = DOCS / carpeta / "index.html"
        html = p.read_text(encoding="utf-8")
        nuevo, n = re.subn(rf'(<h2>{h2}</h2>\n).*?\n  </div>\n</div>', lambda m: m.group(1) + _bloque(s, lang),
                           html, count=1, flags=re.S)
        if not n:
            raise RuntimeError(f"no encontré el bloque de resultados en {p}")
        hasta = _mes_anio(s["fecha"], lang)
        desde = _mes_anio(s["inicio"], lang)
        nuevo = re.sub(r'(<img class="curva"[^>]*alt=")[^"]*(")',
                       lambda m: m.group(1) + (f"Curva de ganancia de la cuenta, {desde} a {hasta}" if lang == "es"
                                               else f"Account growth curve, {desde} to {hasta}") + m.group(2), nuevo)
        p.write_text(nuevo, encoding="utf-8")
    if s.get("curva") and len(s["curva"]) > 5:
        curva(s, DOCS / "copia" / "curva.png")


if __name__ == "__main__":
    datos = st.desde_myfxbook(permitir_viejo=True)  # solo datos reales de Myfxbook
    actualizar(datos)
    print(f"Guía actualizada con datos al {datos['fecha']}: {datos['total']:+.2f}%")
