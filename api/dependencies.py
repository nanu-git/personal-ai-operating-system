
from services.answer_service import generate_answer
from services.conversation_service import conversation_manager
from services.document_service import process_document


def get_answer_service():
    return generate_answer


def get_document_service():
    return process_document


def get_conversation_manager():
    return conversation_manager
