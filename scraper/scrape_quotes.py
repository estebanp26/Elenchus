"""
scrape_quotes.py
-----------------
Scraper de https://quotes.toscrape.com

Recorre todas las páginas del sitio (paginación /page/N/) y extrae,
por cada quote: el texto, el autor y las tags asociadas.

El resultado se guarda en data/quotes.json con la forma:

[
  {
    "id": 0,
    "text": "The world as we have created it is a process of our thinking...",
    "author": "Albert Einstein",
    "tags": ["change", "deep-thoughts", "thinking", "world"]
  },
  ...
]

Este archivo es la ÚNICA fuente de verdad del sistema. El generador de
ensayos tiene prohibido citar nada que no venga de aquí.
"""

import json
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "quotes.json"
HEADERS = {"User-Agent": "Elenchus-Scraper/1.0 (educational project)"}


def scrape_page(page_number: int) -> list[dict]:
    """Descarga y parsea una página de listado de quotes. Devuelve [] si no hay más páginas."""
    url = f"{BASE_URL}/page/{page_number}/"
    response = requests.get(url, headers=HEADERS, timeout=10)

    if response.status_code != 200:
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    quote_blocks = soup.select("div.quote")

    if not quote_blocks:
        return []

    page_quotes = []
    for block in quote_blocks:
        text = block.select_one("span.text").get_text(strip=True).strip('"“”')
        author = block.select_one("small.author").get_text(strip=True)
        tags = [tag.get_text(strip=True) for tag in block.select("div.tags a.tag")]
        page_quotes.append({"text": text, "author": author, "tags": tags})

    return page_quotes


def scrape_all() -> list[dict]:
    all_quotes = []
    page = 1

    while True:
        print(f"[scraper] descargando página {page}...")
        quotes = scrape_page(page)
        if not quotes:
            break
        all_quotes.extend(quotes)
        page += 1
        time.sleep(0.3)  # cortesía con el servidor, no golpear el sitio sin pausas

    # id estable para poder referenciarlas luego (ej. en logs o debugging)
    for i, q in enumerate(all_quotes):
        q["id"] = i

    return all_quotes


def main():
    quotes = scrape_all()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(quotes, f, ensure_ascii=False, indent=2)

    print(f"[scraper] listo. {len(quotes)} quotes guardadas en {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
