import asyncio
from services.orchestrator_service import handle_request


async def main():
    conversation_id = "continuity-test"

    # First request: list uploaded documents
    first = await handle_request(
        "Show all my uploaded documents",
        conversation_id
    )

    print("\nFIRST REQUEST")
    print("Selected tool:", first["selected_tool"])

    # Second request: refer to the first listed document
    second = await handle_request(
        "Summarize the first one",
        conversation_id
    )
    print("\nSECOND REQUEST")
    print("Selected tool:", second["selected_tool"])
    print("Document reference:", second["document_reference"])

    print("\nSUMMARY RESULT")
    print(second["result"][:500])


if __name__ == "__main__":
        asyncio.run(main())