from services.vector_store import VectorStore

store = VectorStore(
    db_path="./chroma_db",
    collection_name="document_collection"
)

print("Total chunks:", store.collection.count())

data = store.collection.get(
    include=["documents", "metadatas"]
)

for i in range(min(10, len(data["ids"]))):
    print("\n------------------------------")
    print("ID:", data["ids"][i])
    print("METADATA:", data["metadatas"][i])
    print("TEXT:", data["documents"][i][:300])