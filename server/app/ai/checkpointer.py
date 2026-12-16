from langgraph.checkpoint.memory import MemorySaver


_checkpointer = MemorySaver()


def get_checkpointer():
    """Return a shared LangGraph checkpointer instance for resumable workflow runs."""
    return _checkpointer
