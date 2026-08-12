FROM python:3.11-slim

WORKDIR /elenchus

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Scrapea y construye el índice en build time (no depende de la red en runtime)
RUN python scraper/scrape_quotes.py && python -m core.embeddings

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
