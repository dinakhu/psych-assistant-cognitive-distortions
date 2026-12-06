# rag_engine.py
import os
import chromadb
from sentence_transformers import SentenceTransformer

# Используем мультиязычную модель для русского языка
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
client = chromadb.PersistentClient(path="data/chroma_db")
collection = client.get_or_create_collection(name="burnout_docs")

def build_database():
    """Читает документы, режет на чанки и сохраняет в базу."""
    docs_dir = "data/documents"
    if not os.path.exists(docs_dir):
        return "Папка data/documents не найдена."
        
    documents = []
    metadatas = []
    ids = []
    
    for filename in os.listdir(docs_dir):
        if filename.endswith(".txt"):
            with open(os.path.join(docs_dir, filename), "r", encoding="utf-8") as f:
                text = f.read()
                # Простое разбиение на чанки по 500 символов
                chunks = [text[i:i+500] for i in range(0, len(text), 500)]
                for i, chunk in enumerate(chunks):
                    documents.append(chunk)
                    metadatas.append({"source": filename})
                    ids.append(f"{filename}_{i}")
                    
    if not documents:
        return "Документы не найдены."
        
    # Создаем эмбеддинги и сохраняем
    embeddings = model.encode(documents).tolist()
    collection.add(
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    return f"База создана! Загружено {len(documents)} чанков."

def search_documents(query: str, n_results: int = 2) -> str:
    """Ищет самые релевантные чанки в базе."""
    if collection.count() == 0:
        return "База данных пуста. Сначала запустите создание базы."
        
    query_embedding = model.encode([query]).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=n_results
    )
    
    if not results['documents'] or not results['documents'][0]:
        return "Ничего не найдено."
        
    found_texts = []
    for i, doc in enumerate(results['documents'][0]):
        source = results['metadatas'][0][i]['source']
        found_texts.append(f"[Источник: {source}]\n{doc}")
        
    return "\n\n---\n\n".join(found_texts)