"""Command-line entry point.

Uses the same services as the API and MCP server (orchestrator,
memory_service, document_service) instead of talking to ChromaDB
directly, so memories always carry metadata and chat keeps history.

Requires Ollama and the MCP server running for chat:
    python -m mcp_server.server   # terminal 1
    python main.py                # terminal 2
"""

import asyncio
import json

from services.document_service import list_documents, process_document
from services.memory_service import save_memory
from services.orchestrator_service import handle_request


def main():
    print("\n===== PERSONAL AI OPERATING SYSTEM =====")
    while True:
        print("\n1. Chat (documents, memories, Career Agent)")
        print("2. Save a memory")
        print("3. Upload and process a PDF")
        print("4. List documents")
        print("5. Exit")
        choice = input("Choose an option (1/2/3/4/5): ").strip()

        if choice == "1":
            message = input("You: ").strip()
            if not message:
                continue
            try:
                result = asyncio.run(handle_request(message))
            except Exception as error:
                print(f"Chat failed (is Ollama + MCP running?): {error}")
                continue
            try:
                parsed = json.loads(result["result"])
                print("\nAI:", parsed.get("answer", parsed))
                for source in parsed.get("sources", []):
                    print("Source:", source)
            except (ValueError, TypeError, AttributeError):
                print("\nAI:", result["result"])

        elif choice == "2":
            content = input("Tell me something to remember: ").strip()
            if not content:
                continue
            category = input("Category [general]: ").strip() or "general"
            saved = save_memory(content, category=category, source="cli")
            print(f"Saved. Memory ID: {saved['memory_id']}")

        elif choice == "3":
            file_path = input("Enter the PDF file path: ").strip()
            try:
                document_data = process_document(file_path)
            except FileNotFoundError:
                print("File not found.")
                continue
            if not document_data:
                print("No extractable text found in this PDF.")
            elif document_data.get("duplicate"):
                print(
                    "Already uploaded as document "
                    f"{document_data['document_id']} "
                    f"({document_data['file_name']})."
                )
            else:
                print(
                    f"Processed {document_data['file_name']}: "
                    f"{document_data['page_count']} pages, "
                    f"{document_data['chunk_count']} chunks. "
                    f"ID: {document_data['document_id']}"
                )

        elif choice == "4":
            documents = list_documents()
            if not documents:
                print("No documents uploaded yet.")
            for doc in documents:
                print(
                    f"- {doc['file_name']} "
                    f"({doc['page_count']} pages, "
                    f"{doc['chunk_count']} chunks) "
                    f"[{doc['document_id']}]"
                )

        elif choice == "5":
            print("Bye!")
            break
        else:
            print("Invalid choice. Please select 1-5.")


if __name__ == "__main__":
    main()
