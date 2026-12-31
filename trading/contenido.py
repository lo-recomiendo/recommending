"""Guiones: reel semanal de resultados y reels educativos (sin promesas de ganancias)."""
import datetime as dt

from render import CTA, Aviso, Curva, Numero, Tarjetas, Texto, Titulo, NOMBRE, pct, pct_voz, VERDE, ROJO, BLANCO

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
TELEGRAM = ("📣 Resultados también en Telegram: t.me/ATAlgoTrading\n"
            "💬 ¿Preguntas? Escríbele a @ATAlgoTradingbot")
HASHTAGS = ("#copytrading #trading #oro #xauusd #forex #axi #tradingalgoritmico #bottrading #inversiones "
            "#tradingmexico #forexcolombia #tradingargentina #tradingchile #tradingperu #tradinglatam")
AVISO_TXT = ("⚠️ Alto riesgo: los CFDs con apalancamiento pueden hacerte perder dinero rápidamente. "
             "Resultados pasados no garantizan resultados futuros. No es asesoría financiera. "
             "Comisión de rendimiento: 20 % solo sobre ganancias. Copy trading con Axi no disponible para residentes de EE. UU.")


def _fecha_txt(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]}"


def semanal(s):
    sem, tot, dd = s["semana"], s["total"], s["dd"]
    sube = sem >= 0
    escenas = [
        Titulo(f"Resultados de la semana de {NOMBRE}.", titulo="Resultados de la semana",
               sub=f"al {_fecha_txt(s['fecha'])}"),
        Numero(f"Esta semana la cuenta {'subió' if sube else 'bajó'} {pct_voz(abs(sem))}.",
               etiqueta="Esta semana", valor=sem,
               sub="Últimos 7 días"),
    ]
    if not sube:  # semana negativa: ponerla en perspectiva, sin prometer nada
        escenas.append(Texto("Una semana mala no define el camino. Las pérdidas son parte de cualquier estrategia real, "
                             "y el riesgo de cada operación ya está fijado antes de entrar.",
                             titulo="Una semana mala no define el camino",
                             cuerpo="Las pérdidas son parte de cualquier estrategia real. El riesgo de cada operación "
                                    "ya está fijado antes de entrar."))
    import stats as _st
    mes = _st.mes_en_curso(s)
    nombre_mes = MESES[int(s["fecha"][5:7]) - 1]
    if mes is not None:
        escenas.append(Numero(f"En lo que va de {nombre_mes}, {'suma' if mes >= 0 else 'resta'} {pct_voz(abs(mes))}.",
                              etiqueta=f"En lo que va de {nombre_mes}", valor=mes, sub="Mes en curso"))
    if s.get("curva") and len(s["curva"]) > 5:
        escenas.append(Curva(f"Desde el inicio, el crecimiento es de {pct_voz(tot)}.",
                             etiqueta=f"Crecimiento desde el {_fecha_txt(s['inicio'])}",
                             valores=[v for _, v in s["curva"]]))
    else:
        escenas.append(Numero(f"Desde el inicio, el crecimiento es de {pct_voz(tot)}.",
                              etiqueta="Desde el inicio", valor=tot))
    items = [("Esta semana", pct(sem), VERDE if sem >= 0 else ROJO)]
    if mes is not None:
        items.append((f"En {nombre_mes}", pct(mes), VERDE if mes >= 0 else ROJO))
    items += [("Crecimiento total", pct(tot), VERDE if tot >= 0 else ROJO),
              ("Caída máxima (drawdown)", pct(dd, False), ROJO)]
    if s.get("mensual"):
        items.append(("Promedio mensual", pct(s["mensual"]), VERDE if s["mensual"] >= 0 else ROJO))
    if s.get("dias") and len(items) < 5:
        items.append(("Días operando", str(s["dias"]), BLANCO))
    escenas += [
        Tarjetas(f"La caída máxima ha sido de {pct_voz(dd)}. Así que sí, también hay semanas malas.",
                 items=items),
        CTA(f"Si quieres verla, búscala en Axi Copy Trading como {NOMBRE}. El link está en mi perfil."),
        Aviso("Recuerda: es de alto riesgo y los resultados pasados no garantizan los futuros."),
    ]
    caption = (f"📊 Semana al {_fecha_txt(s['fecha'])}: {pct(sem)}\n"
               + (f"🗓️ En lo que va de {nombre_mes}: {pct(mes)}\n" if mes is not None else "")
               + f"📈 Acumulado desde el inicio: {pct(tot)} · Caída máxima: {pct(dd, False)}\n"
               + ("📉 Una semana mala no define el camino: importan el riesgo controlado y los resultados de meses.\n"
                  if not sube else "")
               + f"🤖 {NOMBRE} — bot en oro (XAUUSD)\n"
               f"🔎 Datos de {s.get('fuente', 'Myfxbook')}\n\n"
               f"👉 Cómo copiarla en Axi: link en mi perfil\n{TELEGRAM}\n\n{AVISO_TXT}\n\n{HASHTAGS}")
    return escenas, caption


