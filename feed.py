"""Genera docs/feed.xml (RSS) desde docs/productos.json para que Pinterest cree pins solos."""
import json
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

AQUI = Path(__file__).parent
SITIO = "https://lo-recomiendo.github.io/recommending/"


def generar():
    productos = json.loads((AQUI / "docs" / "productos.json").read_text(encoding="utf-8"))
    items = []
    for p in productos[:100]:
        fecha = datetime.strptime(p["fecha"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        link = f"{SITIO}#{p['asin']}"
        desc = " · ".join(p.get("beneficios", []))
        texto = f"{desc}. Tap to see it on Amazon. #ad As an Amazon Associate I earn from qualifying purchases."
        img = escape(p.get("imagen", ""))
        items.append(f"""  <item>
    <title>{escape(p['nombre'])}</title>
    <link>{escape(link)}</link>
    <guid isPermaLink="false">{p['asin']}</guid>
    <pubDate>{format_datetime(fecha)}</pubDate>
    <description><![CDATA[<img src="{img}"/><p>{texto}</p>]]></description>
    <media:content url="{img}" medium="image" type="image/jpeg"/>
    <enclosure url="{img}" type="image/jpeg" length="0"/>
  </item>""")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
<channel>
  <title>Recommending · Kitchen &amp; home organization finds</title>
  <link>{SITIO}</link>
  <description>Amazon kitchen and home organization finds from my reels.</description>
  <language>en-us</language>
  <lastBuildDate>{format_datetime(datetime.now(timezone.utc))}</lastBuildDate>
{chr(10).join(items)}
</channel>
</rss>
"""
    (AQUI / "docs" / "feed.xml").write_text(xml, encoding="utf-8")
    return len(items)


if __name__ == "__main__":
    print(generar(), "productos en el feed")
