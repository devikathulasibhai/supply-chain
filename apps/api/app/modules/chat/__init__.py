"""The multi-agent chatbot: a master agent that routes a question to read-only sub-agents.

``POST /api/chat`` (``router.py``). Every number in a reply is filled in by the server from a
tool result (``figures.py``); the AI only writes ``{key}`` placeholders. Nothing is written
anywhere: the conversation is held in memory only (``sessions.py``).
"""
