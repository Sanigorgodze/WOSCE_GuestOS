import chromadb
import hashlib

from functools import lru_cache

from config import BASE_DIR, EMBED_MODEL, DEMO_OFFLINE

from rag.retriever import (
    documents,
    embeddings,
    retrieve as original_retrieve
)


CHROMA_PATH = BASE_DIR / "data" / "chroma_db"

# Separate collections for different embedding models
MODEL_KEY = hashlib.sha256(
    EMBED_MODEL.encode()
).hexdigest()[:12]

COLLECTION_NAME = f"restaurant_menu_{MODEL_KEY}"


# Initialize ChromaDB
@lru_cache(maxsize=1)
def get_collection():

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )

    return collection


# Store or update menu documents
def index_menu():

    collection = get_collection()

    docs = documents()

    # Generate a unique ID for each document
    menu = {
        hashlib.sha256(doc.encode()).hexdigest(): doc
        for doc in docs
    }

    # Retrieve existing document IDs
    existing_ids = set(
        collection.get(include=[])["ids"]
    )

    # Find documents that are not indexed
    new_ids = [
        doc_id for doc_id in menu
        if doc_id not in existing_ids
    ]

    # Process documents in batches
    batch_size = 100

    for start in range(0, len(new_ids), batch_size):

        batch_ids = new_ids[start:start + batch_size]

        batch_docs = [
            menu[doc_id]
            for doc_id in batch_ids
        ]

        vectors = embeddings().embed_documents(
            batch_docs
        )

        collection.upsert(
            ids=batch_ids,
            documents=batch_docs,
            embeddings=vectors
        )

    # Remove outdated or deleted menu documents
    removed_ids = list(
        existing_ids - set(menu)
    )

    for start in range(0, len(removed_ids), batch_size):

        collection.delete(
            ids=removed_ids[start:start + batch_size]
        )

    print(f"Indexed documents: {collection.count()}")


# Retrieve relevant documents
def retrieve(query):

    # Preserve existing offline functionality
    if DEMO_OFFLINE:
        return original_retrieve(query)

    collection = get_collection()

    count = collection.count()

    if count == 0:
        return []

    query_vector = embeddings().embed_query(query)

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(3, count),
        include=["documents", "distances"]
    )

    return results["documents"][0]


# Interactive test
if __name__ == "__main__":

    index_menu()

    while True:

        query = input("\nSearch menu: ")

        if query.lower() == "exit":
            break

        results = retrieve(query)

        print("\nRetrieved documents:\n")

        for index, document in enumerate(results, start=1):

            print(f"{index}. {document}")