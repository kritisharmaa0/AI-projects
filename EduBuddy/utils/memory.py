from collections import defaultdict, deque

# In-memory session storage
session_memory = defaultdict(lambda: deque(maxlen=10))
session_topic = {}

def update_memory(session_id: str, user_input: str):
    session_memory[session_id].append(user_input)

def get_recent_context(session_id: str):
    return list(session_memory[session_id])

def set_last_topic(session_id: str, topic: str):
    session_topic[session_id] = topic

def get_last_topic(session_id: str):
    return session_topic.get(session_id, "")
