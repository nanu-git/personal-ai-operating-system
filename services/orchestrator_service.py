
import json
import requests
import re

from mcp import Client

# Import the shared conversation manager
from services.conversation_service import conversation_manager

# Import the specialized Career Agent.
from agents.career_agent import career_agent


# ------------------------------------------
# 1. CONFIGURATION
# ------------------------------------------

# Local Ollama API address
OLLAMA_URL = "http://localhost:11434/api/chat"

# Address of our running local MCP server
MCP_URL = "http://127.0.0.1:8001/mcp"

# Existing local Qwen model
MODEL_NAME = "qwen3:4b-instruct-2507-q4_K_M"

# ------------------------------------------
# CAREER REQUEST DETECTION
# ------------------------------------------

def is_career_request(user_request):
    """Identify requests that should be handled by the Career Agent."""

    # Keywords related to career development and interview preparation.
    career_keywords = [
        "my resume",
        "my cv",
        "my career",
        "my experience",
        "my employment",
        "my skills",
        "my projects",
        "my contribution",
        "my contributions",
        "interview preparation",
        "interview question",
        "technical interview",
        "hr interview",
        "prepare me for interview",
        "job description",
        "career development",
        "career growth",
        "salary negotiation",
        "datalens",
        "sify project",
        "kdah",
        "tpa project",
        "python interview",
        "backend interview",
        "agentic ai career"
    ]

    # Normalize the request for case-insensitive matching.
    request = user_request.lower()

    # Return True if a career-related phrase is present.
    return any(keyword in request for keyword in career_keywords)

# ------------------------------------------
# 2. DECIDE WHICH TOOL TO USE
# ------------------------------------------

def select_tool(user_request, conversation_history=None):

    # Use an empty history for a new conversation
    if conversation_history is None:
        conversation_history = []

    # Convert previous messages into readable context
    history_text = ""

    for message in conversation_history:
        history_text += (
            f"{message['role'].upper()}: "
            f"{message['content']}\n"
        )

    # Prepare instructions for Qwen
    prompt = f"""
    You are the routing engine of a Personal AI Operating System.

    Select exactly ONE appropriate tool for the user's request.

    AVAILABLE TOOLS:

    1. list_documents
    Use when the user wants to list, display, or count uploaded PDFs.

    2. search_knowledge
    Use when the user explicitly wants to search, find,
    retrieve, or look up information.

    3. ask_question
    Use when the user asks a question, requests an explanation,
    or wants an answer based on stored information.

    4. summarize_document
    Use when the user wants a complete summary, overview,
    or detailed breakdown of an uploaded document.

    CONVERSATION RULES:

    - Consider previous messages before selecting a tool.
    - Understand references such as "the first one",
      "the second one", "that document", "it", and "tell me more".
    - Use previous document listings to understand follow-up requests.
    - Do not treat every message as an independent request.

        ROUTING RULES:

    IMPORTANT: Understand the user's intention, not just
    individual keywords.

    1. list_documents:
       Use when the user wants to see, display, or count
       uploaded documents.

    2. search_knowledge:
       Use ONLY when the user explicitly asks to search,
       find, retrieve, or look up information.

    3. ask_question:
       Use when the user asks a question or wants an answer,
       explanation, or clarification from stored information.

    4. summarize_document:
       Use when the user requests a document summary,
       complete overview, or detailed breakdown.

    IMPORTANT DISTINCTIONS:

    - "What is the exclusion for refractive error?"
      -> ask_question

    - "Explain the refractive error exclusion."
      -> ask_question

    - "Search my documents for refractive error."
      -> search_knowledge

    - "Find information about waiting periods."
      -> search_knowledge

    - "Show my uploaded PDFs."
      -> list_documents

    - "Summarize my health insurance policy."
      -> summarize_document

    - A question about stored information is NOT automatically
      a search request.

    PREVIOUS CONVERSATION:
    {history_text}

    CURRENT USER REQUEST:
    {user_request}

    Return ONLY valid JSON:

    {{
        "tool": "tool_name",
        "reason": "short explanation"
    }}
    """

    # Send the routing request to local Qwen
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "format": "json",
            "stream": False
        },
        timeout=120
    )

    # Check whether Ollama returned a successful response
    response.raise_for_status()

    # Extract Qwen's response
    model_response = response.json()["message"]["content"]

    # Convert the JSON response into a Python dictionary
    decision = json.loads(model_response)

    # Only allow tools registered in our MCP server
    allowed_tools = {
        "list_documents",
        "search_knowledge",
        "ask_question",
        "summarize_document"
    }

    selected_tool = decision.get("tool")

    # Reject unsupported tool selections
    if selected_tool not in allowed_tools:
        raise ValueError(
            f"Qwen selected an unsupported tool: {selected_tool}"
        )

    return decision


