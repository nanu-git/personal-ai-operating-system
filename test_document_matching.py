import asyncio
from services.orchestrator_service import handle_request


async def main():
    conversation_id = "document-matching-test"

    # First request: ask for a policy summary
    first = await handle_request(
        "Summarize my health insurance policy",
        conversation_id
    )

    print("\nFIRST REQUEST:")
    print(first["result"])

    # Second request: clarify which document to summarize
    second = await handle_request(
        "Summarize the first document",
        conversation_id
    )

    print("\nSECOND REQUEST:")
    print("Selected tool:", second["selected_tool"])
    print("Document reference:", second["document_reference"])
    print("Result:", second["result"][:500])


if __name__ == "__main__":
    asyncio.run(main())