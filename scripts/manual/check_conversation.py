
from services.conversation_service import conversation_manager


# Create a new conversation
conversation_manager.create_conversation("chat_001")

# Store the first user message
conversation_manager.add_message(
    "chat_001",
    "user",
    "List my uploaded documents."
)

# Store the assistant response
conversation_manager.add_message(
    "chat_001",
    "assistant",
    "I found 4 documents."
)

# Store a follow-up question
conversation_manager.add_message(
    "chat_001",
    "user",
    "Tell me more about the first one."
)

# Retrieve the complete conversation
history = conversation_manager.get_history("chat_001")

print("\n===== CONVERSATION HISTORY =====")

for message in history:
    print(f"{message['role']}: {message['content']}")
