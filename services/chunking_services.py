
def create_chunks(pages, chunk_size=200, overlap=40):
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be an integer.")

    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise TypeError("overlap must be an integer.")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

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

            # Stop when this chunk reaches the end of the page
            if end >= len(words):
                break

            # Move forward, keeping some words overlapping
            start += chunk_size - overlap

    # Return all generated chunks
    return chunks
