from pathlib import Path
import unicodedata

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models

QDRANT_URL = "http://localhost:6333"
COLLECTION = "ai_tutor"
SCORE_THRESHOLD = 0.35

client = QdrantClient(url=QDRANT_URL)

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


def normalize(name: str) -> str:
    name = Path(name.strip()).stem
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = name.casefold()
    name = name.replace("_", " ").replace("-", " ")
    name = " ".join(name.split())
    return name


def doc_filter(filename: str) -> models.Filter:
    return models.Filter(must=[
        models.FieldCondition(
            key="metadata.normalized_file_name",
            match=models.MatchValue(value=normalize(filename)),
        )
    ])


def is_ingested(file_path: str) -> bool:
    if not client.collection_exists(collection_name=COLLECTION):
        return False
    n = client.count(
        collection_name=COLLECTION,
        count_filter=models.Filter(must=[
            models.FieldCondition(
                key="metadata.normalized_file_name",
                match=models.MatchValue(value=normalize(Path(file_path).name)),
            )
        ]),
    )
    return n.count > 0


def ingestion(file_path: str):
    pages = PyPDFLoader(str(file_path)).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = splitter.split_documents(pages)

    for chunk in chunks:
        file = Path(chunk.metadata["source"])
        chunk.metadata["filename"] = file.stem
        chunk.metadata["normalized_file_name"] = normalize(file.name)

    return QdrantVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        url=QDRANT_URL,
        collection_name=COLLECTION,
    )


def get_store() -> QdrantVectorStore:
    return QdrantVectorStore.from_existing_collection(
        collection_name=COLLECTION,
        embedding=embeddings,
        url=QDRANT_URL,
    )


def search(vector_store, user_input: str, file_path: str, k: int = 3):
    return vector_store.similarity_search_with_score(
        user_input, k=k, filter=doc_filter(Path(file_path).name)
    )


def addition_chunks(results) -> str:
    return "\n\n".join(doc.page_content for doc, _score in results)


def search_content(file_path: str, user_input: str):
    if not is_ingested(file_path):
        ingestion(file_path)

    results = search(get_store(), user_input, file_path)

    if not results or results[0][1] < SCORE_THRESHOLD:
        return None
    return addition_chunks(results)