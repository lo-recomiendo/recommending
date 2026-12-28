"""Clase semanal (video largo para YouTube): junta las 7 lecciones de la semana en un solo video de ~7-9 min.

Sirve para sumar horas de reproducción (requisito para monetizar en YouTube) y para quien quiere aprender todo seguido.
Se sube solo a YouTube como video normal (más de 3 minutos, no es Short), con capítulos en la descripción.
"""
import datetime as dt
import json
from pathlib import Path

import contenido
import animar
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
    for n, i in enumerate(indices, 1):
        es_titulo = contenido.TEMAS[contenido.indice_tema(i)][0]
        titulo, pasos = datos(i)[0], datos(i)[1]
        pasos, graf = ampliar(es_titulo, pasos, lang, contenido.GRAFICOS.get(es_titulo, {}))
        pasos = [p for p in pasos if p != PREGUNTA[lang]]
        capitulos.append((len(esc), f"{n}. {titulo}"))
        bloque = [Titulo(render.T(f"Lección {n}: {titulo}", f"Lesson {n}: {titulo}"), num=n,
                         titulo=titulo, sub=render.T(f"Lección {n} de {len(indices)}", f"Lesson {n} of {len(indices)}"))]
        bloque += [Grafico(v, cuerpo=t, tipo=graf[k]) if k in graf else Texto(v, cuerpo=t) for k, (v, t) in enumerate(pasos)]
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


def _ts(seg):
    ms = int(round(seg * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _srt(voces, durs):
    """Subtítulos: cada escena se parte en trozos de ~10 palabras repartidos en su duración."""
    out, t, n = [], 0.0, 1
    for v, d in zip(voces, durs):
        pal = v.split()
        trozos = [" ".join(pal[k:k + 10]) for k in range(0, len(pal), 10)] or [""]
        total = sum(len(x) for x in trozos) or 1
        hablado = max(0.5, d - 0.45)
        tt = t
        for x in trozos:
            dd = hablado * len(x) / total
            if x:
                out.append(f"{n}\n{_ts(tt)} --> {_ts(tt + dd)}\n{x}\n")
                n += 1
            tt += dd
        t += d
    return "\n".join(out)


def _traducir_srt(srt, origen, destino):
    from deep_translator import GoogleTranslator
    tr = GoogleTranslator(source=origen, target=destino)
    bloques = srt.split("\n\n")
    textos = [b.split("\n", 2)[2] for b in bloques if b.count("\n") >= 2]
    trad = tr.translate_batch(textos)
    res, k = [], 0
    for b in bloques:
        if b.count("\n") >= 2:
            n, tiempo, _ = b.split("\n", 2)
            res.append(f"{n}\n{tiempo}\n{(trad[k] or textos[k]).strip()}")
            k += 1
    return "\n\n".join(res) + "\n"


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
    # versión en el otro idioma (mismo video): título, descripción y subtítulos
    subs = {lang: _srt([e.voz for e in esc], durs)}
    loc = {}
    if len(esc_o) == len(esc):
        caps_o = [f"00:00 {'Intro' if otro == 'en' else 'Introducción'}"] + \
                 [f"{_mmss(inicio[k])} {nombre}" for k, nombre in capitulos_o]
        render.set_lang(otro)
        t_o, d_o = _descripcion(otro, titulos_o, caps_o)
        render.set_lang(lang)
        loc[otro] = {"title": t_o, "description": d_o}
        subs[otro] = _srt([e.voz for e in esc_o], durs)
    try:
        subs["pt"] = _traducir_srt(subs["es"] if "es" in subs else subs[lang], "es" if "es" in subs else lang, "pt")
    except Exception as e:  # noqa: BLE001
        print("  ! sin subtítulos en portugués:", e)
    for k, txt in subs.items():
        (salida.parent / f"{salida.stem}.{k}.srt").write_text(txt, encoding="utf-8")
    crear.extra = {"localizaciones": loc, "subtitulos": subs}
    return salida, titulo, desc


NOMBRES = {"es": "Español", "en": "English", "pt": "Português"}


if __name__ == "__main__":
    import sys
    import youtube
    lang = sys.argv[1] if len(sys.argv) > 1 else "es"
    ruta, titulo, desc = crear(lang)
    print(f"✓ {ruta.name}: {titulo}\n{desc[:400]}\n  subtítulos: {list(crear.extra['subtitulos'])}")
    if youtube.activo() and "--sin-subir" not in sys.argv:
        res = youtube.subir(ruta, desc, lang, titulo=titulo, short=False, localizaciones=crear.extra["localizaciones"])
        print(res)
        url = res.split()[0]
        vid = url.rstrip("/").split("/")[-1]
        for k, txt in crear.extra["subtitulos"].items():
            try:
                youtube.subtitulos(vid, k, NOMBRES.get(k, k), txt)
            except Exception as e:  # noqa: BLE001
                print(f"  ! subtítulos {k}:", e)
        if telegram.activo():
            if lang == "en":
                msg = (f"🇬🇧 📚 New weekly class on YouTube: {titulo}\n▶️ {url}\n\n" + telegram.darwinex("en") +
                       "\n\n⚠️ Educational content, not financial advice. High risk of loss.")
            else:
                msg = (f"📚 Nueva clase semanal en YouTube: {titulo}\n▶️ {url}\n\n" + telegram.darwinex("es") +
                       "\n\n⚠️ Contenido educativo, no es asesoría financiera. Alto riesgo de pérdida.")
            try:
                telegram.enviar_mensaje(msg)
            except Exception as e:  # noqa: BLE001
                print("Telegram:", e)
