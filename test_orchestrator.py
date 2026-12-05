
import asyncio
import json

from services.orchestrator_service import handle_request


async def main():

    # Ask the complete system a natural-language question
    user_request = "What is the exclusion for refractive error?"

    print("\n===== USER REQUEST =====")
    print(user_request)

    # Let Qwen choose a tool and MCP execute it
    result = await handle_request(user_request)

    print("\n===== ORCHESTRATOR DECISION =====")
    print("Selected tool:", result["selected_tool"])
    print("Reason:", result["reason"])

    print("\n===== TOOL RESULT =====")

    # Format the returned JSON if possible
    try:
        parsed_result = json.loads(result["result"])
        print(json.dumps(parsed_result, indent=2))
    except json.JSONDecodeError:
        print(result["result"])


if __name__ == "__main__":

    # Run the asynchronous orchestrator
    asyncio.run(main())
