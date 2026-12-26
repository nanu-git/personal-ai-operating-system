
import asyncio
import json

from services.orchestrator_service import handle_request


async def main():

    # Use one ID to maintain the same conversation
    conversation_id = "test_chat_001"

    # First request
    first_question = "List my uploaded documents."

    print("\n===== FIRST REQUEST =====")

    first_result = await handle_request(
        first_question,
        conversation_id
    )

    print("Selected tool:", first_result["selected_tool"])
    print(first_result["result"])

    # Follow-up request using previous context
    second_question = "Tell me more about the first one."

    print("\n===== FOLLOW-UP REQUEST =====")

    second_result = await handle_request(
        second_question,
        conversation_id
    )

    print("Selected tool:", second_result["selected_tool"])
    print(second_result["result"])

    # Display the stored conversation history
    from services.conversation_service import conversation_manager

    print("\n===== COMPLETE CONVERSATION HISTORY =====")

    history = conversation_manager.get_history(conversation_id)

    for message in history:
        print(f"\n{message['role'].upper()}:")
        print(message["content"])


if __name__ == "__main__":

    # Run the conversation flow
    asyncio.run(main())
