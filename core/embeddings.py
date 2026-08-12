"""
embeddings.py
-------------
Índice semántico sobre las quotes scrapeadas.

Usamos un modelo multilingüe (paraphrase-multilingual-MiniLM-L12-v2) para que
una pregunta escrita en español ("¿es más importante el conocimiento o la
imaginación?") pueda matchear semánticamente con quotes en inglés
("I am not a teacher, but an awakener." o similares), sin depender de
traducción previa.

El índice se construye una sola vez (build_index) y se persiste en disco.
En caliente, search() solo hace un forward pass de la pregunta + producto
punto contra la matriz de embeddings ya cargada.
"""

import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
QUOTES_PATH = DATA_DIR / "quotes.json"
EMBEDDINGS_PATH = DATA_DIR / "quotes_embeddings.npy"

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

_model = None  # lazy singleton, evita recargar el modelo en cada request


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def load_quotes() -> list[dict]:
    if not QUOTES_PATH.exists():
        raise FileNotFoundError(
            "No existe data/quotes.json. Corré primero: python scraper/scrape_quotes.py"
        )
    with open(QUOTES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_index() -> None:
    """Embebe todas las quotes y guarda la matriz de vectores en disco."""
    quotes = load_quotes()
    model = get_model()

    texts = [q["text"] for q in quotes]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

    np.save(EMBEDDINGS_PATH, embeddings)
    print(f"[embeddings] índice construido: {len(quotes)} vectores -> {EMBEDDINGS_PATH}")


def _load_index() -> tuple[list[dict], np.ndarray]:
    quotes = load_quotes()
    if not EMBEDDINGS_PATH.exists():
        raise FileNotFoundError(
            "No existe el índice de embeddings. Corré primero: python -m core.embeddings"
        )
    embeddings = np.load(EMBEDDINGS_PATH)
    return quotes, embeddings


def search(query: str, top_k: int = 5, threshold: float = 0.30) -> list[dict]:
    """
    Devuelve hasta top_k quotes relevantes para `query`, ordenadas por similitud
    coseno descendente, filtrando las que caigan por debajo de `threshold`.

    threshold es deliberadamente conservador: preferimos que el sistema admita
    "no tengo fuentes" antes que forzar una cita débilmente relacionada.
    """
    quotes, embeddings = _load_index()
    model = get_model()

    query_vec = model.encode([query], normalize_embeddings=True)[0]

    # embeddings ya están normalizados -> producto punto == similitud coseno
    scores = embeddings @ query_vec

    ranked_idx = np.argsort(-scores)[:top_k]

    results = []
    for idx in ranked_idx:
        score = float(scores[idx])
        if score < threshold:
            continue
        quote = dict(quotes[idx])
        quote["score"] = round(score, 4)
        results.append(quote)

    return results


if __name__ == "__main__":
    build_index()
