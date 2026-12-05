
import chromadb

# Create a persistent ChromaDB client
chroma_client = chromadb.PersistentClient(
    path="storage/chroma_db"
)

# Create or open the personal memory collection
memory_collection = chroma_client.get_or_create_collection(
    name="personal_memories"
)

# Create or open the document chunks collection
document_collection = chroma_client.get_or_create_collection(
    name="document_chunks"
)