# Cada tema: (título, [(voz, texto en pantalla), ...], texto del caption)
TEMAS = [
    ("¿Qué es el copy trading?",
     [("El copy trading es copiar automáticamente las operaciones de otra cuenta.",
       "Copias automáticamente las operaciones de otra cuenta"),
      ("Cuando ella abre una operación, tu cuenta abre la misma, en proporción a tu dinero.",
       "Si ella abre una operación, tu cuenta abre la misma, a tu escala"),
      ("Tú sigues siendo el dueño de tu dinero y puedes dejar de copiar cuando quieras.",
       "Tu dinero sigue en tu cuenta. Dejas de copiar cuando quieras")],
     "El copy trading te deja copiar las operaciones de otra cuenta, en proporción a tu capital."),
    ("Cómo copiar en Axi",
     [("Primero abre tu cuenta en Axi y deposita.", "1. Abre tu cuenta en Axi y deposita"),
      ("Luego descarga la app Axi Copy Trading.", "2. Descarga la app Axi Copy Trading"),
      (f"Busca {NOMBRE}, elige cuánto quieres asignar y toca copiar.",
       f"3. Busca “{NOMBRE}”, elige el monto y toca Copiar")],
     "Tres pasos para copiar la cuenta desde la app de Axi."),
    ("¿Qué es el drawdown?",
     [("El drawdown es la caída más grande que ha tenido la cuenta desde un máximo.",
       "Es la caída más grande desde un máximo"),
      ("Te dice cuánto te habría tocado aguantar en la peor racha.",
       "Te dice cuánto habrías aguantado en la peor racha"),
      ("Antes de copiar a cualquiera, mira el drawdown, no solo la ganancia.",
       "Antes de copiar a alguien, mira el drawdown, no solo la ganancia")],
     "La ganancia es la mitad de la historia. El drawdown es la otra mitad."),
    ("¿Cuánto cobro?",
     [("Cobro una comisión de rendimiento del veinte por ciento.", "Comisión de rendimiento: 20 %"),
      ("Solo se cobra sobre las ganancias. Si la cuenta no gana, no cobro.",
       "Solo sobre ganancias. Si no gana, no cobro"),
      ("Axi la descuenta automáticamente; no me envías dinero a mí.",
       "Axi la descuenta sola. Nunca me envías dinero a mí")],
     "Comisión de rendimiento del 20 %, solo sobre ganancias, cobrada por Axi."),
    ("¿Por qué un bot?",
     [("La cuenta la opera un bot con reglas fijas, sin emociones.", "Un bot opera con reglas fijas, sin emociones"),
      ("No se cansa, no se asusta y no persigue pérdidas.", "No se cansa, no se asusta, no persigue pérdidas"),
      ("Pero un bot también pierde. Ninguna estrategia gana siempre.",
       "Pero también pierde. Ninguna estrategia gana siempre")],
     "Un bot quita las emociones, pero no quita el riesgo."),
    ("Riesgo primero",
     [("Empieza con un monto pequeño que puedas perder.", "Empieza con poco: lo que puedas perder"),
      ("Nunca copies con dinero que necesitas para vivir.", "Nunca uses dinero que necesitas para vivir"),
      ("Mira cómo se comporta unas semanas antes de subir el monto.", "Obsérvala unas semanas antes de subir el monto")],
     "La primera regla del copy trading: protege tu capital."),
    ("¿Por qué oro?",
     [("El bot opera solo oro contra dólar, XAUUSD.", "Opera solo oro contra dólar: XAUUSD"),
      ("El oro se mueve mucho cada día, y eso da oportunidades.", "El oro se mueve mucho cada día"),
      ("Pero esos movimientos grandes también pueden ir en tu contra.",
       "Esos movimientos grandes también pueden ir en tu contra")],
     "Oro: mucho movimiento, en las dos direcciones."),
    ("Los resultados son públicos",
     [("Cada domingo publico los resultados de la semana, buenos o malos.",
       "Cada domingo: resultados de la semana, buenos o malos"),
      ("Los números salen de Myfxbook, no de capturas editadas.", "Los números salen de Myfxbook"),
      ("Así puedes decidir con datos, no con promesas.", "Decide con datos, no con promesas")],
     "Resultados semanales, verificados, sin filtro."),
]


def indice_tema(i):
    """Después de la primera vuelta se salta la copia duplicada del índice 0."""
    return i if i < len(TEMAS) else 1 + (i - 1) % (len(TEMAS) - 1)


