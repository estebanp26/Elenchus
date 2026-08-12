# Elenchus

Polemista de IA que **no puede improvisar**: cada tesis que redacta tiene que
estar respaldada por una cita textual recuperada de un corpus real
(quotes.toscrape.com). Si el corpus no tiene nada relevante para la pregunta,
lo admite en vez de inventar.

## Cómo funciona (pipeline RAG)

```
pregunta del usuario
      │
      ▼
embeddings multilingües (sentence-transformers)
      │
      ▼
similitud coseno contra el índice de quotes  ──►  ¿nada supera el umbral?
      │ sí hay matches                                  │
      ▼                                                  ▼
generador restringido (Claude o fallback)      "no tengo fuentes para debatir esto"
      │
      ▼
ensayo de 2 párrafos, citas textuales + autor
```

## Levantar el proyecto

### Opción A — local

```bash
cd elenchus
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 1. scrapear el corpus (se guarda en data/quotes.json)
python scraper/scrape_quotes.py

# 2. construir el índice semántico (data/quotes_embeddings.npy)
python -m core.embeddings

# 3. (opcional) para que el ensayo lo redacte Claude en vez del fallback local
export ANTHROPIC_API_KEY="tu-api-key"

# 4. levantar el servidor
uvicorn app.main:app --reload
```

Abrí http://localhost:8000

### Opción B — Docker

```bash
docker compose up --build
```

El scraping y la construcción del índice corren en build time, así el
contenedor no depende de red en runtime (salvo si usás ANTHROPIC_API_KEY).

## Endpoints

- `GET /` — formulario web
- `POST /debate` — recibe `question`, devuelve HTML con el ensayo
- `GET /api/debate?question=...` — versión JSON, para integrarlo con otro frontend

## Por qué el umbral de similitud importa

`core/embeddings.py` filtra resultados con `threshold=0.30` sobre similitud
coseno. Es una decisión de diseño, no un detalle técnico menor: preferimos que
el sistema diga "no tengo fuentes" a que fuerce una cita débilmente
relacionada solo para parecer útil. Podés ajustarlo en `app/main.py` si
querés un polemista más audaz (umbral más bajo) o más estricto (umbral más
alto).

## Notas para el sustentación

- El corpus completo son ~100 quotes de 50 autores, con tags temáticos
  (`love`, `truth`, `life`, `humor`, etc.) — bueno para preguntas amplias,
  limitado para preguntas muy específicas (esperá que a veces admita que no
  tiene fuentes; eso es el sistema funcionando bien, no un bug).
- El modelo de embeddings es multilingüe a propósito: podés preguntar en
  español y matchear quotes en inglés sin traducir nada manualmente.
- El generador tiene dos modos (Claude / plantillas) para que el proyecto
  funcione sin costo ni dependencias externas si no tenés API key, pero
  escale a mejor prosa si la tenés — mismo patrón que usaste en Resonare.
