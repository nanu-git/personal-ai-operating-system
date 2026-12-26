
from core.config import settings
# Base class shared by all specialized AI agents.

# Import the common memory interface.
from services.shared_memory_service import search_memory


class BaseAgent:

    def __init__(
        self,
        name,
        description,
        memory_type=None,
        category=None,
        project_name=None,
        relevance_threshold=settings.relevance_threshold
    ):
        # Store the agent's identity and purpose.
        self.name = name
        self.description = description

        # Store optional memory filters.
        self.memory_type = memory_type
        self.category = category
        self.project_name = project_name

        # Allow each agent to configure its retrieval sensitivity.
        self.relevance_threshold = relevance_threshold

    def get_context(self, user_request, conversation_history=None):
        # Use an empty list when history is unavailable.
        if conversation_history is None:
            conversation_history = []

        # Retrieve relevant memories using this agent's configuration.
        relevant_memories = search_memory(
            query=user_request,
            results_count=5,
            memory_type=self.memory_type,
            category=self.category,
            project_name=self.project_name,
            relevance_threshold=self.relevance_threshold
        )

        # Return the context shared with the specialized agent.
        return {
            "agent_name": self.name,
            "agent_description": self.description,
            "user_request": user_request,
            "conversation_history": conversation_history[-10:],
            "relevant_memories": relevant_memories
        }

    def process(self, user_request, conversation_history=None):
        # Require specialized agents to implement their own logic.
        raise NotImplementedError(
            f"{self.name} must implement its own process() method."
        )
