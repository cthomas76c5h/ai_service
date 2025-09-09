from typing import Dict, Any

class ConversationManager:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def get(self, session_id: str) -> Dict[str, Any]:
        if session_id not in self.sessions:
            self.sessions[session_id] = {"messages": [], "contact": {}, "fields": {}}
        return self.sessions[session_id]

    def add_user(self, session: dict, text: str):
        session["messages"].append({"role": "user", "content": text})

    def add_assistant(self, session: dict, text: str):
        session["messages"].append({"role": "assistant", "content": text})

    def add_tool_result(self, session: dict, name: str, result: Any):
        session["messages"].append({"role": "tool", "name": name, "content": str(result)})
