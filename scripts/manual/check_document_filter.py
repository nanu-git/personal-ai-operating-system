
from services.search_service import search_documents

# ID of the first uploaded policy document
document_id = "7422e00d-2b17-474c-8181-36018e7c249a"

# Search only within this particular PDF
results = search_documents(
    question="What is the room rent limit?",
    results_count=5,
    document_id=document_id
)

print("\n===== DOCUMENT-SPECIFIC SEARCH =====")
print("Results found:", len(results))

for result in results:

    print("\nFile:", result["metadata"].get("file_name"))
    print("Page:", result["metadata"].get("page_number"))
    print("Distance:", result["distance"])
    print("Content:", result["document"][:300])