def educativo(indice):
    titulo, pasos, intro = TEMAS[indice_tema(indice)]
    escenas = [Titulo(titulo.replace("¿", "").replace("?", "") + ".", titulo=titulo, sub=NOMBRE)]
    from graficos import Grafico
    from lecciones import ampliar
    pasos, graf = ampliar(titulo, pasos, "es", GRAFICOS.get(titulo, {}))
    escenas += [Grafico(v, cuerpo=t, tipo=graf[k]) if k in graf else Texto(v, cuerpo=t)
                for k, (v, t) in enumerate(pasos)]
    siguiente = TEMAS[indice_tema(indice + 1)][0]
    from render import CTAEdu
    escenas += [CTAEdu(f"Mañana aprendes: {siguiente.replace('¿', '').replace('?', '')}. Y si quieres que el bot "
                       f"opere por ti, abre tu cuenta en Axi con el link de mi perfil.", siguiente=siguiente),
                Aviso("Es de alto riesgo. Resultados pasados no garantizan resultados futuros.")]
    caption = (f"📚 {titulo}\n\n{intro}\n\n🔜 Mañana: {siguiente}\n"
               f"Sígueme para aprender trading y copy trading desde cero.\n\n"
               f"🤖 ¿Quieres que el bot opere por ti? Abre tu cuenta en Axi y copia {NOMBRE}: link en mi perfil\n"
               f"{TELEGRAM}\n\n{AVISO_TXT}\n\n#aprendetrading #tradingparaprincipiantes {HASHTAGS}")
    return escenas, caption


# ---------- más temas educativos ----------
TEMAS += [
    ("¿Qué es el apalancamiento?",
     [("El apalancamiento te deja mover posiciones más grandes que tu dinero.",
       "Te deja mover posiciones más grandes que tu dinero"),
      ("Eso agranda las ganancias, pero también las pérdidas.", "Agranda las ganancias… y también las pérdidas"),
      ("Por eso el tamaño que eliges al copiar es tu principal control de riesgo.",
       "El monto que eliges al copiar es tu control de riesgo")],
     "El apalancamiento multiplica en las dos direcciones."),
    ("Cómo elegir a quién copiar",
     [("No mires solo la ganancia. Mira cuánto ha caído en su peor momento.",
       "No mires solo la ganancia: mira la peor caída"),
      ("Mira cuánto tiempo lleva operando y si sus resultados son verificados.",
       "¿Cuánto tiempo lleva? ¿Resultados verificados?"),
      ("Y desconfía de quien promete ganancias seguras.", "Desconfía de quien promete ganancias seguras")],
     "Tres cosas que reviso antes de copiar a cualquiera."),
    ("Las semanas malas también cuentan",
     [("Toda estrategia tiene semanas negativas. Esta también.", "Toda estrategia tiene semanas negativas"),
      ("Por eso publico todas las semanas, no solo las buenas.", "Por eso publico todas, no solo las buenas"),
      ("Si una caída te quitaría el sueño, estás copiando demasiado.",
       "Si una caída te quita el sueño, estás copiando demasiado")],
     "Transparencia en las buenas y en las malas."),
    ("¿Dónde está tu dinero?",
     [("Cuando copias, tu dinero queda en tu propia cuenta de Axi.", "Tu dinero queda en TU cuenta de Axi"),
      ("Yo no puedo retirarlo ni moverlo. Solo se copian las operaciones.",
       "Yo no puedo retirarlo ni moverlo"),
      ("Puedes dejar de copiar y retirar desde tu portal de Axi cuando quieras.",
       "Dejas de copiar y retiras cuando quieras")],
     "Copiar no es entregarle tu dinero a nadie."),
    ("Por qué no prometo ganancias",
     [("Nadie puede garantizar ganancias en trading. Nadie.", "Nadie puede garantizar ganancias en trading"),
      ("Lo que sí puedo hacer es mostrarte los resultados reales, cada semana.",
       "Lo que sí hago: mostrar resultados reales cada semana"),
      ("Tú decides con esos datos si te sirve o no.", "Tú decides con esos datos")],
     "Si alguien te promete ganancias seguras, aléjate."),
]


def mensual(s, desde, hasta):
    """Reporte del mes: desde = último día del mes anterior, hasta = último día del mes."""
    import stats as st
    mes = MESES[hasta.month - 1]
    g = st.ganancia_entre(s, desde, hasta)
    tot, dd = s["total"], s["dd"]
    escenas = [
        Titulo(f"Reporte de {mes} de {NOMBRE}.", titulo=f"Reporte de {mes}", sub=str(hasta.year)),
        Numero(f"En {mes} la cuenta {'subió' if g >= 0 else 'bajó'} {pct_voz(abs(g))}.",
               etiqueta=f"Resultado de {mes}", valor=g, sub="Datos de Myfxbook"),
    ]
    if s.get("curva") and len(s["curva"]) > 5:
        escenas.append(Curva(f"Desde el inicio, el crecimiento es de {pct_voz(tot)}.",
                             etiqueta=f"Crecimiento desde el {_fecha_txt(s['inicio'])}",
                             valores=[v for _, v in s["curva"]]))
    escenas += [
        Tarjetas(f"La caída máxima histórica es de {pct_voz(dd)}.",
                 items=[(f"Resultado de {mes}", pct(g), VERDE if g >= 0 else ROJO),
                        ("Crecimiento total", pct(tot), VERDE if tot >= 0 else ROJO),
                        ("Caída máxima (drawdown)", pct(dd, False), ROJO),
                        ("Promedio mensual", pct(s.get("mensual", 0)), BLANCO)]),
        CTA(f"Puedes copiarla en Axi Copy Trading como {NOMBRE}. Link en mi perfil."),
        Aviso("Recuerda: es de alto riesgo y los resultados pasados no garantizan los futuros."),
    ]
    caption = (f"🗓️ Reporte de {mes} {hasta.year}: {pct(g)}\n"
               f"📈 Desde el inicio: {pct(tot)} · Caída máxima: {pct(dd, False)}\n"
               f"🤖 {NOMBRE} — bot en oro (XAUUSD)\n🔎 Datos de Myfxbook\n\n"
               f"👉 Cómo copiarla en Axi: link en mi perfil\n{TELEGRAM}\n\n{AVISO_TXT}\n\n{HASHTAGS}")
    return escenas, caption


