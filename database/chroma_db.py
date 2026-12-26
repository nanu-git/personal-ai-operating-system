import chromadb

from core.config import settings

settings.chroma_dir.mkdir(parents=True, exist_ok=True)

# Absolute path from settings: independent of the working directory.
chroma_client = chromadb.PersistentClient(path=str(settings.chroma_dir))

memory_collection = chroma_client.get_or_create_collection(
    name="personal_memories"
)

document_collection = chroma_client.get_or_create_collection(
    name="document_chunks"
)
