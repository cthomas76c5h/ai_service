from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
import re
import json

# === Schemas (OpenAI tools) ===
class CaptureContactInfoArgs(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class GetMissingFieldsArgs(BaseModel):
    tenant_id: str
    template_id: str
    context: Dict[str, Any] = Field(default_factory=dict)  # already-collected fields

class CalendlyArgs(BaseModel):
    tenant_id: str
    preferred_times: Optional[str] = None

class EndConversationArgs(BaseModel):
    summary: str
    contact_type: str
    slots: Dict[str, Any]
    reason: Optional[str] = None  # e.g., "complete", "emergency", "handoff"

# === Local validators ===
PHONE_RE = re.compile(r"[0-9\-\+\(\)\s]{7,}")
def normalize_phone(p: Optional[str]) -> Optional[str]:
    if not p: return None
    digits = "".join(ch for ch in p if ch.isdigit())
    return digits if 7 <= len(digits) <= 15 else None

def normalize_email(e: Optional[str]) -> Optional[str]:
    if not e: return None
    e = e.strip()
    # light validation; LLM may supply junk
    return e if "@" in e and "." in e.split("@")[-1] else None

# === Tool handlers (sync for simplicity; you can async-ify later) ===
def handle_capture_contact_info(state: dict, args: CaptureContactInfoArgs) -> dict:
    state.setdefault("contact", {})
    if args.name: state["contact"]["name"] = args.name.strip()
    if args.phone and (p := normalize_phone(args.phone)): state["contact"]["phone"] = p
    if args.email and (e := normalize_email(args.email)): state["contact"]["email"] = e
    return {"ok": True, "contact": state["contact"]}

def handle_get_missing_fields(runtime: dict, collected: dict) -> List[dict]:
    # runtime["required_fields"] = ordered list of field dicts: {key, label, type, required, validator?}
    missing = []
    for f in runtime.get("required_fields", []):
        key = f["key"]
        if not collected.get(key) and f.get("required", True):
            missing.append(f)
    return missing

def handle_calendly(tenant_id: str, preferred: Optional[str]) -> dict:
    # stub: your real system would call Cal.com/Calendly
    return {"scheduled": False, "reason": "stub", "preferred": preferred, "url": f"https://example.com/{tenant_id}/booking"}

def handle_end_conversation(payload: EndConversationArgs) -> dict:
    # stub: push into CRM queue; in prod call your CRM client here
    record = payload.model_dump()
    return {"exported": True, "record": record}

# === OpenAI tool descriptors ===
def tool_specs():
    return [
      {
        "type": "function",
        "function": {
          "name": "capture_contact_info",
          "description": "Store/normalize basic contact info as soon as user shares it.",
          "parameters": CaptureContactInfoArgs.model_json_schema()
        }
      },
      {
        "type": "function",
        "function": {
          "name": "get_missing_fields",
          "description": "Return the next missing required fields in the configured tenant template.",
          "parameters": GetMissingFieldsArgs.model_json_schema()
        }
      },
      {
        "type": "function",
        "function": {
          "name": "calendly",
          "description": "Schedule a consult if tenant allows scheduling.",
          "parameters": CalendlyArgs.model_json_schema()
        }
      },
      {
        "type": "function",
        "function": {
          "name": "end_conversation",
          "description": "Export final structured intake to CRM and end session.",
          "parameters": EndConversationArgs.model_json_schema()
        }
      },
    ]

# === Router helper used by main.py ===
def dispatch_tool(name: str, args_json: str, state: dict, runtime: dict):
    args = json.loads(args_json or "{}")
    if name == "capture_contact_info":
        return handle_capture_contact_info(state, CaptureContactInfoArgs(**args))
    if name == "get_missing_fields":
        return {"missing": handle_get_missing_fields(runtime, state.get("fields", {}))}
    if name == "calendly":
        return handle_calendly(args["tenant_id"], args.get("preferred_times"))
    if name == "end_conversation":
        return handle_end_conversation(EndConversationArgs(**args))
    return {"ok": False, "error": f"unknown tool {name}"}
