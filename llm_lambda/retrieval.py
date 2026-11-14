from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from pathlib import Path
from langchain_qdrant import QdrantVectorStore
import numpy as np
from qdrant_client import QdrantClient, models


client = QdrantClient(url="http://localhost:6333")
QDRANT_URL = "http://localhost:6333"


file_path = "C:/Users/LENOVO/AI-Tutor-Agent/test.pdf"
user_input ="quelle age a tu?"




embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2")



def ingestion(file_path):
    reader = PyPDFLoader(Path(file_path))   
    pages = reader.load()
    # print(pages[0].metadata)

    split_text = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)

    text = split_text.split_documents(pages)


    vector_store = QdrantVectorStore.from_documents(
            
            documents=text,
            embedding=embeddings,
            url=QDRANT_URL,
            collection_name="ai_tutor",
        )
    
    return vector_store




def search(vector_store, user_input):
    similarity = vector_store.similarity_search_with_score(user_input, k=3)

    return similarity



def addition_chunks(s):
    textes = []
    for i in range(len(s)):
        textes.append(s[i][0].page_content)
    return "\n\n".join(textes) 



def search_content(file_path,user_input) :
    if client.collection_exists(collection_name="ai_tutor"):
        n = client.count(
            collection_name="ai_tutor",
            count_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="metadata.source",
                        match=models.MatchValue(value=str(Path(file_path))),
                    ),
                ]
            ),
        )

        if n.count > 0:
            vector_store = QdrantVectorStore.from_existing_collection(
                collection_name="ai_tutor",
                embedding=embeddings,
                url=QDRANT_URL,
            )
            similarity = search(vector_store, user_input)

            if similarity[0][1] < 0.35:
                return None
            else:
                content = addition_chunks(similarity)
        else:
            var = ingestion(file_path)
            similarity = search(var, user_input)
            content = addition_chunks(similarity)
    else:
        var = ingestion(file_path)
        similarity = search(var, user_input)
        content = addition_chunks(similarity)
    return content