def diario(s, dia):
    """Texto corto para el canal de Telegram. Devuelve None si ese día no hubo operaciones."""
    import stats as st
    ops = [p for d, p in s.get("cierres", []) if d == dia.isoformat()]
    g = st.ganancia_entre(s, dia - dt.timedelta(days=1), dia)
    if not ops and abs(g) < 0.005:
        return None
    lunes = dia - dt.timedelta(days=dia.weekday())
    sem = st.ganancia_entre(s, lunes - dt.timedelta(days=1), dia)
    mes = st.ganancia_entre(s, dia.replace(day=1) - dt.timedelta(days=1), dia)
    gan = sum(1 for p in ops if p > 0)
    ops_txt = (f"{len(ops)} {'operación' if len(ops) == 1 else 'operaciones'}, "
               f"{gan} {'ganadora' if gan == 1 else 'ganadoras'}")
    return (f"📅 Resumen del {_fecha_txt(dia.isoformat())} — {NOMBRE}\n\n"
            f"{'🟢' if g >= 0 else '🔴'} Hoy: {pct(g)} ({ops_txt})\n"
            f"📆 Esta semana: {pct(sem)}\n🗓️ Este mes: {pct(mes)}\n"
            f"📈 Desde el inicio: {pct(s['total'])}\n\n"
            f"🔎 Datos de Myfxbook\n⚠️ Alto riesgo. Resultados pasados no garantizan resultados futuros. "
            f"No es asesoría financiera.\n💬 ¿Preguntas? @ATAlgoTradingbot")


BIENVENIDA = f"""👋 Bienvenido a AT Algo | Algorithmic Trading

Aquí publico los resultados reales de {NOMBRE}, una cuenta de copy trading en Axi operada por un bot en oro (XAUUSD).

📅 Qué vas a ver aquí:
• Resumen diario los días que el bot opera
• Resultados de la semana cada domingo
• Reporte de cada mes
• Videos cortos para entender el copy trading
Todos los números salen de Myfxbook, buenos o malos.

📲 Cómo copiarla:
1. Abre tu cuenta en Axi: https://www.axi.com/int/live-account?promocode=4713528
2. Descarga la app Axi Copy Trading y regístrate ahí
3. Busca "{NOMBRE}" y toca Copiar: https://axicom.onelink.me/MfaL/7y2dtuyu
📖 Guía paso a paso: https://lo-recomiendo.github.io/recommending/copia/

💵 Comisión: 20 % solo sobre ganancias, cobrada por Axi. Si no gana, no cobro.
💬 ¿Preguntas? Escríbele a @ATAlgoTradingbot

⚠️ Alto riesgo: operar CFDs con apalancamiento puede hacerte perder tu dinero. Resultados pasados no garantizan resultados futuros. No es asesoría financiera. No disponible para residentes de EE. UU."""

