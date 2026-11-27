import json
from langchain_core.tools import tool
from retrieval import client, embeddings, doc_filter, get_store, COLLECTION
from llm import llm
from pathlib import Path
from retrieval import search_content   

UPLOAD_DIR = Path(__file__).resolve().parent / "uploaded_files"


def _get_chunks(filename: str, start_page=None, end_page=None):
    """Récupère tous les chunks d'un document, triés par page."""
    chunks, offset = [], None
    while True:
        points, offset = client.scroll(
            collection_name=COLLECTION,
            scroll_filter=doc_filter(filename),
            limit=100,
            offset=offset,
            with_payload=True,
        )
        chunks.extend(points)
        if offset is None:
            break

    chunks.sort(key=lambda p: p.payload["metadata"]["page"])
    if start_page is not None and end_page is not None:
        chunks = [
            p for p in chunks
            if start_page - 1 <= p.payload["metadata"]["page"] <= end_page - 1
        ]
    return [p.payload["page_content"] for p in chunks]


def _batches(texts, max_chars=8000):
    batch, size = [], 0
    for t in texts:
        if size + len(t) > max_chars and batch:
            yield "\n\n".join(batch)
            batch, size = [], 0
        batch.append(t)
        size += len(t)
    if batch:
        yield "\n\n".join(batch)



@tool
def get_page_num(filename: str):
    """Retourne le nombre de pages d'un document PDF.
    filename : nom du document (avec ou sans extension)."""
    points, _ = client.scroll(
        collection_name=COLLECTION,
        limit=1,
        scroll_filter=doc_filter(filename),
        with_payload=["metadata.total_pages"],
    )
    if not points:
        return "Aucun fichier qui porte ce nom"
    return points[0].payload["metadata"]["total_pages"]


@tool
def summarize(filename: str, start_page: int = None, end_page: int = None) -> str:
    """Résume un document PDF, en entier ou sur un intervalle de pages.
    filename : nom du document (avec ou sans extension).
    start_page, end_page : optionnels, numéros de pages (à partir de 1)."""
    texts = _get_chunks(filename, start_page, end_page)
    if not texts:
        return "Document introuvable ou aucune page dans cet intervalle."

    partials = [
        llm.invoke(f"Résume ce passage de cours en gardant les idées clés :\n\n{b}").content
        for b in _batches(texts)
    ]
    if len(partials) == 1:
        return partials[0]

    joined = "\n\n".join(partials)
    return llm.invoke(
        f"Fusionne ces résumés partiels en un seul résumé clair et structuré :\n\n{joined}"
    ).content


@tool
def quiz(filename: str, topic: str, n_questions: int = 5) -> str:
    """Génère un quiz à choix multiples sur un sujet d'un document PDF.
    filename : nom du document. topic : sujet du quiz. n_questions : nombre de questions."""
    docs = get_store().similarity_search(topic, k=5, filter=doc_filter(filename))
    if not docs:
        return "Document introuvable ou rien de pertinent sur ce sujet."

    context = "\n\n".join(d.page_content for d in docs)
    prompt = f"""À partir UNIQUEMENT du cours ci-dessous, crée {n_questions} questions à choix multiples.
Réponds uniquement avec du JSON valide, sans texte autour, de la forme :
{{"questions": [{{"question": "...", "options": ["A", "B", "C", "D"], "answer": "B", "explanation": "..."}}]}}

COURS :
{context}"""

    raw = llm.invoke(prompt).content.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        json.loads(raw)
        return raw
    except json.JSONDecodeError:
        return "Erreur : le quiz généré n'est pas un JSON valide, réessaie."



@tool
def search_course(filename: str, question: str) -> str:
    """Cherche dans le cours les passages utiles pour répondre à une question
    sur son contenu (définitions, explications, concepts).
    filename : nom du document. question : la question de l'étudiant."""
    file_path = UPLOAD_DIR / Path(filename).name
    if not file_path.is_file():
        return "Document introuvable."

    content = search_content(str(file_path), question)
    if content is None:
        return "Rien de pertinent dans le cours sur ce sujet."
    return content