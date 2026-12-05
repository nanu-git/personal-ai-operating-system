
from docling.document_converter import DocumentConverter

# Path to the Group Health Insurance Policy PDF
pdf_path = "storage/original_files/232f3678-1443-4dc8-a7aa-e8e9b0a6b162_GROUP_HEALTH_INSURANCE_Policy_Wording_KEN_505f0ad0e0.pdf"

# Initialize Docling
converter = DocumentConverter()

print("Processing Group Health Insurance Policy...")

# Convert PDF into a structured document
result = converter.convert(pdf_path)

# Export extracted content as Markdown
markdown_text = result.document.export_to_markdown()

# Save the complete extracted content to a Markdown file
output_path = "storage/processed/docling_policy_output.md"

with open(output_path, "w", encoding="utf-8") as file:
    file.write(markdown_text)

print("\n===== EXTRACTION COMPLETED =====")
print(f"Extracted characters: {len(markdown_text)}")
print(f"Saved output to: {output_path}")

# Display the first 3000 characters for initial inspection
print("\n===== EXTRACTION PREVIEW =====\n")
print(markdown_text[:3000])