# ------------------------------------------
# 3. RESOLVE DOCUMENT REFERENCES
# ------------------------------------------

def resolve_document_reference(conversation_history, user_request):

    # Convert the request to lowercase for matching
    request = user_request.lower()

    # Map ordinal references to document positions
    ordinal_positions = {
        "first": 0,
        "second": 1,
        "third": 2,
        "fourth": 3
    }

    selected_position = None

    # Identify ordinal references such as first or second
    for word, position in ordinal_positions.items():

        if re.search(rf"\b{word}\b", request):
            selected_position = position
            break

    # Check whether the request contains a document reference
    has_reference = bool(
        re.search(
            r"\b(first|second|third|fourth|that document|the document|it)\b",
            request
        )
    )

    if not has_reference:
        return None

    # Search previous assistant responses, newest first
    for message in reversed(conversation_history):

        if message["role"] != "assistant":
            continue

        try:
            # Parse the previous assistant response
            previous_result = json.loads(message["content"])

            documents = previous_result.get("documents", [])

            if not documents:
                continue

            # Use the requested ordinal position
            if selected_position is not None:

                if selected_position < len(documents):

                    selected_document = documents[selected_position]

                    return {
                        "document_id": selected_document.get("document_id"),
                        "file_name": selected_document.get("file_name")
                    }

                return None

            # For a generic reference, select automatically only
            # when the previous listing contained one document
            if len(documents) == 1:

                selected_document = documents[0]

                return {
                    "document_id": selected_document.get("document_id"),
                    "file_name": selected_document.get("file_name")
                }

        except (json.JSONDecodeError, TypeError, AttributeError):
            continue

    return None

# ------------------------------------------
# 4. REWRITE CONTEXTUAL FOLLOW-UP QUESTIONS
# ------------------------------------------

def rewrite_followup_question(user_request, document_reference):

    # Do not rewrite requests when no document was identified
    if not document_reference:
        return user_request

    file_name = document_reference["file_name"]

    # Ask Qwen to convert the follow-up into a standalone question
    prompt = f"""
    You are a question-rewriting assistant.

    The user is referring to this uploaded PDF:

    Document name: {file_name}

    Original user request:
    {user_request}

    Rewrite the request as a clear, standalone question
    about this specific document.

    Rules:
    - Preserve the user's original intention.
    - If the user asks to know more about the document,
      request a general overview of its contents.
    - Do not invent facts.
    - Return only the rewritten question.
    """

    # Send the rewriting request to local Qwen
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False
        },
        timeout=120
    )

    # Check the response
    response.raise_for_status()

    # Extract the rewritten question
    rewritten_question = (
        response.json()["message"]["content"].strip()
    )

    return rewritten_question or user_request


# ------------------------------------------
# 5. FIND DOCUMENTS FOR SUMMARIZATION
# ------------------------------------------

async def fetch_available_documents():

    # Connect to the MCP server
    async with Client(MCP_URL) as client:

        # Retrieve all uploaded documents
        result = await client.call_tool(
            "list_documents",
            {}
        )

        if result.is_error:
            raise RuntimeError("Could not retrieve documents.")

        # Extract the returned JSON
        for content in result.content:

            if content.type == "text":
                return json.loads(content.text)

    return {"documents": []}


def find_document_candidates(user_request, documents):

    # Words that do not help identify a document
    ignored_words = {
        "summarize", "summary", "document", "pdf",
        "please", "my", "the", "a", "an", "of",
        "for", "this", "that", "me", "give", "show"
    }

    # Extract meaningful words from the request
    request_words = {
        word.lower()
        for word in re.findall(r"\w+", user_request)
        if word.lower() not in ignored_words
    }

    # Return all documents if the request has no useful keywords
    if not request_words:
        return documents

    scored_documents = []

    # Compare request keywords with document filenames
    for document in documents:

        file_name = document.get("file_name", "").lower()

        file_words = set(re.findall(r"\w+", file_name))

        score = len(request_words.intersection(file_words))

        if score > 0:
            scored_documents.append((score, document))

    # If nothing matches, let the user choose from all documents
    if not scored_documents:
        return documents

    # Find the highest matching score
    highest_score = max(score for score, document in scored_documents)

    # Keep all documents with that score
    candidates = [
        document
        for score, document in scored_documents
        if score == highest_score
    ]

    return candidates

# ------------------------------------------
# 5. EXECUTE THE SELECTED MCP TOOL
# ------------------------------------------


