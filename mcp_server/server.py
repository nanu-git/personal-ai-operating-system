
import json

# Import the official MCP SDK v2 server
from mcp.server import MCPServer

# Import our existing ChromaDB document collection
from core.config import settings
from services.answer_service import generate_answer
from services.conversation_service import conversation_manager
from services.document_service import delete_document as delete_document_service
from services.document_service import list_documents as list_documents_service
from services.memory_service import delete_memory as delete_memory_service
from services.memory_service import get_memory as get_memory_service

# Import the shared personal memory service
from services.memory_service import save_memory as save_memory_service
from services.memory_service import search_memories as search_memories_service
from services.memory_service import update_memory as update_memory_service

# Import existing search and answer services
from services.search_service import search_documents

# Import the document summarization service
# Use an alias to avoid a naming conflict with the MCP tool
from services.summarization_service import summarize_document as summarize_document_service

# ------------------------------------------
# 1. CREATE THE MCP SERVER
# ------------------------------------------

mcp = MCPServer(
    "Personal AI Operating System",
    instructions=(
        "Provides access to personal memories and uploaded documents. "
        "Use search_knowledge to retrieve information, ask_question "
        "to answer questions, and summarize_document to generate "
        "complete overviews of uploaded PDFs."
    )
)


# ------------------------------------------
# 2. TOOL: LIST UPLOADED DOCUMENTS
# ------------------------------------------

@mcp.tool()
def list_documents() -> str:
    """List uploaded PDF documents with their page and chunk counts."""
    documents = list_documents_service()
    return json.dumps(
        {"total_documents": len(documents), "documents": documents},
        indent=2,
    )


@mcp.tool()
def delete_document(document_id: str, confirm: bool = False) -> str:
    """Delete a document and its files. Requires confirm=true."""
    if not confirm:
        return json.dumps(
            {"error": "Pass confirm=true to delete this document."})
    try:
        deleted = delete_document_service(document_id)
    except ValueError as error:
        return json.dumps({"error": str(error)})
    if not deleted:
        return json.dumps({"error": "Document not found."})
    return json.dumps({
        "success": True,
        "document_id": document_id,
        "message": "Document deleted successfully.",
    }, ensure_ascii=False, indent=2)


# ------------------------------------------
# 3. TOOL: SEARCH KNOWLEDGE
# ------------------------------------------

@mcp.tool()
def search_knowledge(
    question: str,
    results_count: int = 5
) -> str:
    """
    Search personal memories and uploaded documents
    using semantic similarity.
    """

    if not question.strip():
        return json.dumps({
            "error": "Search question cannot be empty."
        })

    results_count = max(1, min(results_count, 20))

    results = search_documents(
        question,
        results_count=results_count
    )

    return json.dumps(
        {
            "question": question,
            "results_found": len(results),
            "results": results
        },
        ensure_ascii=False,
        indent=2
    )


# ------------------------------------------
# 4. TOOL: ASK QUESTION
# ------------------------------------------


@mcp.tool()
def ask_question(
    question: str,
    document_id: str = "",
    conversation_history: list = None
) -> str:
    """
    Answer a question using personal memories, uploaded documents,
    and previous conversation history.
    """

    if not question.strip():
        return json.dumps({
            "error": "Question cannot be empty."
        })

    # Pass conversation history to the answer service
    result = generate_answer(
        question,
        document_id=document_id or None,
        conversation_history=conversation_history or []
    )

    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    )



# ------------------------------------------
# 5. TOOL: SUMMARIZE DOCUMENT
# ------------------------------------------

@mcp.tool()
def summarize_document(document_id: str) -> str:
    """
    Generate a complete overview of an uploaded PDF
    using the existing document summarization service.
    """

    # Validate the document ID
    if not document_id.strip():
        return json.dumps({
            "error": "Document ID cannot be empty."
        })

    # Call the existing summarization service
    result = summarize_document_service(document_id)

    # Return the generated summary to the MCP client
    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    )



# ------------------------------------------
# 6. TOOL: LIST CONVERSATIONS
# ------------------------------------------

@mcp.tool()
def list_conversations(limit: int = 20) -> str:
    """
    List recent conversations with their message counts.
    """

    # Retrieve conversations from SQLite
    conversations = conversation_manager.list_conversations(
        limit=limit
    )

    # Return the results as JSON
    return json.dumps(
        {
            "total_conversations": len(conversations),
            "conversations": conversations
        },
        ensure_ascii=False,
        indent=2
    )


# ------------------------------------------
# 7. TOOL: GET CONVERSATION
# ------------------------------------------

@mcp.tool()
def get_conversation(conversation_id: str) -> str:
    """
    Retrieve a conversation and its complete message history.
    """

    # Retrieve the requested conversation from SQLite
    conversation = conversation_manager.get_conversation(
        conversation_id
    )

    # Handle an unknown conversation ID
    if conversation is None:
        return json.dumps({
            "error": "Conversation not found."
        })

    # Return conversation details and messages
    return json.dumps(
        conversation,
        ensure_ascii=False,
        indent=2
    )



