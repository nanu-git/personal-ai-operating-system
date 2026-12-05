
import os
import shutil
import uuid
import json

# Import the PDF text extraction function
from services.pdf_service import extract_text_from_pdf

# Import the function that divides PDF text into smaller chunks
from services.chunking_services import create_chunks

# Import the ChromaDB collection for storing document chunks
from database.chroma_db import document_collection


def process_document(file_path):

    # ----------------------------------
    # STEP 1: GENERATE DOCUMENT DETAILS
    # ----------------------------------

    # Generate a unique ID for this uploaded document
    document_id = str(uuid.uuid4())

    # Get the original PDF filename
    file_name = os.path.basename(file_path)

    # Define folders for storing original and processed files
    original_folder = "storage/original_files"
    processed_folder = "storage/processed"

    # Create folders if they do not already exist
    os.makedirs(original_folder, exist_ok=True)
    os.makedirs(processed_folder, exist_ok=True)

    # Create a unique filename to prevent overwriting existing PDFs
    saved_pdf_path = os.path.join(
        original_folder,
        f"{document_id}_{file_name}"
    )

    # Copy the uploaded PDF into project storage
    shutil.copy2(file_path, saved_pdf_path)

    # ----------------------------------
    # STEP 2: EXTRACT PDF CONTENT
    # ----------------------------------

    # Extract structured text from the saved PDF using Docling
    pages = extract_text_from_pdf(saved_pdf_path)

    # Stop processing if PDF extraction fails
    if pages is None:
        return None

    # ----------------------------------
    # STEP 3: DIVIDE TEXT INTO CHUNKS
    # ----------------------------------

    # Divide extracted page content into smaller text chunks
    chunks = create_chunks(
        pages,
        chunk_size=200,
        overlap=40
    )

    # ----------------------------------
    # STEP 4: GENERATE CHUNK IDS
    # ----------------------------------

    # Generate a unique ID for every chunk
    chunk_ids = [
        f"{document_id}_chunk_{index}"
        for index in range(len(chunks))
    ]

    # ----------------------------------
    # STEP 5: PREPARE CHUNK METADATA
    # ----------------------------------

    # Attach document information to every chunk
    chunk_metadata = [
        {
            # Unique ID shared by all chunks from this PDF
            "document_id": document_id,

            # Original filename of the uploaded PDF
            "file_name": file_name,

            # Original page number from the PDF
            "page_number": chunk["page_number"],

            # Position of this chunk within the document
            "chunk_index": index,

            # Identify the document format
            "document_type": "pdf"
        }
        for index, chunk in enumerate(chunks)
    ]

    # ----------------------------------
    # STEP 6: SAVE CHUNKS IN CHROMADB
    # ----------------------------------

    # Store extracted chunks and their metadata
    if chunks:

        document_collection.add(
            ids=chunk_ids,
            documents=[
                chunk["text"] for chunk in chunks
            ],
            metadatas=chunk_metadata
        )

    # Count the number of generated chunks
    chunk_count = len(chunks)

    # ----------------------------------
    # STEP 7: PREPARE DOCUMENT INFORMATION
    # ----------------------------------

    # Store document details and extracted pages
    document_data = {
        "document_id": document_id,
        "file_name": file_name,
        "document_type": "pdf",
        "original_path": saved_pdf_path,
        "pages": pages,
        "page_count": len(pages),
        "chunk_count": chunk_count
    }

    # ----------------------------------
    # STEP 8: SAVE PROCESSED DATA AS JSON
    # ----------------------------------

    # Create a unique JSON filename for this document
    processed_file_path = os.path.join(
        processed_folder,
        f"{document_id}.json"
    )

    # Save extracted document information as JSON
    with open(
        processed_file_path,
        "w",
        encoding="utf-8"
    ) as json_file:

        json.dump(
            document_data,
            json_file,
            ensure_ascii=False,
            indent=4
        )

    # ----------------------------------
    # STEP 9: RETURN DOCUMENT DETAILS
    # ----------------------------------

    # Return information about the processed document
    return document_data
