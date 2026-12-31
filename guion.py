"""Genera el guion (hook, 3 puntos, CTA) y el caption de cada producto."""
import json
import os
import random
import re

import requests

DISCLOSURE = {
    "es": "#ad #publicidad · Como Asociado de Amazon gano con las compras que califican.",
    "en": "#ad · As an Amazon Associate I earn from qualifying purchases.",
}

HOOKS = {
    "es": [
        "Este hallazgo de Amazon te va a encantar.",
        "No sabías que necesitabas esto.",
        "Mira por qué todos están comprando esto.",
        "Lo más buscado en Amazon esta semana.",
        "Esto te hace la vida más fácil.",
        "Antes de comprar otro, mira este.",
    ],
    "en": [
        "This Amazon find is worth it.",
        "You didn't know you needed this.",
        "Here's why everyone is buying this.",
        "Trending on Amazon right now.",
        "This makes everyday life easier.",
        "Before you buy another one, watch this.",
    ],
}

CTA = {
    "es": "El link está en la descripción y en mi perfil.",
    "en": "Link is in the caption and in my bio.",
}


HASHTAGS_IDIOMA = {"es": "#organizacion #ideasparaelhogar #hogar", "en": ""}


# Si ningún traductor responde, nunca se mezcla inglés: se usan estas frases en español
GENERICOS = {
    "es": ["Muy práctico para el día a día en casa", "Tiene excelentes reseñas en Amazon",
           "Mira todos los detalles en el link"],
}

# Tipo de producto -> (nombre en español, 3 frases propias). Se usa para que el reel en español
# siempre hable del producto correcto aunque el traductor gratis falle.
TIPOS = [
    (r"thermometer", "este termómetro de cocina", ["Mide la temperatura de la carne en segundos", "Cocina en su punto sin adivinar", "Fácil de leer y de limpiar"]),
    (r"vacuum seal|sealer bag", "estas bolsas para sellar al vacío", ["Conservan la comida fresca por más tiempo", "Evitan que se queme en el congelador", "Las cortas del tamaño que necesitas"]),
    (r"knife set|knives|knife", "este juego de cuchillos", ["Cortes precisos y limpios", "Mangos cómodos y seguros", "Todo lo que necesitas para cocinar"]),
    (r"zester|grater", "este rallador", ["Ralla limón, queso y ajo en segundos", "Hoja muy afilada que no se tapa", "Fácil de lavar"]),
    (r"skewer", "estos palitos de bambú para brochetas", ["Perfectos para brochetas y parrillas", "También sirven para frutas y postres", "Vienen muchos en un solo paquete"]),
    (r"hand blender|immersion blender", "esta batidora de mano", ["Licúa sopas y salsas directo en la olla", "Varias velocidades fáciles de controlar", "Se desarma para lavarla"]),
    (r"blender", "esta licuadora", ["Batidos y salsas en segundos", "Potente y fácil de usar", "Se limpia rápido"]),
    (r"ice cream", "esta máquina de helados", ["Haz helado casero cuando quieras", "Tú eliges los ingredientes", "Muy fácil de usar"]),
    (r"water bottle|tumbler|bottle|cup|mug|owala|stanley|yeti|hydrojug", "esta botella térmica", ["Mantiene tus bebidas frías por horas", "Tapa que no se derrama", "Ideal para el trabajo o el gimnasio"]),
    (r"under sink|organizer|organiser|storage|bin|basket|rack|shelf|caddy|drawer", "este organizador", ["Ordena tus cosas en minutos", "Aprovecha cada rincón", "Se ve limpio y bonito"]),
    (r"container|jar|canister", "estos envases para guardar comida", ["Mantienen tus alimentos frescos", "Ves todo lo que tienes de un vistazo", "Se apilan y ahorran espacio"]),
    (r"dip clip|sauce", "este soporte para salsas", ["Pon tu salsa en el auto sin regarla", "Se engancha a la rejilla del aire", "Práctico y fácil de limpiar"]),
    (r"tongs", "estas pinzas de cocina", ["Agarras la comida con firmeza y sin quemarte", "Sirven para la parrilla, la sartén y para servir", "Se cierran para guardarlas sin ocupar espacio"]),
    (r"oil sprayer|oil mister|sprayer|mister", "este rociador de aceite", ["Pones solo el aceite que necesitas", "Ideal para la freidora de aire y ensaladas", "Menos grasa sin perder sabor"]),
    (r"spoon|spatula|utensil|ladle|tongs|turner", "este utensilio de cocina", ["Resistente al calor", "No raya tus ollas", "Cómodo de usar todos los días"]),
    (r"cutting board", "esta tabla para picar", ["Superficie amplia para cortar", "Fácil de limpiar", "Protege tu mesón"]),
    (r"air fryer", "esta freidora de aire", ["Comida crujiente con poco aceite", "Cocina rápido y fácil", "Se limpia sin complicaciones"]),
    (r"pan|skillet|pot|cookware|dutch oven", "esta sartén u olla", ["Cocina parejo y rápido", "Muy fácil de limpiar", "Para usar todos los días"]),
    (r"coffee|espresso|frother", "este accesorio para café", ["Tu café como en la cafetería", "Rápido y fácil de usar", "Ideal para cada mañana"]),
    (r"chopper|slicer|dicer|mandoline|peeler", "este picador de verduras", ["Pica verduras en segundos", "Cortes parejos sin esfuerzo", "Ahorra tiempo en la cocina"]),
    (r"opener", "este abridor", ["Abre frascos y botellas sin esfuerzo", "Ideal para manos cansadas", "Pequeño y fácil de guardar"]),
    (r"scale", "esta balanza de cocina", ["Mide tus porciones con precisión", "Ideal para recetas y repostería", "Fácil de leer"]),
    (r"timer", "este temporizador de cocina", ["No se te vuelve a quemar nada", "Fácil de programar", "Alarma clara y fuerte"]),
    (r"towel|cloth|sponge|brush|scrub", "este artículo de limpieza", ["Limpia mejor y más rápido", "Dura mucho más", "Fácil de lavar"]),
    (r"lotion|cream|serum|skin", "esta crema para el cuerpo", ["Hidrata tu piel todo el día", "Textura suave que no deja grasa", "Con muy buenas reseñas"]),
]


