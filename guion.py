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
    "es": ["Te ayuda a mantener todo en orden", "Aprovecha mejor el espacio de tu casa",
           "Mira todos los detalles en el link"],
}


def _traducir(textos, idioma):
    """Traduce los beneficios (que vienen de Amazon en inglés) al idioma del reel.

    Prueba Google dos veces y luego MyMemory. Si todo falla devuelve None (nunca el texto en inglés)."""
    if idioma == "en" or not textos:
        return textos
    import time
    intentos = []
    try:
        from deep_translator import GoogleTranslator, MyMemoryTranslator
        intentos = [lambda: GoogleTranslator(source="en", target=idioma),
                    lambda: GoogleTranslator(source="en", target=idioma),
                    lambda: MyMemoryTranslator(source="en-US", target="es-MX" if idioma == "es" else idioma)]
    except Exception as e:  # noqa: BLE001
        print(f"  ! traductor no disponible ({e})")
    for n, crear in enumerate(intentos):
        try:
            t = crear()
            out = [t.translate(x) or "" for x in textos]
            if all(out) and any(a.strip().lower() != b.strip().lower() for a, b in zip(out, textos)):
                return out
        except Exception as e:  # noqa: BLE001
            print(f"  ! traducción intento {n + 1} falló ({e})")
        time.sleep(3)
    return None


def _plantilla(p, idioma):
    limpios = [re.sub(r"\s*\b(not intended|not for|warning|note:|please note|caution)\b.*$", "", b.strip(), flags=re.I)
               for b in p["beneficios"].split("|")]
    puntos = _traducir([b for b in limpios if len(b.split()) >= 3][:3], idioma)
    if puntos is None:
        print("  ! sin traducción: uso frases genéricas en español para no mezclar idiomas")
        puntos = GENERICOS.get(idioma, ["Link en la descripción"])
    hook = random.choice(HOOKS[idioma]).format(nombre=p["nombre"].lower())
    caption = f"{p['nombre']} 🔥\n" + "\n".join(f"✅ {x}" for x in puntos)
    return {"hook": hook, "puntos": puntos, "cta": CTA[idioma], "caption": caption}


def _claude(p, idioma):
    lengua = "español latino neutro" if idioma == "es" else "English (US)"
    prompt = (
        f"Escribe el guion de un reel vertical de 20-30 segundos en {lengua} para promocionar "
        f"este producto de Amazon como afiliado.\nProducto: {p['nombre']}\n"
        f"Beneficios reales (de la ficha de Amazon): {p['beneficios']}\n"
        "Contexto: el canal recomienda productos de Amazon para la cocina y organizar el hogar. "
        "Estructura problema -> solución: el hook nombra un problema real que ESTE producto resuelve (no hables de espacio u orden si el producto no es de organización). "
        "Reglas: no inventes datos ni precios, no digas que lo has usado, no prometas resultados, frases cortas habladas. "
        "Responde SOLO JSON: {\"hook\": str (máx 12 palabras, que detenga el scroll), "
        "\"puntos\": [3 str de máx 12 palabras], \"cta\": str (invita al link en el perfil), "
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
    g["puntos"] = g["puntos"][:3]
    return g


def crear_guion(p, idioma="en"):
    g = None
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            g = _claude(p, idioma)
        except Exception as e:  # noqa: BLE001
            print(f"  ! IA falló ({e}); uso plantilla")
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
