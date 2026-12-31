"""Clase semanal (video largo para YouTube): junta las 7 lecciones de la semana en un solo video de ~7-9 min.

Sirve para sumar horas de reproducción (requisito para monetizar en YouTube) y para quien quiere aprender todo seguido.
Se sube solo a YouTube como video normal (más de 3 minutos, no es Short), con capítulos en la descripción.
"""
import datetime as dt
import json
from pathlib import Path

import contenido
import animar
import ilustraciones
import render
import telegram
from lecciones import PREGUNTA, ampliar
from render import Aviso, NOMBRE
from animar import AnimTexto as Texto, AnimTitulo as Titulo

AQUI = Path(__file__).parent


def _mmss(seg):
    seg = int(seg)
    return f"{seg // 60:02d}:{seg % 60:02d}"


def escenas_clase(indices, lang):
    from graficos import Grafico
    if lang == "en":
        import contenido_en as C
        datos = lambda i: C.EN[contenido.TEMAS[contenido.indice_tema(i)][0]]  # noqa: E731
    else:
        datos = lambda i: contenido.TEMAS[contenido.indice_tema(i)]  # noqa: E731
    titulos = [datos(i)[0] for i in indices]
    intro = render.T(
        f"Clase de la semana: {len(indices)} lecciones de trading, de cero, en un solo video. Guárdalo para verlo con calma.",
        f"This week's class: {len(indices)} trading lessons from zero, in one video. Save it to watch later.")
    esc = [Titulo(intro, titulo=render.T("Clase de la semana", "Weekly class"), sub=NOMBRE),
           Texto(render.T("Hoy vamos a ver: ", "Today we'll cover: ") + ", ".join(t.rstrip("?").lstrip("¿") for t in titulos) + ".",
                 cuerpo="\n".join(f"{n}. {t}" for n, t in enumerate(titulos, 1)))]
    capitulos = []
    usados = []
    for n, i in enumerate(indices, 1):
        es_titulo = contenido.TEMAS[contenido.indice_tema(i)][0]
        titulo, pasos = datos(i)[0], datos(i)[1]
        pasos, graf = ampliar(es_titulo, pasos, lang, contenido.GRAFICOS.get(es_titulo, {}))
        pasos = [p for p in pasos if p != PREGUNTA[lang]]
        capitulos.append((len(esc), f"{n}. {titulo}"))
        bloque = [Titulo(render.T(f"Lección {n}: {titulo}", f"Lesson {n}: {titulo}"), num=n,
                         titulo=titulo, sub=render.T(f"Lección {n} de {len(indices)}", f"Lesson {n} of {len(indices)}"))]
        for k, (v, t) in enumerate(pasos):
            if k in graf:
                bloque.append(Grafico(v, cuerpo=t, tipo=graf[k]))
            else:
                dib = ilustraciones.elegir(v + " " + t, len(usados), usados)
                if dib:
                    usados.append(dib)
                bloque.append(Texto(v, cuerpo=t, dibujo=dib) if dib else Texto(v, cuerpo=t))
        for j, e in enumerate(bloque):
            e.progreso = (n, len(indices), j / len(bloque), (j + 1) / len(bloque))
        esc += bloque
    capitulos.append((len(esc), render.T("Cierre", "Wrap-up")))
    esc.append(Texto(render.T(
        "Eso es todo por esta semana. Si te sirvió, suscríbete: cada día subo una lección nueva. "
        "Y si quieres ver cómo opera el bot en real, los resultados verificados están en el link de la descripción.",
        "That's it for this week. If it helped, subscribe: I post a new lesson every day. "
        "And if you want to see how the bot trades live, the verified results are in the description."),
        cuerpo=render.T("Suscríbete: una lección nueva cada día", "Subscribe: a new lesson every day")))
    esc.append(Aviso(render.T("Es de alto riesgo. Resultados pasados no garantizan resultados futuros.",
                              "It's high risk. Past performance does not guarantee future results.")))
    return esc, titulos, capitulos