def tipo_es(nombre):
    n = nombre.lower()
    for patron, nom, frases in TIPOS:
        if re.search(patron, n):
            return nom, frases
    return None, None


_INGLES = set("the and with for your you to of is are this that it in on from keeps made easy perfect".split())


def _parece_ingles(texto):
    w = re.findall(r"[a-záéíóúñ]+", texto.lower())
    return bool(w) and sum(x in _INGLES for x in w) / len(w) >= 0.15


class _GoogleGtx:
    """Traductor de Google por su API pública (translate.googleapis.com, cliente gtx).
    Es otra puerta distinta a la de deep_translator, así que sirve cuando esa queda bloqueada."""

    def __init__(self, idioma):
        self.idioma = idioma

    def translate(self, texto):
        import requests
        r = requests.get("https://translate.googleapis.com/translate_a/single",
                         params={"client": "gtx", "sl": "en", "tl": self.idioma, "dt": "t", "q": texto},
                         timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        return "".join(seg[0] for seg in r.json()[0] if seg and seg[0])


def _traducir(textos, idioma, respaldo=None):
    """Traduce los beneficios (que vienen de Amazon en inglés) al idioma del reel, frase por frase.

    Cada frase prueba Google, otra vez Google y MyMemory; solo se acepta si ya no parece inglés.
    Las frases que no se logran traducir se reemplazan por frases genéricas (nunca se deja inglés)."""
    if idioma == "en" or not textos:
        return textos
    import time
    proveedores = [lambda: _GoogleGtx(idioma)]
    try:
        from deep_translator import GoogleTranslator, MyMemoryTranslator
        proveedores += [lambda: GoogleTranslator(source="en", target=idioma),
                       lambda: GoogleTranslator(source="en", target=idioma),
                       lambda: MyMemoryTranslator(source="en-US", target="es-MX" if idioma == "es" else idioma)]
    except Exception as e:  # noqa: BLE001
        print(f"  ! traductor no disponible ({e})")
    out, genericos = [], list(respaldo or GENERICOS.get(idioma, []))
    for x in textos:
        hecho = None
        for n, crear in enumerate(proveedores):
            try:
                t = (crear().translate(x) or "").strip()
                if t and t.lower() != x.strip().lower() and not _parece_ingles(t):
                    hecho = t
                    break
            except Exception as e:  # noqa: BLE001
                print(f"  ! traducción intento {n + 1} falló ({e})")
            time.sleep(2)
        if not hecho:
            print(f"  ! no se pudo traducir: {x[:50]} (uso frase genérica)")
            hecho = genericos.pop(0) if genericos else None
        if hecho:
            out.append(hecho)
    return out or None


def _frase_beneficio(b):
    """De una viñeta de Amazon saca una frase completa y corta:
    quita el TÍTULO en mayúsculas ("TITLE: ...", "TITLE - ..."), deja la primera oración y,
    si es larga, la corta en una coma (nunca a mitad de frase). Devuelve "" si no hay frase útil."""
    b = re.sub(r"\s*\b(not intended|not for|warning|note:|please note|caution)\b.*$", "", b.strip(), flags=re.I)
    m = re.match(r"^\s*[【\[]([^】\]]{2,90})[】\]]\s*(.+)$", b)  # 【Título】 o [Título] al inicio: siempre es encabezado
    if m:
        b = m.group(2)
    b = re.sub(r"[【】]", " ", b)
    b = re.sub(r"(\d+(?:\.\d+)?)\s*(?:\"|''|”|″)", r"\1-inch", b)  # 8" -> 8-inch (si no, la traducción lo corta)
    b = re.sub(r"^[\[(]?\s*", "", b)
    m = re.match(r"^(.{3,80}?)\s*(?:[:\]】)]|\s[-–—]\s)\s*(.+)$", b)
    if m:
        tit = m.group(1)
        letras = [c for c in tit if c.isalpha()]
        if len(tit.split()) <= 9 and letras and sum(c.isupper() for c in letras) / len(letras) > 0.6:
            b = m.group(2)
    b = re.split(r"(?<=[a-zA-Z0-9\)%°])[.;!?](?:\s|$)", b)[0].strip(" .;-—–")
    letras = [c for c in b if c.isalpha()]
    if letras and sum(c.isupper() for c in letras) / len(letras) > 0.6:  # todo en mayúsculas
        b = b.lower()
    pal = b.split()
    if len(pal) > 20:  # frase larga: se corta en la última coma (nunca a mitad de una idea)
        corte = " ".join(pal[:20])
        k = corte.rfind(",")
        if k < 25:
            return ""
        b = corte[:k]
    b = b.strip(" ,.;")
    return b[:1].upper() + b[1:] if b else ""


# frases de unión para que el guion suene como una explicación y no como una lista
UNION = {
    "es": ["Primero: {}.", "Además, {}.", "Otro detalle: {}.", "Y también: {}."],
    "en": ["First: {}.", "Plus, {}.", "Another detail: {}.", "And also: {}."],
}
TENDENCIA = {"es": "Está entre los más vendidos de Amazon en su categoría.",
             "en": "It's one of Amazon's best sellers in its category."}
PRECIO = {"es": "Revisa el precio de hoy, porque cambia seguido.",
          "en": "Check today's price, because it changes often."}


_COLGANTES = set("con de del para y o en a que por sin al su sus la las el los un una e u ni muy más tan "
                 "with and for of to in on the a an or by at your very more so".split())


def _sin_colgantes(x):
    """Quita palabras sueltas al final ("... mangos ergonómicos con") para que la frase no quede cortada."""
    pal = x.rstrip(" ,.;:").split()
    while len(pal) > 3 and pal[-1].lower().strip(",") in _COLGANTES:
        pal.pop()
    return " ".join(pal).rstrip(",")


def _plantilla(p, idioma):
    nombre_es, frases_es = tipo_es(p["nombre"]) if idioma == "es" else (None, None)
    frases = [_frase_beneficio(b) for b in p["beneficios"].split("|")]
    frases = [f for f in frases if len(f.split()) >= 4]
    elegidas, total = [], 0  # hasta 4 beneficios, sin pasar de ~50 palabras (reel de 30 a 45 s)
    for f in frases:
        if len(elegidas) >= 4 or (len(elegidas) >= 3 and total + len(f.split()) > 50):
            break
        if total + len(f.split()) > 60:
            continue
        elegidas.append(f)
        total += len(f.split())
    frases = elegidas
    puntos = _traducir(frases, idioma, respaldo=frases_es) if idioma != "en" else frases
    if not puntos or len(puntos) < 3:
        print("  ! traducción incompleta: completo con frases del tipo de producto")
        extra = frases_es or GENERICOS.get(idioma, ["Link en la descripción"])
        puntos = (puntos or []) + [x for x in extra if x not in (puntos or [])]
    puntos = [_sin_colgantes(x) for x in puntos[:4]]
    if nombre_es:  # el gancho siempre nombra el producto
        hook = random.choice([f"Mira {nombre_es} de Amazon.", f"{nombre_es[0].upper() + nombre_es[1:]} te {'van' if nombre_es.split()[0] in ('estas', 'estos') else 'va'} a encantar.",
                              f"Tienes que ver {nombre_es}."])
    else:
        hook = random.choice(HOOKS[idioma]).format(nombre=p["nombre"].lower())
    union = UNION.get(idioma, UNION["en"])
    def _min(x):  # primera letra en minúscula después de "Además," (salvo siglas)
        return x if x[:2].isupper() else x[0].lower() + x[1:]
    dichos = [union[0].format(puntos[0])] + [union[k].format(_min(x)) for k, x in enumerate(puntos[1:], 1)]
    titulo = f"{p['nombre']} ({nombre_es.split(' ', 1)[1]})" if nombre_es else p["nombre"]
    caption = f"{titulo} 🔥\n" + "\n".join(f"✅ {x}" for x in puntos)
    return {"hook": hook, "puntos": [TENDENCIA.get(idioma, TENDENCIA["en"]), *dichos, PRECIO.get(idioma, PRECIO["en"])],
            "cta": CTA[idioma], "caption": caption}


def _claude(p, idioma):
    lengua = "español latino neutro" if idioma == "es" else "English (US)"
    prompt = (
        f"Escribe el guion de un reel vertical de 25-35 segundos en {lengua} para promocionar "
        f"este producto de Amazon como afiliado.\nProducto: {p['nombre']}\n"
        f"Beneficios reales (de la ficha de Amazon): {p['beneficios']}\n"
        "Contexto: el canal recomienda productos de Amazon para la cocina y organizar el hogar. "
        "Estructura problema -> solución: el hook nombra un problema real que ESTE producto resuelve (no hables de espacio u orden si el producto no es de organización). "
        "Reglas: no inventes datos ni precios, no digas que lo has usado, no prometas resultados, frases cortas habladas. "
        "Responde SOLO JSON: {\"hook\": str (máx 12 palabras, que detenga el scroll), "
        "\"puntos\": [4 str: frases completas y naturales de 8 a 16 palabras, cada una explica un beneficio real], \"cta\": str (invita al link en el perfil), "
        "\"caption\": str (2-4 líneas con emojis, sin hashtags), "
        "\"hashtags\": str (4 hashtags de nicho del producto separados por espacio)}"
    )
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5"),
            "max_tokens": 600,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=60,
    )
    r.raise_for_status()
    texto = r.json()["content"][0]["text"]
    texto = texto[texto.find("{"): texto.rfind("}") + 1]
    g = json.loads(texto)
    g["puntos"] = g["puntos"][:4]
    return g


