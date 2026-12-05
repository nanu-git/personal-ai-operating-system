
import os
import shutil
import tempfile

from fastapi import FastAPI, UploadFile, File, HTTPException

# Import our existing PDF processing function
from services.document_service import process_document
# Import our existing RAG answer-generation function
from services.answer_service import generate_answer


# Create the FastAPI application
app = FastAPI(
    title="Personal AI Memory Assistant",
    description="A local AI assistant for personal memories and documents",
    version="1.0.0"
)


# Home route to check whether the API is running
@app.get("/")
def home():
    return {
        "message": "Personal AI Memory Assistant API is running!"
    }


# API endpoint to upload and process a PDF
@app.post("/upload")
def upload_document(file: UploadFile = File(...)):

    # Check whether the uploaded file has a PDF extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    # Create a temporary file to hold the uploaded PDF
    temp_path = None

    try:
        # Create a temporary PDF file on disk
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as temp_file:

            temp_path = temp_file.name

            # Copy the uploaded PDF into the temporary file
            shutil.copyfileobj(file.file, temp_file)

        # Check the PDF file signature
        with open(temp_path, "rb") as pdf_file:
            if not pdf_file.read(5).startswith(b"%PDF-"):
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded file is not a valid PDF."
                )

        # Process the PDF using our existing RAG pipeline
        document_data = process_document(temp_path)

        # Check whether document processing was successful
        if not document_data:
            raise HTTPException(
                status_code=422,
                detail="Could not extract text from this PDF."
            )

        # Return document details without exposing all extracted text
        return {
            "message": "PDF uploaded and processed successfully!",
            "document_id": document_data["document_id"],
            "file_name": document_data["file_name"],
            "page_count": len(document_data["pages"]),
            "chunk_count": document_data["chunk_count"]
        }

    except HTTPException:
        raise

    except Exception as error:
        print("PDF processing error:", error)

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the PDF."
        )

    finally:
        # Delete the temporary file after processing
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        # Close the uploaded file
        file.file.close()


from pydantic import BaseModel


# Define the structure of the question sent by the user
class QuestionRequest(BaseModel):
    question: str


# API endpoint to ask questions about uploaded documents
@app.post("/ask")
def ask_question(request: QuestionRequest):

    # Remove unnecessary spaces from the question
    question = request.question.strip()

    # Reject an empty question
    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        # Search ChromaDB and generate an answer using Qwen3
        result = generate_answer(question)

        # Return the answer and its source information
        return {
            "question": question,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except Exception as error:
        print("Question answering error:", error)

        raise HTTPException(
            status_code=500,
            detail="An error occurred while generating the answer."
        )
