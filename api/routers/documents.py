
import logging
import os
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from api.dependencies import get_document_service
from api.schemas.document import DocumentUploadResponse
from core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    document_service=Depends(get_document_service),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed.",
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_path = temp_file.name
            total_size = 0

            while chunk := file.file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > settings.max_upload_size:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "File exceeds the maximum upload size of "
                            f"{settings.max_upload_size // (1024 * 1024)} MB."
                        ),
                    )

                temp_file.write(chunk)

        with open(temp_path, "rb") as pdf_file:
            pdf_header = pdf_file.read(5)

        if not pdf_header.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid PDF.",
            )

        document_data = document_service(temp_path)

        if not document_data:
            raise HTTPException(
                status_code=422,
                detail="Could not extract text from this PDF.",
            )

        return DocumentUploadResponse(
            message="PDF uploaded and processed successfully!",
            document_id=document_data["document_id"],
            file_name=document_data["file_name"],
            page_count=len(document_data["pages"]),
            chunk_count=document_data["chunk_count"],
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("PDF processing failed")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the PDF.",
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        file.file.close()