def crear_guion(p, idioma="en"):
    g = None
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            g = _claude(p, idioma)
        except Exception as e:  # noqa: BLE001
            print(f"  ! IA falló ({e}); uso plantilla")
    if g and idioma != "en" and any(_parece_ingles(x) for x in [g["hook"], *g["puntos"], g["cta"]]):
        print("  ! la IA mezcló inglés; uso plantilla")
        g = None
    if not g:
        g = _plantilla(p, idioma)

    tags = (p.get("hashtags", "") + " " + HASHTAGS_IDIOMA.get(idioma, "") + " " + g.get("hashtags", "")).split()
    g["hashtags_final"] = " ".join(dict.fromkeys(t if t.startswith("#") else "#" + t for t in tags))
    link_bio = os.getenv("LINK_BIO", "")
    tag = os.getenv("AMAZON_TAG", "")
    link_directo = f"https://www.amazon.com/dp/{p['asin']}?tag={tag}" if tag else ""
    g["segmentos"] = [g["hook"], *g["puntos"], g["cta"]]
    # El link del producto va SIEMPRE en el texto de cada publicación
    linea_link = f"🛒 {'Cómpralo aquí' if idioma == 'es' else 'Get it here'}: {link_directo}\n" if link_directo else ""
    linea_bio = f"👉 {'Link también en mi perfil' if idioma == 'es' else 'Link also in my bio'}" + \
        (f" · {link_bio}" if link_bio else "")
    g["caption_final"] = (
        f"{g['caption']}\n\n{linea_link}{linea_bio}\n\n{DISCLOSURE[idioma]}\n\n{g['hashtags_final']}"
    ).strip()
    g["caption_con_link"] = g["caption_final"]
    return g