TEMAS += [
    ("¿Qué es el XAUUSD?",
     [("XAUUSD es el precio del oro en dólares.", "XAU = oro · USD = dólar"),
      ("Si sube, el oro vale más dólares. Si baja, vale menos.", "Sube: el oro vale más. Baja: vale menos"),
      ("El bot puede ganar o perder en las dos direcciones.", "El bot opera subidas y bajadas")],
     "El activo que opera el bot, explicado en 15 segundos."),
    ("¿Qué es un breakout?",
     [("Un breakout es cuando el precio rompe un nivel donde estaba frenado.",
       "El precio rompe un nivel donde estaba frenado"),
      ("La idea es entrar cuando el movimiento arranca con fuerza.", "Se entra cuando el movimiento arranca"),
      ("Pero hay rupturas falsas, y esas son operaciones perdedoras.", "Hay rupturas falsas: esas pierden")],
     "La idea detrás del nombre Gold Breakout."),
    ("Ganancia vs. riesgo",
     [("Una cuenta que gana mucho rápido suele arriesgar mucho.", "Ganar rápido suele significar arriesgar mucho"),
      ("Compara siempre la ganancia con la caída máxima.", "Compara ganancia con caída máxima"),
      ("Si la caída es más grande que la ganancia, piénsalo dos veces.", "Si la caída supera la ganancia, cuidado")],
     "Una regla simple para comparar cuentas."),
    ("¿Qué es el stop loss?",
     [("El stop loss cierra una operación cuando la pérdida llega a un límite.",
       "Cierra la operación al llegar a un límite de pérdida"),
      ("Sirve para que una mala operación no se convierta en un desastre.", "Evita que una pérdida crezca sin control"),
      ("Aun así, puede haber saltos de precio que lo pasen.", "Aun así, un salto de precio puede pasarlo")],
     "La herramienta básica para limitar pérdidas."),
    ("Interés compuesto",
     [("Cuando las ganancias se reinvierten, crecen sobre lo ya ganado.", "Las ganancias crecen sobre lo ya ganado"),
      ("Pero las pérdidas también se componen.", "Las pérdidas también se componen"),
      ("Perder 50 % necesita ganar 100 % para volver al inicio.", "Perder 50 % exige ganar 100 % para recuperar")],
     "Por qué proteger el capital importa tanto."),
    ("Cuánto asignar",
     [("No pongas todo tu dinero en una sola estrategia.", "No pongas todo en una sola estrategia"),
      ("Mucha gente empieza con una parte pequeña de su capital.", "Empieza con una parte pequeña"),
      ("Y la aumenta solo si los resultados se mantienen en el tiempo.", "Aumenta solo si los resultados se mantienen")],
     "Diversificar también aplica al copy trading."),
    ("Paciencia",
     [("Una semana no dice mucho de una estrategia.", "Una semana no dice mucho"),
      ("Lo que importa es cómo se comporta en meses.", "Importa cómo se comporta en meses"),
      ("Por eso publico todo, para que juzgues con más datos.", "Publico todo para que juzgues con datos")],
     "El trading se mide en meses, no en días."),
    ("¿Qué es el spread?",
     [("El spread es la diferencia entre el precio de compra y el de venta.",
       "Diferencia entre precio de compra y de venta"),
      ("Es un costo que pagas en cada operación.", "Es un costo en cada operación"),
      ("En el oro sube en momentos de noticias fuertes.", "En el oro sube con noticias fuertes")],
     "Un costo que casi nadie mira."),
    ("Noticias y oro",
     [("Datos como la inflación o las tasas de la Fed mueven mucho el oro.",
       "Inflación y tasas de la Fed mueven el oro"),
      ("En esos minutos el precio puede saltar en cualquier dirección.", "El precio puede saltar en cualquier dirección"),
      ("Por eso hay días con movimientos fuera de lo normal.", "Por eso hay días fuera de lo normal")],
     "Por qué el oro a veces se mueve tanto."),
    ("Emociones",
     [("El error más común es dejar de copiar justo después de una pérdida.",
       "Error común: dejar de copiar tras una pérdida"),
      ("O subir el monto justo después de una racha buena.", "O subir el monto tras una racha buena"),
      ("Decide tu plan antes, y síguelo.", "Decide tu plan antes y síguelo")],
     "El bot no tiene emociones. Tú sí: planifica."),
]

# ---------- la plataforma: tu dinero siempre lo controlas tú ----------
CONTROL = [
    ("Tu cuenta, a tu nombre",
     [("Cuando copias, abres tu propia cuenta en Axi, a tu nombre.", "Abres TU cuenta en Axi, a tu nombre"),
      ("El dinero lo depositas en tu cuenta, no me lo envías a mí.", "Depositas en tu cuenta. Nunca me envías dinero"),
      ("Yo no tengo acceso a tu cuenta ni a tu dinero.", "Yo no tengo acceso a tu cuenta ni a tu dinero")],
     "En copy trading tu dinero nunca sale de tu cuenta."),
    ("Tú decides cuánto",
     [("En la app Axi Copy Trading eliges cuánto dinero asignar a la copia.", "Tú eliges cuánto asignar a la copia"),
      ("Las operaciones se copian en proporción a ese monto.", "Las operaciones se copian a tu escala"),
      ("Puedes empezar con poco y ajustar cuando quieras.", "Empieza con poco y ajusta cuando quieras")],
     "El monto lo controlas tú, siempre."),
    ("Paras cuando quieras",
     [("Puedes dejar de copiar en cualquier momento desde la app.", "Dejas de copiar cuando quieras, desde la app"),
      ("No hay permanencia ni contrato conmigo.", "Sin permanencia ni contrato conmigo"),
      ("Tu dinero sigue en tu cuenta de Axi.", "Tu dinero sigue en tu cuenta de Axi")],
     "Entrar y salir depende solo de ti."),
    ("Retiros: los haces tú",
     [("Los retiros se hacen desde tu propio portal de Axi.", "Retiras desde TU portal de Axi"),
      ("Solo tú puedes pedir un retiro de tu cuenta.", "Solo tú puedes pedir un retiro"),
      ("Yo no puedo mover, retirar ni tocar tu dinero.", "Yo no puedo mover ni retirar tu dinero")],
     "Tu dinero entra y sale solo por tu decisión."),
    ("¿Qué copio exactamente?",
     [("Lo único que se copia son las operaciones del bot.", "Solo se copian las operaciones del bot"),
      ("No veo tus datos personales ni tu saldo.", "No veo tus datos personales ni tu saldo"),
      ("La conexión la maneja la plataforma de Axi, no yo.", "La conexión la maneja Axi, no yo")],
     "Copy trading es copiar operaciones, no entregar tu cuenta."),
    ("La comisión, clara",
     [("La comisión de rendimiento es del veinte por ciento, solo sobre ganancias.", "20 % solo sobre ganancias"),
      ("Axi la calcula y la descuenta. Tú la ves en la app.", "Axi la calcula y la ves en la app"),
      ("Si la copia no gana, no se cobra.", "Si no gana, no se cobra")],
     "Sin cobros escondidos: todo se ve en la app de Axi."),
    ("¿Axi es un broker regulado?",
     [("Axi opera desde 2007 y tiene licencias de reguladores como la FCA de Reino Unido y ASIC de Australia.",
       "Axi: desde 2007, con licencias como FCA (Reino Unido) y ASIC (Australia)"),
      ("Pero la protección depende de con qué empresa de Axi abres tu cuenta, según tu país.",
       "La protección depende de la entidad de Axi que te toque según tu país"),
      ("Revisa en tu contrato cuál es, y recuerda: ningún regulador te protege de perder en el trading.",
       "Revísalo en tu contrato. Ningún regulador te protege de perder operando")],
     "Regulado sí, pero infórmate bien: la protección cambia según el país y la entidad con la que abres tu cuenta."),
    ("La app Axi Copy Trading",
     [("En la app ves las estadísticas de cada estrategia antes de copiar.", "Ves las estadísticas antes de copiar"),
      ("Ves en tiempo real las operaciones que se copian en tu cuenta.", "Ves las operaciones copiadas en tiempo real"),
      ("Y desde ahí mismo ajustas el monto o dejas de copiar.", "Ajustas el monto o dejas de copiar ahí mismo")],
     "Todo el control está en tu teléfono."),
]


