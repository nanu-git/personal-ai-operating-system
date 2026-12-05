from docling.document_converter import DocumentConverter

# Create the converter once instead of loading it for every PDF
converter = DocumentConverter()


def extract_text_from_pdf(file_path):
    # Try to open and process the PDF safely
    try:
        # Convert the PDF using Docling
        result = converter.convert(file_path)

        # Get the structured document
        document = result.document

        extracted_pages = []

        # Get all available page numbers in sorted order
        page_numbers = sorted(
            document.pages.keys(),
            key=int
        )

        # Extract Markdown separately for each page
        for page_number in page_numbers:

            page_text = document.export_to_markdown(
                page_no=int(page_number)
            )

            # Warn if no extractable text exists
            if not page_text.strip():
                print(f"Warning: No text found on page {page_number}")

            # Store page number and extracted text
            extracted_pages.append({
                "page_number": int(page_number),
                "text": page_text
            })

        return extracted_pages

    except Exception as error:
        # Display the error instead of crashing silently
        print(f"Error while processing PDF: {error}")
        return None