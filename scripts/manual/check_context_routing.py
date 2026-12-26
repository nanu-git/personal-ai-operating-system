
from services.orchestrator_service import select_tool

# Simulate a previous conversation
history = [
    {
        "role": "user",
        "content": "List my uploaded documents."
    },
    {
        "role": "assistant",
        "content": "I found 4 documents. The first is a group health insurance policy PDF."
    }
]

# Test a follow-up request
decision = select_tool(
    "Tell me more about the first one.",
    history
)

print("\n===== CONTEXT-AWARE ROUTING =====")
print("Selected tool:", decision["tool"])
print("Reason:", decision["reason"])
