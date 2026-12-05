
def create_chunks(pages, chunk_size=200, overlap=40):
    # Store all generated chunks here
    chunks = []

    # Process each PDF page separately
    for page in pages:

        # Get the extracted text and page number
        page_text = page["text"]
        page_number = page["page_number"]

        # Skip pages that contain no text
        if not page_text.strip():
            continue

        # Split the text into words
        words = page_text.split()

        # Start dividing the words into smaller pieces
        start = 0

        while start < len(words):

            # Calculate where the current chunk ends
            end = start + chunk_size

            # Extract the words for this chunk
            chunk_text = " ".join(words[start:end])

            # Save the chunk along with its page number
            chunks.append({
                "text": chunk_text,
                "page_number": page_number
            })

            # Move forward, keeping some words overlapping
            start += chunk_size - overlap

    # Return all generated chunks
    return chunks