async def execute_tool(
    tool_name,
    user_request,
    document_id=None,
    conversation_history=None
):

    # Connect to our local MCP server
    async with Client(MCP_URL) as client:

        # Prepare arguments for the selected tool
        if tool_name == "list_documents":

            arguments = {}

        elif tool_name == "search_knowledge":

            arguments = {
                "question": user_request,
                "results_count": 5
            }

        elif tool_name == "summarize_document":

            arguments = {
                "document_id": document_id
            }

        elif tool_name == "ask_question":

            arguments = {
                "question": user_request,
                "document_id": document_id or "",
                "conversation_history": conversation_history or []
            }

        else:

            raise ValueError("Unsupported MCP tool.")

        # Execute the selected MCP tool
        result = await client.call_tool(
            tool_name,
            arguments
        )

        # Check whether MCP returned an error
        if result.is_error:
            raise RuntimeError("MCP tool execution failed.")

        # Extract the returned text
        for content in result.content:

            if content.type == "text":
                return content.text

        return "The MCP tool returned no text result."


# ------------------------------------------
# 7. MAIN ORCHESTRATION FUNCTION
# ------------------------------------------

async def handle_request(user_request, conversation_id="default"):

    # Step 1: Retrieve previous conversation messages.
    history = conversation_manager.get_history(conversation_id)

    # Step 1A: Check whether this is a career-related request.
    if is_career_request(user_request):

        # Generate an answer using the Career Agent.
        career_result = career_agent.process(
            user_request=user_request,
            conversation_history=history
        )

        # Convert the result into JSON for conversation storage.
        tool_result = json.dumps(
            career_result,
            ensure_ascii=False,
            indent=2
        )

        # Save the user's request.
        conversation_manager.add_message(
            conversation_id,
            "user",
            user_request
        )

        # Save the Career Agent's response.
        conversation_manager.add_message(
            conversation_id,
            "assistant",
            tool_result
        )

        return {
            "conversation_id": conversation_id,
            "user_request": user_request,
            "selected_tool": "career_agent",
            "executed_tool": "career_agent",
            "reason": "Career-related request routed to Career Agent.",
            "document_reference": None,
            "rewritten_question": None,
            "result": tool_result
        }

    # Step 2: Existing Qwen document-tool routing continues here.
    decision = select_tool(
        user_request,
        conversation_history=history
    )

    tool_name = decision["tool"]

    # Step 3: Resolve references to previously listed documents
    document_reference = resolve_document_reference(
        history,
        user_request
    )

    document_id = None

    if document_reference:
        document_id = document_reference["document_id"]

    # Step 4: Handle document summarization
    if tool_name == "summarize_document" and not document_id:

        # Retrieve the available documents
        document_result = await fetch_available_documents()

        documents = document_result.get("documents", [])

        # Find documents matching the user's request
        candidates = find_document_candidates(
            user_request,
            documents
        )

        # If there is exactly one matching document, use it
        if len(candidates) == 1:

            selected_document = candidates[0]

            document_id = selected_document["document_id"]

            document_reference = {
                "document_id": document_id,
                "file_name": selected_document["file_name"]
            }

        else:

            # Ask the user to identify the correct document
            tool_result = json.dumps(
                {
                    "message": (
                        "I found multiple documents or could not "
                        "identify the requested document. "
                        "Please specify which document to summarize."
                    ),
                    "documents": candidates
                },
                ensure_ascii=False,
                indent=2
            )

            # Save the original request
            conversation_manager.add_message(
                conversation_id,
                "user",
                user_request
            )

            # Save the clarification response
            conversation_manager.add_message(
                conversation_id,
                "assistant",
                tool_result
            )

            return {
                "conversation_id": conversation_id,
                "user_request": user_request,
                "selected_tool": tool_name,
                "executed_tool": "list_documents",
                "reason": "Identifying the document to summarize.",
                "document_reference": None,
                "rewritten_question": None,
                "result": tool_result
            }

    # Step 5: Rewrite contextual questions when necessary
    if tool_name == "summarize_document":

        # Summarization needs a document ID, not a rewritten question
        effective_question = user_request

    else:

        effective_question = rewrite_followup_question(
            user_request,
            document_reference
        )

    # Step 6: Execute the selected MCP tool
    tool_result = await execute_tool(
    tool_name,
    effective_question,
    document_id=document_id,
    conversation_history=history
)

    # Step 7: Save the user's message
    conversation_manager.add_message(
        conversation_id,
        "user",
        user_request
    )

    # Step 8: Save the assistant's response
    conversation_manager.add_message(
        conversation_id,
        "assistant",
        tool_result
    )

    # Step 9: Return execution details
    return {
        "conversation_id": conversation_id,
        "user_request": user_request,
        "selected_tool": tool_name,
        "executed_tool": tool_name,
        "reason": decision.get("reason", ""),
        "document_reference": document_reference,
        "rewritten_question": effective_question,
        "result": tool_result
    }