def _descripcion(lang, titulos, caps):
    if lang == "es":
        titulo = f"Clase semanal de trading: {titulos[0].rstrip('?').lstrip('¿')} y {len(titulos) - 1} lecciones más"
        desc = ("📚 Clase semanal: las lecciones de la semana en un solo video, explicadas desde cero.\n\n"
                + "\n".join(caps) +
                "\n\n🤖 AT Algo Gold Breakout: bot de breakouts en oro (XAUUSD), sin rejilla ni martingala.\n"
                "📖 Guía para copiarla en Axi: https://lo-recomiendo.github.io/recommending/copia/\n"
                "📣 Telegram: https://t.me/ATAlgoTrading\n💬 Preguntas: @ATAlgoTradingbot\n\n"
                + telegram.darwinex("es") + "\n\n"
                "⚠️ Contenido educativo, no es asesoría financiera. El trading con CFDs apalancados conlleva un alto riesgo "
                "de pérdida. Resultados pasados no garantizan resultados futuros.")
    else:
        titulo = f"Weekly trading class: {titulos[0].rstrip('?')} + {len(titulos) - 1} more lessons"
        desc = ("📚 Weekly class: this week's lessons in one video, explained from zero.\n\n"
                + "\n".join(caps) +
                "\n\n🤖 AT Algo Gold Breakout: gold (XAUUSD) breakout bot, no grid, no martingale.\n"
                "📖 Copy guide: https://lo-recomiendo.github.io/recommending/copy/\n"
                "📣 Telegram: https://t.me/ATAlgoTrading\n💬 Questions: @ATAlgoTradingbot\n\n"
                + telegram.darwinex("en") + "\n\n"
                "⚠️ Educational content, not financial advice. Leveraged CFD trading carries a high risk of loss. "
                "Past performance does not guarantee future results.")
    return titulo[:100], desc[:4900]


def crear(lang="es"):
    est = json.loads((AQUI / "estado.json").read_text(encoding="utf-8"))
    fin = est["educativo"]
    indices = list(range(max(0, fin - 7), fin))
    otro = "en" if lang == "es" else "es"
    render.set_lang(otro)
    esc_o, titulos_o, capitulos_o = escenas_clase(indices, otro)
    render.set_lang(lang)
    esc, titulos, capitulos = escenas_clase(indices, lang)
    salida = AQUI.parent / "salida" / f"clase-{dt.date.today().isoformat()}-{lang}.mp4"
    salida.parent.mkdir(exist_ok=True)
    render.EFECTO = animar.efecto
    render.crear(esc, salida)
    render.EFECTO = None
    durs = render.crear.duraciones
    inicio = [sum(durs[:k]) for k in range(len(durs) + 1)]
    caps = [f"00:00 {render.T('Introducción', 'Intro')}"] + [f"{_mmss(inicio[k])} {nombre}" for k, nombre in capitulos]
    titulo, desc = _descripcion(lang, titulos, caps)
    # título y descripción en el otro idioma (YouTube los muestra según el idioma del espectador)
    loc = {}
    if len(capitulos_o) == len(capitulos):
        caps_o = [f"00:00 {'Intro' if otro == 'en' else 'Introducción'}"] + \
                 [f"{_mmss(inicio[k])} {nombre}" for (k, _), (_, nombre) in zip(capitulos, capitulos_o)]
        render.set_lang(otro)
        t_o, d_o = _descripcion(otro, titulos_o, caps_o)
        render.set_lang(lang)
        loc[otro] = {"title": t_o, "description": d_o}
    crear.extra = {"localizaciones": loc}
    return salida, titulo, desc


if __name__ == "__main__":
    import sys
    import youtube
    lang = sys.argv[1] if len(sys.argv) > 1 else "es"
    ruta, titulo, desc = crear(lang)
    print(f"✓ {ruta.name}: {titulo}\n{desc[:400]}")
    if youtube.activo() and "--sin-subir" not in sys.argv:
        res = youtube.subir(ruta, desc, lang, titulo=titulo, short=False, localizaciones=crear.extra["localizaciones"])
        print(res)
        url = res.split()[0]
        if telegram.activo():
            if lang == "en":
                msg = (f"🇬🇧 📚 New weekly class on YouTube: {titulo}\n▶️ {url}\n\n" + telegram.darwinex("en") +
                       "\n\n⚠️ Educational content, not financial advice. High risk of loss.")
            else:
                msg = (f"📚 Nueva clase semanal en YouTube: {titulo}\n▶️ {url}\n\n" + telegram.darwinex("es") +
                       "\n\n⚠️ Contenido educativo, no es asesoría financiera. Alto riesgo de pérdida.")
            if lang == "es":  # la clase en inglés ya no se sube aparte: mismo video, doblado por YouTube
                msg += (f"\n\n🇬🇧 📚 New weekly class on YouTube (English audio available): {crear.extra['localizaciones'].get('en', {}).get('title', titulo)}"
                        f"\n▶️ {url}\n\n" + telegram.darwinex("en"))
            try:
                telegram.enviar_mensaje(msg)
            except Exception as e:  # noqa: BLE001
                print("Telegram:", e)
