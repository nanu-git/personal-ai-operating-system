
import asyncio

from mcp import Client


async def main():

    # Connect to our local MCP server
    async with Client(__import__("core.config", fromlist=["settings"]).settings.mcp_url) as client:

        # TEST 1: Display all registered MCP tools
        print("\n===== AVAILABLE MCP TOOLS =====")

        tools = await client.list_tools()

        for tool in tools.tools:
            print("-", tool.name)

        # TEST 2: Test document listing
        print("\n===== TESTING DOCUMENT LIST =====")

        result = await client.call_tool(
            "list_documents",
            {}
        )
        print(result)

        # TEST 3: Test knowledge search
        print("\n===== TESTING KNOWLEDGE SEARCH =====")

        result = await client.call_tool(
            "search_knowledge",
            {
                "question": "What is the exclusion for refractive error?",
                "results_count": 5
            }
        )
        print(result)

        # TEST 4: Test AI answer
        print("\n===== TESTING AI ANSWER =====")

        result = await client.call_tool(
            "ask_question",
            {
                "question": "What is the exclusion for refractive error?"
            }
        )
        print(result)

        # TEST 5: Test document summarization
        print("\n===== TESTING DOCUMENT SUMMARIZATION =====")

        result = await client.call_tool(
            "summarize_document",
            {
                "document_id": "7422e00d-2b17-474c-8181-36018e7c249a"
            }
        )
        print(result)

        # TEST 6: Test conversation listing
        print("\n===== TESTING CONVERSATION LIST =====")

        result = await client.call_tool(
            "list_conversations",
            {
                "limit": 20
            }
        )
        print(result)

        # TEST 7: Test conversation retrieval
        print("\n===== TESTING CONVERSATION RETRIEVAL =====")

        result = await client.call_tool(
            "get_conversation",
            {
                "conversation_id": "persistent-orchestrator-test"
            }
        )
        print(result)


        # TEST 8: Test conversation renaming
        print("\n===== TESTING CONVERSATION RENAMING =====")

        # Rename an existing temporary test conversation
        result = await client.call_tool(
            "rename_conversation",
            {
                "conversation_id": "sqlite-test",
                "new_title": "MCP Rename Test"
            }
        )
        print(result)

        # Verify the updated title through conversation retrieval
        print("\n===== VERIFYING RENAMED CONVERSATION =====")

        result = await client.call_tool(
            "get_conversation",
            {
                "conversation_id": "sqlite-test"
            }
        )
        print(result)


if __name__ == "__main__":
    asyncio.run(main())
