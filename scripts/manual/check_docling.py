
from docling.document_converter import DocumentConverter

# Path to the Group Health Insurance Policy PDF
import os, sys
pdf_path = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PAIOS_SAMPLE_PDF", "sample.pdf")

# Initialize Docling
converter = DocumentConverter()

print("Processing Group Health Insurance Policy...")

# Convert PDF into a structured document
result = converter.convert(pdf_path)

# Export extracted content as Markdown
markdown_text = result.document.export_to_markdown()

# Save the complete extracted content to a Markdown file
output_path = "storage/processed/docling_output.md"

with open(output_path, "w", encoding="utf-8") as file:
    file.write(markdown_text)

print("\n===== EXTRACTION COMPLETED =====")
print(f"Extracted characters: {len(markdown_text)}")
print(f"Saved output to: {output_path}")

# Display the first 3000 characters for initial inspection
print("\n===== EXTRACTION PREVIEW =====\n")
print(markdown_text[:3000])
