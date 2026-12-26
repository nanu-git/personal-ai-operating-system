
import asyncio

from services.orchestrator_service import handle_request


async def main():

    # Use a fixed ID to test whether history survives restarts
    conversation_id = "persistent-orchestrator-test"

    # First request
    first = await handle_request(
        "My favourite learning project is my Personal AI Operating System.",
        conversation_id
    )

    print("\nFIRST REQUEST:")
    print("Selected tool:", first["selected_tool"])

    # Second request: check whether the assistant can use context
    second = await handle_request(
        "What did I just tell you about my favourite project?",
        conversation_id
    )

    print("\nSECOND REQUEST:")
    print("Selected tool:", second["selected_tool"])
    print("Result:", second["result"])


if __name__ == "__main__":
    asyncio.run(main())
