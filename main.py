
import requests
import chromadb
import uuid

# Import the document processing function
from services.document_service import process_document
# Import the unified answer service
from services.answer_service import generate_answer

# ----------------------------------
# 1. Connect to Qwen3 through Ollama
# ----------------------------------

# Local Ollama API address
url = "http://localhost:11434/api/chat"

#
# ----------------------------------
# 2. Connect to ChromaDB
# ----------------------------------

# Create a persistent ChromaDB client
chroma_client = chromadb.PersistentClient(
    path="storage/chroma_db"
)

# Create or open our personal memory collection
memory_collection = chroma_client.get_or_create_collection(
    name="personal_memories"
)

# Create or open a separate collection for PDF document content
document_collection = chroma_client.get_or_create_collection(
    name="document_chunks"
)

# ----------------------------------
# 3. Start the continuous assistant
# ----------------------------------

# Keep the assistant running until the user chooses to exit
while True:

    # Display the available options
    print("\n===== PERSONAL AI MEMORY ASSISTANT =====")
    print("1. Save a memory")
    print("2. Ask a question")
    print("3. Upload and process a PDF")
    print("4. Exit")

    # Ask the user to select an option
    choice = input("Choose an option (1/2/3/4): ")

    # ----------------------------------
    # OPTION 1: SAVE A MEMORY
    # ----------------------------------

    if choice == "1":

        # Ask the user what they want the assistant to remember
        user_memory = input("Tell me something to remember: ")

        # Generate a unique ID for this memory
        memory_id = str(uuid.uuid4())

        # Save the memory in ChromaDB
        memory_collection.add(
            ids=[memory_id],
            documents=[user_memory]
        )

        # Confirm that the memory was saved
        print("Your memory has been saved successfully!")

        # ----------------------------------
    # OPTION 2: ASK A QUESTION
    # ----------------------------------

    elif choice == "2":

        # Ask the user a question about any stored information
        user_question = input("Ask me anything: ")

        # Search both personal memories and uploaded documents
        result = generate_answer(user_question)

        # Display the generated answer
        print("\nAI Assistant:", result["answer"])

        # Display the sources used to generate the answer
        print("\n===== SOURCES =====")

        for source in result["sources"]:

            # Display PDF filename and page number
            if source["source_type"] == "document":
                print(
                    f"PDF: {source['file_name']} | "
                    f"Page: {source['page_number']}"
                )

            # Display personal memory source
            elif source["source_type"] == "memory":
                print("Source: Personal memory")


       # ----------------------------------
    # OPTION 3: UPLOAD AND PROCESS PDF
    # ----------------------------------

    elif choice == "3":

        # Ask the user for the PDF file location
        file_path = input("Enter the PDF file path: ")

        # Process the selected PDF
        document_data = process_document(file_path)

        # Check whether processing was successful
        if document_data:
            print("\nPDF processed successfully!")
            print("Document ID:", document_data["document_id"])
            print("File name:", document_data["file_name"])
            print("Number of pages:", len(document_data["pages"]))
        else:
            print("PDF processing failed.")

        # ----------------------------------
    # OPTION 4: EXIT
    # ----------------------------------

    elif choice == "4":

        # Stop the continuous loop
        print("Thank you for using your Personal AI Memory Assistant!")
        break

    # ----------------------------------
    # HANDLE INVALID OPTIONS
    # ----------------------------------

    else:

        # Handle invalid menu choices
        print("Invalid choice. Please select 1, 2, 3, or 4.")