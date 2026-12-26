
import json

from services.summarization_service import summarize_document


# ID of the first uploaded policy PDF
document_id = "7422e00d-2b17-474c-8181-36018e7c249a"


# Generate a complete document overview
result = summarize_document(document_id)


print("\n===== DOCUMENT SUMMARY =====")

# Display the complete result
print(
    json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    )
)
