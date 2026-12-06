
import logging
import os
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from api.dependencies import get_document_service
from api.rate_limiter import upload_rate_limiter
from api.schemas.document import DocumentUploadResponse
from core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])

PDF_SIGNATURE = b"%PDF-"
PDF_HEADER_CHECK_SIZE = 1024
UPLOAD_CHUNK_SIZE = 1024 * 1024
MAX_FILENAME_LENGTH = 255


@router.post("/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    document_service=Depends(get_document_service),
    _: None = Depends(upload_rate_limiter),
):
    filename = (file.filename or "").strip()

    if (
        not filename
        or len(filename) > MAX_FILENAME_LENGTH
        or "\x00" in filename
        or not filename.lower().endswith(".pdf")
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename. Only PDF files are allowed.",
        )

    temp_path = None

    try:
        pdf_header = bytearray()
        total_size = 0

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf",
        ) as temp_file:
            temp_path = temp_file.name

            while chunk := file.file.read(UPLOAD_CHUNK_SIZE):
                total_size += len(chunk)

                if total_size > settings.max_upload_size:
                    max_size_mb = (
                        settings.max_upload_size / (1024 * 1024)
                    )

                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "File exceeds the maximum upload size of "
                            f"{max_size_mb:g} MB."
                        ),
                    )

                if len(pdf_header) < PDF_HEADER_CHECK_SIZE:
                    remaining = PDF_HEADER_CHECK_SIZE - len(pdf_header)
                    pdf_header.extend(chunk[:remaining])

                temp_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        if PDF_SIGNATURE not in pdf_header:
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
        try:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            logger.exception("Failed to remove temporary upload file")
        finally:
            file.file.close()
