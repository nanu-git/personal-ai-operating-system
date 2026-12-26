
# Import our semantic-search function
from services.search_service import search_documents

# # Ask a question about the health insurance policy
# question = "What is the room rent limit in this policy?"

# Ask using more specific wording to help semantic search
question = "What are the maximum daily room rent limits for a normal room and ICU?"

# Retrieve the 3 most relevant chunks
results = search_documents(question, results_count=3)

# Display the retrieved chunks
print("\n===== SEMANTIC SEARCH RESULTS =====")

for index, chunk in enumerate(results["documents"][0], start=1):

    # Display the matching text
    print(f"\nResult {index}:")
    print(chunk)

    # Display the metadata associated with the chunk
    print("Metadata:", results["metadatas"][0][index - 1])

    # Display how similar each result is to the question
    print("Distance:", results["distances"][0][index - 1])