def _intercalar(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(b):
            out.append(b[i])
        if i < len(a):
            out.append(a[i])
    return out


TEMAS[:] = _intercalar(TEMAS, CONTROL)

# ---------- trading desde cero + cómo opera el bot ----------
BASICOS = [
    ("¿Qué es el trading?",
     [("Hacer trading es comprar y vender un activo para ganar con la diferencia de precio.",
       "Comprar y vender para ganar con la diferencia de precio"),
      ("Si compras y el precio sube, ganas. Si baja, pierdes.", "Compras y sube: ganas. Baja: pierdes"),
      ("También puedes vender primero y ganar si el precio baja.", "También puedes ganar si el precio baja")],
     "Trading explicado para quien empieza de cero."),
    ("Cómo opera el bot",
     [("El bot busca momentos en que el oro se queda quieto, dentro de un rango estrecho.",
       "Busca cuando el oro está quieto, en un rango"),
      ("Cuando el precio rompe ese rango con fuerza, entra en esa dirección. Eso es un breakout.",
       "Si rompe el rango con fuerza, entra a favor: breakout"),
      ("Ejemplo: si rompe el techo del rango, compra. Si rompe el piso, vende.",
       "Rompe el techo: compra. Rompe el piso: vende"),
      ("Si la ruptura es falsa, la operación se cierra con pérdida. Por eso no todas ganan.",
       "Ruptura falsa = operación perdedora. No todas ganan")],
     "La estrategia de AT Algo Gold Breakout explicada con un ejemplo."),
    ("No opera todos los días",
     [("El bot no opera por operar.", "El bot no opera por operar"),
      ("Solo entra cuando el mercado da la señal de ruptura.", "Solo entra cuando el mercado da la señal"),
      ("Hay días, y hasta semanas, sin operaciones. Y eso es normal.", "Días o semanas sin operar es normal")],
     "Menos operaciones no significa que algo ande mal: significa esperar la señal."),
    ("Sin rejilla ni martingala",
     [("Una rejilla abre muchas operaciones contra el precio, esperando que regrese.",
       "Rejilla: muchas operaciones contra el precio esperando que regrese"),
      ("La martingala duplica el tamaño después de cada pérdida.", "Martingala: duplica el tamaño tras cada pérdida"),
      ("Las dos pueden verse perfectas meses… y quemar la cuenta en un día. Este bot no usa ninguna.",
       "Parecen perfectas… hasta que queman la cuenta. Este bot no usa ninguna")],
     "Desconfía de las curvas perfectas: muchas esconden una rejilla o una martingala."),
    ("Comprar y vender",
     [("Comprar, o ir en largo, es ganar si el precio sube.", "Compra (largo): ganas si sube"),
      ("Vender, o ir en corto, es ganar si el precio baja.", "Venta (corto): ganas si baja"),
      ("El bot hace las dos, según hacia dónde rompa el oro.", "El bot hace las dos, según hacia dónde rompa")],
     "Largo y corto, sin complicaciones."),
    ("¿Qué es un lote?",
     [("El lote es el tamaño de una operación.", "El lote es el tamaño de la operación"),
      ("En oro, un lote estándar equivale a cien onzas.", "Oro: 1 lote estándar = 100 onzas"),
      ("Al copiar, la app ajusta el tamaño según el dinero que asignaste.", "Al copiar, el tamaño se ajusta a tu dinero")],
     "Por qué tu copia no abre el mismo tamaño que la cuenta original."),
    ("¿Qué es el take profit?",
     [("El take profit cierra la operación cuando llega a una ganancia definida.",
       "Cierra la operación al llegar a la ganancia definida"),
      ("Junto con el stop loss, define cuánto se puede ganar o perder.", "Con el stop loss, define ganancia y pérdida"),
      ("Así cada operación tiene un plan desde que se abre.", "Cada operación tiene un plan desde el inicio")],
     "La otra mitad de cada operación."),
    ("Margen y margin call",
     [("El margen es el dinero que el broker reserva para mantener una operación abierta.",
       "Margen: dinero reservado para mantener la operación"),
      ("Si las pérdidas se comen ese margen, el broker cierra operaciones solo.",
       "Si las pérdidas se lo comen, el broker cierra solo"),
      ("Por eso no conviene copiar con todo tu saldo.", "Por eso no copies con todo tu saldo")],
     "Lo que pasa cuando una cuenta se queda sin margen."),
    ("Copia proporcional",
     [("Tu copia sigue las operaciones en proporción al dinero que asignaste.",
       "Tu copia sigue las operaciones en proporción"),
      ("Si la cuenta original gana o pierde un tres por ciento, tu copia se mueve parecido.",
       "Si la original se mueve 3 %, tu copia se mueve parecido"),
      ("Puede haber pequeñas diferencias por el precio de entrada y el tamaño mínimo de lote.",
       "Puede haber pequeñas diferencias de precio y tamaño")],
     "Por qué tu resultado se parece, pero no es idéntico, al de la cuenta original."),
    ("Horarios del oro",
     [("El oro se negocia casi las veinticuatro horas, de lunes a viernes.", "Casi 24 horas, de lunes a viernes"),
      ("Se mueve más cuando abren Londres y Nueva York.", "Más movimiento con Londres y Nueva York"),
      ("Los fines de semana el mercado está cerrado.", "Fines de semana: cerrado")],
     "Cuándo se mueve el oro y cuándo descansa."),
]


ALGO = [
    ("¿Qué es el trading algorítmico?",
     [("El trading algorítmico es operar con un programa que sigue reglas escritas de antemano.",
       "Operar con un programa que sigue reglas fijas"),
      ("Las reglas dicen cuándo entrar, cuándo salir y cuánto arriesgar.", "Cuándo entrar, cuándo salir, cuánto arriesgar"),
      ("La computadora las ejecuta sola, sin que nadie tenga que mirar la pantalla.",
       "La computadora las ejecuta sola")],
     "Así funciona AT Algo Gold Breakout: reglas claras, ejecutadas por un programa."),
    ("Algorítmico vs. manual",
     [("Un trader manual se cansa, duda y a veces actúa por miedo o por ambición.",
       "Manual: cansancio, dudas, miedo y ambición"),
      ("Un algoritmo aplica las mismas reglas siempre, de día y de noche.", "Algoritmo: las mismas reglas, siempre"),
      ("Además reacciona en milisegundos y no se salta su plan.", "Reacciona en milisegundos y no se salta el plan")],
     "Las ventajas de dejar que un algoritmo ejecute el plan."),
    ("Lo que un bot NO hace",
     [("Un bot no adivina el futuro ni gana siempre.", "No adivina el futuro ni gana siempre"),
      ("Si el mercado cambia, sus reglas pueden dejar de funcionar por un tiempo.",
       "Si el mercado cambia, puede rendir peor"),
      ("Por eso importa ver sus resultados reales y su caída máxima.", "Por eso mira resultados reales y caída máxima")],
     "Algorítmico no significa sin riesgo."),
    ("Cómo nace un bot",
     [("Primero se define una idea, por ejemplo: comprar cuando el oro rompe un rango.",
       "1. Una idea: entrar cuando el oro rompe un rango"),
      ("Luego se convierte en reglas exactas y se programa.", "2. Se convierte en reglas y se programa"),
      ("Se prueba con datos del pasado, y después en una cuenta real con resultados públicos.",
       "3. Se prueba con el pasado y luego en real")],
     "El camino de una idea a un bot operando."),
    ("¿Qué es un backtest?",
     [("Un backtest es probar las reglas del bot con precios del pasado.", "Probar el bot con precios del pasado"),
      ("Sirve para ver cómo se habría comportado, con ganancias y caídas.", "Ver cómo se habría comportado"),
      ("Pero el pasado no garantiza el futuro: por eso también se mide en real.",
       "El pasado no garantiza el futuro: se mide en real")],
     "La prueba que se hace antes de arriesgar dinero real."),
    ("El bot nunca duerme",
     [("El bot corre en un servidor encendido las veinticuatro horas.", "Corre en un servidor 24 horas"),
      ("Así no se pierde una señal aunque sea de madrugada.", "No pierde señales de madrugada"),
      ("Y tú no tienes que estar pendiente del gráfico.", "Tú no tienes que mirar el gráfico")],
     "Por qué un algoritmo puede vigilar el mercado mejor que una persona."),
]


def _por_titulo(lista):
    return {t[0]: t for t in lista}


import nuevos as _nuevos
import ideas_yt as _ideas
import copia_axi as _copia

_todos = _por_titulo(TEMAS + BASICOS + ALGO + _nuevos.TEMAS_ES + _ideas.TEMAS_ES + _copia.TEMAS_ES)
_ORDEN = [
    "¿Qué es el trading?", "¿Qué es el trading algorítmico?", "Tu cuenta, a tu nombre", "Algorítmico vs. manual",
    "¿Qué es el XAUUSD?", "Cómo opera el bot", "No opera todos los días", "Sin rejilla ni martingala",
    "Tú decides cuánto", "Lo que un bot NO hace", "Comprar y vender", "Cómo nace un bot", "¿Qué es un backtest?",
    "El bot nunca duerme",
    "¿Qué es un lote?", "Paras cuando quieras", "¿Qué es el stop loss?", "¿Qué es el take profit?",
    "¿Qué es el apalancamiento?", "Margen y margin call", "Retiros: los haces tú", "¿Qué es el drawdown?",
    "Copia proporcional", "¿Qué copio exactamente?", "¿Qué es el spread?", "Horarios del oro",
    "Noticias y oro", "La comisión, clara", "¿Por qué un bot?", "Ganancia vs. riesgo", "Interés compuesto",
    "Cómo elegir a quién copiar", "¿Axi es un broker regulado?", "Cuánto asignar", "Las semanas malas también cuentan",
    "Paciencia", "Emociones", "Riesgo primero", "Los resultados son públicos", "Cómo copiar en Axi",
    "La app Axi Copy Trading", "Por qué no prometo ganancias", "¿Por qué oro?",
]
_faltan = [t for t in _ORDEN if t not in _todos]
assert not _faltan, _faltan
# índices 0 y 1 ya se publicaron ("¿Qué es el copy trading?"); el plan empieza en el índice 2
# temas nuevos de alto interés: intercalados desde la posición 10 (uno nuevo, uno de los que siguían)
_resto = _ORDEN[10:]
_mezcla = []
for _k, _t in enumerate(_nuevos.TEMAS_ES):
    _mezcla.append(_t[0])
    if _k < len(_resto):
        _mezcla.append(_resto[_k])
_mezcla += _resto[len(_nuevos.TEMAS_ES):]
_ORDEN[:] = _ORDEN[:10] + _mezcla
# ideas de YouTube Studio: se publican primero, desde el tema 15 (ya publicados 0-14), intercaladas
_ini = 15 - 2
_cola = _ORDEN[_ini:]
_ins = []
for _k, _t in enumerate(_ideas.TEMAS_ES):
    _ins += [_t[0]] + ([_cola[_k]] if _k < len(_cola) else [])
_ORDEN[:] = _ORDEN[:_ini] + _ins + _cola[len(_ideas.TEMAS_ES):]
# serie "Copy trading con Axi": desde el tema 18 (ya publicados 0-17), 2 por semana
# (una lección de copia y luego 2 o 3 de trading, alternando: cada 3 o 4 días)
_ini = 18 - 2
_cola = [t for t in _ORDEN[_ini:] if t not in _copia.SERIE]
_ins, _j = [], 0
for _k, _t in enumerate(_copia.SERIE):
    _ins.append(_t)
    _n = 2 if _k % 2 == 0 else 3
    _ins += _cola[_j:_j + _n]
    _j += _n
_ins += _cola[_j:]
_ORDEN[:] = [t for t in _ORDEN[:_ini] if t not in _copia.SERIE] + _ins
TEMAS[:] = [_todos["¿Qué es el copy trading?"]] * 2 + [_todos[t] for t in _ORDEN]


# Qué paso de cada tema lleva gráfico de ejemplo (número de paso: tipo de gráfico)
GRAFICOS = {
    "¿Qué es el trading?": {1: "compra", 2: "venta"},
    "¿Qué es el XAUUSD?": {1: "compra"},
    "Cómo opera el bot": {0: "rango", 1: "breakout_up", 2: "breakout_down", 3: "falso"},
    "No opera todos los días": {1: "breakout_up", 2: "sin_senal"},
    "Sin rejilla ni martingala": {0: "rejilla", 1: "martingala"},
    "Comprar y vender": {0: "compra", 1: "venta"},
    "¿Qué es el stop loss?": {0: "stoploss"},
    "¿Qué es el take profit?": {0: "takeprofit"},
    "¿Qué es el drawdown?": {0: "drawdown"},
    "Ganancia vs. riesgo": {1: "drawdown"},
    "Las semanas malas también cuentan": {0: "drawdown"},
    "Noticias y oro": {1: "noticia"},
    "¿Qué es un breakout?": {0: "rango", 1: "breakout_up", 2: "falso"},
}
GRAFICOS.update(_nuevos.GRAFICOS)
GRAFICOS.update(_ideas.GRAFICOS)
GRAFICOS.update(_copia.GRAFICOS)