# ------------------------------------------
# 8. TOOL: RENAME CONVERSATION
# ------------------------------------------

@mcp.tool()
def rename_conversation(
    conversation_id: str,
    new_title: str
) -> str:
    """
    Rename an existing conversation.
    """

    # Validate the conversation ID
    if not conversation_id.strip():
        return json.dumps({
            "error": "Conversation ID cannot be empty."
        })

    # Validate the new title
    if not new_title.strip():
        return json.dumps({
            "error": "Conversation title cannot be empty."
        })

    # Rename the conversation using the existing service
    result = conversation_manager.rename_conversation(
        conversation_id,
        new_title
    )

    # Handle a conversation that does not exist
    if not result:
        return json.dumps({
            "error": "Conversation not found."
        })

    # Return a success response
    return json.dumps({
        "success": True,
        "conversation_id": conversation_id,
        "new_title": new_title.strip(),
        "message": "Conversation renamed successfully."
    }, ensure_ascii=False, indent=2)




# ------------------------------------------
# 9. TOOL: SAVE MEMORY
# ------------------------------------------

@mcp.tool()
def save_memory(
    content: str,
    category: str = "general",
    source: str = "user_input",
    memory_type: str = "personal",
    project_name: str = ""
) -> str:
    """
    Save a memory with its type, category and optional project name.
    """

    try:
        # Save the memory using the shared memory service.
        result = save_memory_service(
            content=content,
            category=category,
            source=source,
            memory_type=memory_type,
            project_name=project_name or None
        )

        return json.dumps({
            "success": True,
            "memory": result
        }, ensure_ascii=False, indent=2)

    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})


# ------------------------------------------
# 10. TOOL: SEARCH MEMORIES
# ------------------------------------------

@mcp.tool()
def search_memories(
    query: str,
    results_count: int = 5,
    category: str = "",
    memory_type: str = "",
    project_name: str = ""
) -> str:
    """
    Search memories using semantic similarity and metadata filters.
    """

    try:
        # Apply only the metadata filters provided by the caller.
        results = search_memories_service(
            query=query,
            results_count=results_count,
            category=category or None,
            memory_type=memory_type or None,
            project_name=project_name or None
        )

        return json.dumps({
            "query": query,
            "filters": {
                "category": category or None,
                "memory_type": memory_type or None,
                "project_name": project_name or None
            },
            "results_found": len(results),
            "results": results
        }, ensure_ascii=False, indent=2)

    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})


# ------------------------------------------
# 11. TOOL: GET MEMORY
# ------------------------------------------

@mcp.tool()
def get_memory(memory_id: str) -> str:
    """
    Retrieve one memory using its unique ID.
    """

    try:
        # Retrieve the requested memory.
        memory = get_memory_service(memory_id)

        if memory is None:
            return json.dumps({
                "error": "Memory not found."
            })

        return json.dumps({
            "success": True,
            "memory": memory
        }, ensure_ascii=False, indent=2)

    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})


# ------------------------------------------
# 12. TOOL: UPDATE MEMORY
# ------------------------------------------

@mcp.tool()
def update_memory(
    memory_id: str,
    content: str = "",
    category: str = "",
    memory_type: str = "",
    project_name: str = ""
) -> str:
    """
    Update memory content or its structured metadata.
    """

    try:
        # Empty optional values preserve their existing values.
        result = update_memory_service(
            memory_id=memory_id,
            content=content if content else None,
            category=category if category else None,
            memory_type=memory_type if memory_type else None,
            project_name=project_name if project_name else None
        )

        if not result:
            return json.dumps({
                "error": "Memory not found."
            })

        # Retrieve the updated memory for confirmation.
        updated_memory = get_memory_service(memory_id)

        return json.dumps({
            "success": True,
            "memory": updated_memory
        }, ensure_ascii=False, indent=2)

    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})


# ------------------------------------------
# 13. TOOL: DELETE MEMORY
# ------------------------------------------

@mcp.tool()
def delete_memory(memory_id: str, confirm: bool = False) -> str:
    """
    Delete a memory using its unique ID. Requires confirm=true.
    """
    if not confirm:
        return json.dumps(
            {"error": "Pass confirm=true to delete this memory."})

    try:
        # Delete only the requested memory.
        result = delete_memory_service(memory_id)

        if not result:
            return json.dumps({
                "error": "Memory not found."
            })

        return json.dumps({
            "success": True,
            "memory_id": memory_id,
            "message": "Memory deleted successfully."
        }, ensure_ascii=False, indent=2)

    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})



# ------------------------------------------
#  START THE MCP SERVER
# ------------------------------------------

if __name__ == "__main__":

    # Start the MCP server using Streamable HTTP
    mcp.run(
        transport="streamable-http",
        host=settings.mcp_host,
        port=settings.mcp_port,
        stateless_http=True,
        json_response=True
    )
