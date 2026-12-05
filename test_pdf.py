
# # Import our PDF extraction function.
# from services.pdf_service import extract_text_from_pdf
# from services.chunking_services import create_chunks

# # Test Docling on the actual group health insurance policy
# pdf_path = "storage/original_files/232f3678-1443-4dc8-a7aa-e8e9b0a6b162_GROUP_HEALTH_INSURANCE_Policy_Wording_KEN_505f0ad0e0.pdf"

# # Extract text from the PDF.
# pages = extract_text_from_pdf(pdf_path)

# # Create smaller chunks from the extracted PDF pages
# chunks = create_chunks(pages, chunk_size=50, overlap=10)

# # Display the total number of chunks
# print("\nTotal chunks:", len(chunks))

# # Display each chunk and its page number
# for index, chunk in enumerate(chunks, start=1):
#     print(f"\nChunk {index}")
#     print("Page number:", chunk["page_number"])
#     print("Text:", chunk["text"])

# # Display the extracted content page by page.
# for page in pages:
#     print(f"\n--- Page {page['page_number']} ---")
#     print(page["text"])

# # Display the complete extracted data structure
# print("\nComplete extracted data:")
# print(pages)

# # Get the extracted text from the first page
# first_page_text = pages[0]["text"]

# # Print only the policyholder information for now
# print("\nFirst page text:")
# print(first_page_text)

from services.pdf_service import extract_text_from_pdf

# Path of the actual Group Health Insurance Policy
pdf_path = "storage/original_files/232f3678-1443-4dc8-a7aa-e8e9b0a6b162_GROUP_HEALTH_INSURANCE_Policy_Wording_KEN_505f0ad0e0.pdf"

# Extract text page by page
extracted_pages = extract_text_from_pdf(pdf_path)

if extracted_pages:
    print("\n===== EXTRACTION SUMMARY =====")

    # Show total pages extracted
    print("Total pages:", len(extracted_pages))

    # Show the first page number and a short preview
    print("\nFirst page preview:")
    print(extracted_pages[0]["text"][:500])

    # Search for important policy terms
    keywords = [
        "refractive error",
        "room rent",
        "waiting period",
        "pre-existing disease",
        "exclusions"
    ]

    print("\n===== KEYWORD CHECK =====")

    for keyword in keywords:
        matching_pages = [
            page["page_number"]
            for page in extracted_pages
            if keyword.lower() in page["text"].lower()
        ]

        print(f"{keyword}: Pages {matching_pages}")