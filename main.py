import os, json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI

from prompt import SYSTEM_PROMPT
from tools import tool_specs, dispatch_tool
from conversation_manager import ConversationManager
from runtime import get_runtime

load_dotenv()
#MODEL = os.getenv("MODEL", "gpt-4o-mini")
#client = OpenAI()

MODEL = os.getenv("MODEL", "qwen2.5:3b")
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

app = FastAPI()
cm = ConversationManager()

class ChatIn(BaseModel):
    session_id: str
    text: str
    tenant_id: str = "tenant-1"
    template_id: str = "template-1"

@app.get("/health")
def health(): return {"ok": True}

@app.post("/chat")
def chat(payload: ChatIn):
    session = cm.get(payload.session_id)
    runtime = get_runtime(payload.tenant_id, payload.template_id)

    # Build messages for the model (system + prior + new user)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += session["messages"]
    messages += [{"role": "user", "content": payload.text}]
    session["messages"] = messages[1:]  # keep history (skip system)

    # First model call with tool declarations
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tool_specs(),
        tool_choice="auto",
        temperature=0.2,
    )

    # If the model called a tool, execute it, return tool result, then ask model again to produce user-visible reply.
    tool_calls = (resp.choices[0].message.tool_calls or []) if resp.choices else []
    model_msg = resp.choices[0].message

    if tool_calls:
        tool_results = []
        for tc in tool_calls:
            result = dispatch_tool(tc.function.name, tc.function.arguments, state=session, runtime=runtime)
            tool_results.append({"tool_call_id": tc.id, "role": "tool", "name": tc.function.name, "content": json.dumps(result)})
        followup = client.chat.completions.create(
            model=MODEL,
            messages=messages + [model_msg] + tool_results,
            tools=tool_specs(),
            temperature=0.2,
        )
        final = followup.choices[0].message
        cm.add_assistant(session, final.content or "")
        return {"reply": final.content}
    else:
        # Plain assistant text
        cm.add_assistant(session, model_msg.content or "")
        return {"reply": model_msg.content}
