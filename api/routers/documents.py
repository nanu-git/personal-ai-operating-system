
import logging
import os
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from api.dependencies import get_document_service
from api.rate_limiter import upload_rate_limiter
from api.schemas.document import DocumentUploadResponse
from api.security import require_api_key
from core.config import settings
from services.document_service import delete_document as delete_document_service
from services.document_service import list_documents as list_documents_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"],
                   dependencies=[Depends(require_api_key)])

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

        temp_dir = tempfile.mkdtemp(prefix="paios-upload-")
        temp_path = os.path.join(temp_dir, os.path.basename(filename))
        with open(temp_path, "wb") as temp_file:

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

        duplicate = bool(document_data.get("duplicate"))
        return DocumentUploadResponse(
            message=(
                "This PDF was already uploaded; returning the existing "
                "document." if duplicate
                else "PDF uploaded and processed successfully!"
            ),
            document_id=document_data["document_id"],
            file_name=document_data["file_name"],
            page_count=document_data.get(
                "page_count", len(document_data.get("pages", []))),
            chunk_count=document_data["chunk_count"],
            duplicate=duplicate,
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
                os.rmdir(os.path.dirname(temp_path))
        except OSError:
            logger.exception("Failed to remove temporary upload file")
        finally:
            file.file.close()


@router.get("")
def get_documents():
    documents = list_documents_service()
    return {"total_documents": len(documents), "documents": documents}


@router.delete("/{document_id}")
def remove_document(document_id: str, confirm: bool = Query(default=False)):
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Pass ?confirm=true to delete this document.")
    try:
        deleted = delete_document_service(document_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"success": True, "document_id": document_id}
