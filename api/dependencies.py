
from services.answer_service import generate_answer
from services.document_service import process_document


def get_answer_service():
    return generate_answer


def get_document_service():
    return process_document
