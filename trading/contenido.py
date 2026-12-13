"""Guiones: reel semanal de resultados y reels educativos (sin promesas de ganancias)."""
import datetime as dt

from render import CTA, Aviso, Curva, Numero, Tarjetas, Texto, Titulo, NOMBRE, pct, pct_voz, VERDE, ROJO, BLANCO

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
TELEGRAM = ("📣 Resultados también en Telegram: t.me/ATAlgoTrading\n"
            "💬 ¿Preguntas? Escríbele a @ATAlgoTradingbot")
HASHTAGS = "#copytrading #trading #oro #xauusd #forex #axi #tradingalgoritmico #bottrading #inversiones"
AVISO_TXT = ("⚠️ Alto riesgo: los CFDs con apalancamiento pueden hacerte perder dinero rápidamente. "
             "Resultados pasados no garantizan resultados futuros. No es asesoría financiera. "
             "Comisión de rendimiento: 20 % solo sobre ganancias. No disponible en EE. UU.")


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
    if s.get("curva") and len(s["curva"]) > 5:
        escenas.append(Curva(f"Desde el inicio, el crecimiento es de {pct_voz(tot)}.",
                             etiqueta=f"Crecimiento desde el {_fecha_txt(s['inicio'])}",
                             valores=[v for _, v in s["curva"]]))
    else:
        escenas.append(Numero(f"Desde el inicio, el crecimiento es de {pct_voz(tot)}.",
                              etiqueta="Desde el inicio", valor=tot))
    items = [("Crecimiento total", pct(tot), VERDE if tot >= 0 else ROJO),
             ("Caída máxima (drawdown)", pct(dd, False), ROJO)]
    if s.get("mensual"):
        items.append(("Promedio mensual", pct(s["mensual"]), VERDE if s["mensual"] >= 0 else ROJO))
    if s.get("dias"):
        items.append(("Días operando", str(s["dias"]), BLANCO))
    escenas += [
        Tarjetas(f"La caída máxima ha sido de {pct_voz(dd)}. Así que sí, también hay semanas malas.",
                 items=items),
        CTA(f"Si quieres verla, búscala en Axi Copy Trading como {NOMBRE}. El link está en mi perfil."),
        Aviso("Recuerda: es de alto riesgo y los resultados pasados no garantizan los futuros."),
    ]
    caption = (f"📊 Semana al {_fecha_txt(s['fecha'])}: {pct(sem)}\n"
               f"📈 Desde el inicio: {pct(tot)} · Caída máxima: {pct(dd, False)}\n"
               f"🤖 {NOMBRE} — bot en oro (XAUUSD)\n"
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


def educativo(indice):
    titulo, pasos, intro = TEMAS[indice % len(TEMAS)]
    escenas = [Titulo(titulo.replace("¿", "").replace("?", "") + ".", titulo=titulo, sub=NOMBRE)]
    escenas += [Texto(v, cuerpo=t) for v, t in pasos]
    escenas += [CTA(f"Encuéntrala en Axi Copy Trading como {NOMBRE}. Link en mi perfil."),
                Aviso("Es de alto riesgo. Resultados pasados no garantizan resultados futuros.")]
    caption = f"{titulo}\n\n{intro}\n\n👉 Cómo copiar {NOMBRE} en Axi: link en mi perfil\n{TELEGRAM}\n\n{AVISO_TXT}\n\n{HASHTAGS}"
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
