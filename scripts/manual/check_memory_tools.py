
import asyncio
import json

from mcp import Client


# Convert an MCP tool response into a Python dictionary.
def parse_response(result):
    for item in result.content:
        if hasattr(item, "text"):
            return json.loads(item.text)

    raise ValueError("MCP returned no readable text response.")


async def main():

    # Connect to the running local MCP server.
    async with Client(__import__("core.config", fromlist=["settings"]).settings.mcp_url) as client:

        memory_id = None

        try:
            # TEST 1: Verify that all memory tools are registered.
            print("\n===== TEST 1: AVAILABLE MEMORY TOOLS =====")

            tools = await client.list_tools()
            tool_names = [tool.name for tool in tools.tools]

            required_tools = [
                "save_memory",
                "search_memories",
                "get_memory",
                "update_memory",
                "delete_memory"
            ]

            for name in required_tools:
                assert name in tool_names, f"Missing MCP tool: {name}"
                print("Found:", name)

            # TEST 2: Save a temporary project memory.
            print("\n===== TEST 2: SAVE MEMORY =====")

            saved_result = await client.call_tool(
                "save_memory",
                {
                    "content": (
                        "MCP integration testing verifies "
                        "project memory metadata and retrieval."
                    ),
                    "category": "testing",
                    "source": "test_fixture",
                    "memory_type": "project",
                    "project_name": "PAIOS MCP Test"
                }
            )

            saved = parse_response(saved_result)
            assert saved.get("success") is True

            memory_id = saved["memory"]["memory_id"]

            print("Memory saved successfully.")
            print("Memory ID:", memory_id)
            print("Metadata:", saved["memory"]["metadata"])

            # TEST 3: Search using project metadata filters.
            print("\n===== TEST 3: SEARCH MEMORY =====")

            search_result = await client.call_tool(
                "search_memories",
                {
                    "query": "MCP integration testing project memory metadata retrieval",
                    "results_count": 5,
                    "memory_type": "project",
                    "category": "testing",
                    "project_name": "PAIOS MCP Test"
                }
            )

            search_data = parse_response(search_result)

            assert search_data["results_found"] >= 1
            assert any(
                item["memory_id"] == memory_id
                for item in search_data["results"]
            )

            print("Filtered memory search passed.")

            # TEST 4: Retrieve the saved memory by ID.
            print("\n===== TEST 4: GET MEMORY =====")

            get_result = await client.call_tool(
                "get_memory",
                {"memory_id": memory_id}
            )

            memory_data = parse_response(get_result)
            assert memory_data["success"] is True
            assert memory_data["memory"]["project_name"] == "PAIOS MCP Test"

            print("Memory retrieved successfully.")

            # TEST 5: Update the memory category.
            print("\n===== TEST 5: UPDATE MEMORY =====")

            update_result = await client.call_tool(
                "update_memory",
                {
                    "memory_id": memory_id,
                    "category": "validation"
                }
            )

            updated_data = parse_response(update_result)
            assert updated_data["success"] is True
            assert updated_data["memory"]["category"] == "validation"

            print("Memory category updated successfully.")

            # TEST 6: Delete the temporary memory.
            print("\n===== TEST 6: DELETE MEMORY =====")

            delete_result = await client.call_tool(
                "delete_memory",
                {"memory_id": memory_id}
            )

            deleted_data = parse_response(delete_result)
            assert deleted_data["success"] is True

            # Clear the ID so the cleanup block does not delete twice.
            memory_id = None

            print("Temporary memory deleted successfully.")

            print("\n===== ALL MCP MEMORY TESTS PASSED =====")

        finally:
            # Clean up the temporary record if an earlier test fails.
            if memory_id:
                await client.call_tool(
                    "delete_memory",
                    {"memory_id": memory_id}
                )
                print("\nTemporary test memory cleaned up.")


if __name__ == "__main__":
    asyncio.run(main())
