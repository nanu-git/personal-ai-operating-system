
# Import our answer-generation function
from services.answer_service import generate_answer

question = "What expenses are covered under hospitalisation benefits?"

# Generate an answer using ChromaDB and Qwen3
result = generate_answer(question)

# Display the AI-generated answer
print("\n===== AI GENERATED ANSWER =====")
print(result["answer"])

# Display the source information
print("\n===== SOURCES =====")

# Go through each source and display its filename and page number
for source in result["sources"]:
    print(f"File: {source['file_name']}")
    print(f"Page: {source['page_number']}")
