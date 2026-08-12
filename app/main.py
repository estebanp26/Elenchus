"""
main.py
-------
API + interfaz web de Elenchus.

Flujo por request:
  1. El usuario manda una pregunta filosófica/compleja.
  2. core.embeddings.search() busca en el índice semántico las quotes
     realmente relacionadas (con umbral de relevancia).
  3. core.generator.generate_essay() redacta el ensayo citando SOLO esas
     quotes, o admite que no hay fuentes si la búsqueda no devolvió nada.
  4. Se renderiza el resultado con Jinja2.
"""

import sys
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# permite importar core/ estando parados en app/
sys.path.append(str(Path(__file__).resolve().parent.parent))

from core import embeddings, generator  # noqa: E402

APP_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Elenchus", description="Polemista basado en evidencia recuperada")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/debate", response_class=HTMLResponse)
def debate(request: Request, question: str = Form(...)):
    quotes = embeddings.search(question, top_k=5, threshold=0.30)
    result = generator.generate_essay(question, quotes)

    return templates.TemplateResponse(
        "result.html",
        {
            "request": request,
            "question": question,
            "essay": result["essay"],
            "has_sources": result["has_sources"],
            "sources": result["sources"],
        },
    )


@app.get("/api/debate")
def debate_api(question: str):
    """Versión JSON del mismo flujo, por si querés consumirlo desde otro frontend."""
    quotes = embeddings.search(question, top_k=5, threshold=0.30)
    return generator.generate_essay(question, quotes)
