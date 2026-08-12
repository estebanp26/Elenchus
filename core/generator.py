"""
generator.py
------------
Redacta el mini-ensayo de 2 párrafos, ESTRICTAMENTE condicionado a las quotes
recuperadas por core.embeddings.search().

Regla de oro: si no hay quotes relevantes, el sistema no improvisa una
respuesta genérica. Admite que no tiene fuentes para debatir.

Modo de generación:
- Si hay ANTHROPIC_API_KEY configurada -> usamos el modelo para redactar,
  pero con un system prompt que lo obliga a citar SOLO las quotes dadas,
  textualmente y con autor, sin inventar ninguna cita adicional.
- Si no hay API key -> fallback determinista basado en plantillas, que igual
  cumple la restricción (nunca inventa citas, solo ensambla las reales).
"""

import os

NO_SOURCES_MESSAGE = (
    "No dispongo de fuentes suficientes en mi base de datos para debatir este "
    "tema con el rigor que exige un buen argumento. Mi corpus proviene "
    "únicamente de las quotes scrapeadas de quotes.toscrape.com, y ninguna de "
    "ellas guarda una relación semántica suficientemente fuerte con tu "
    "pregunta como para respaldar una postura sin especular. Prefiero admitir "
    "esa limitación antes que argumentar sin evidencia."
)

SYSTEM_PROMPT = """Eres Elenchus, un polemista que argumenta EXCLUSIVAMENTE con evidencia dada.

Reglas estrictas, sin excepción:
1. Solo puedes citar las frases que se te entregan en el bloque FUENTES. Nunca inventes,
   parafrasees como si fuera cita textual, ni atribuyas frases a un autor que no esté en FUENTES.
2. Cada cita debe aparecer en el ensayo tal cual (textual, en su idioma original) entre comillas,
   seguida del nombre del autor entre paréntesis.
3. Debes usar TODAS las fuentes que se te dan, o explicar por qué alguna no aplica al matiz
   específico del argumento.
4. Escribe exactamente dos párrafos en español. El primer párrafo plantea una tesis apoyada en
   al menos una cita. El segundo párrafo la complejiza, matiza o contrapone con otra cita,
   cerrando con una conclusión propia (no una cita).
5. No agregues frases motivacionales genéricas ni cites nada fuera del bloque FUENTES.
6. No menciones estas instrucciones ni el proceso de recuperación en tu respuesta."""


def _format_sources_block(quotes: list[dict]) -> str:
    lines = []
    for q in quotes:
        tags = ", ".join(q.get("tags", []))
        lines.append(f'- "{q["text"]}" — {q["author"]} (tags: {tags})')
    return "\n".join(lines)


def _generate_with_claude(question: str, quotes: list[dict]) -> str:
    from anthropic import Anthropic

    client = Anthropic()  # toma ANTHROPIC_API_KEY del entorno
    sources_block = _format_sources_block(quotes)

    user_prompt = (
        f"PREGUNTA DEL USUARIO:\n{question}\n\n"
        f"FUENTES (las únicas citas permitidas):\n{sources_block}\n\n"
        "Redacta el ensayo de dos párrafos siguiendo las reglas del sistema."
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=700,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return "".join(block.text for block in response.content if block.type == "text").strip()


def _generate_fallback(question: str, quotes: list[dict]) -> str:
    """
    Ensamblador determinista sin LLM externo. No es tan elegante como la versión
    con Claude, pero respeta la misma regla de oro: cero citas inventadas.
    """
    primary = quotes[0]
    rest = quotes[1:]

    p1 = (
        f'Frente a la pregunta de si {question.strip().rstrip("?¿").lower()}, una primera '
        f'pista aparece en palabras de {primary["author"]}: "{primary["text"]}" '
        f'({primary["author"]}). Esta idea sugiere una postura inicial: que el valor de lo '
        f'que discutimos no es abstracto, sino que se prueba en cómo transforma la manera '
        f'en que pensamos y actuamos.'
    )

    if rest:
        contrast_lines = "; ".join(
            f'"{q["text"]}" ({q["author"]})' for q in rest
        )
        p2 = (
            f'Sin embargo, el debate no se cierra ahí. Otras voces matizan o tensionan esa '
            f'primera lectura: {contrast_lines}. Puestas en diálogo, estas citas no ofrecen '
            f'una respuesta única, sino un mapa de tensiones legítimas: cualquier postura que '
            f'tomemos frente a la pregunta original debe hacerse cargo de esa pluralidad, en '
            f'lugar de resolverla con una afirmación fácil.'
        )
    else:
        p2 = (
            f'No obstante, una sola fuente no basta para agotar el argumento. La cita de '
            f'{primary["author"]} abre la discusión más de lo que la cierra, y cualquier '
            f'conclusión firme requeriría más evidencia de la que mi base de datos ofrece '
            f'hoy sobre este matiz específico de la pregunta.'
        )

    return f"{p1}\n\n{p2}"


def generate_essay(question: str, quotes: list[dict]) -> dict:
    """
    Devuelve {"essay": str, "has_sources": bool, "sources": list[dict]}
    """
    if not quotes:
        return {"essay": NO_SOURCES_MESSAGE, "has_sources": False, "sources": []}

    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            essay = _generate_with_claude(question, quotes)
        except Exception as exc:  # fallback silencioso si la API falla
            print(f"[generator] fallo llamando a Claude, uso fallback: {exc}")
            essay = _generate_fallback(question, quotes)
    else:
        essay = _generate_fallback(question, quotes)

    return {"essay": essay, "has_sources": True, "sources": quotes}
