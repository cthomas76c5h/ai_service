# In your full build you'll load per-tenant template + KB (MinIO/DB/Redis).
# For now: a fixed "new_client: personal_injury" style template.
def get_runtime(tenant_id: str, template_id: str) -> dict:
    return {
        "tenant_id": tenant_id,
        "template_id": template_id,
        "allow_scheduling": True,
        "required_fields": [
            {"key": "incident_date", "label": "When did the incident happen?", "type": "date", "required": True},
            {"key": "injury_type",   "label": "What kind of injuries did you suffer?", "type": "string", "required": True},
            {"key": "location",      "label": "Where did this occur?", "type": "string", "required": True},
        ],
        "disclaimer": "We’re not your attorneys. This call doesn’t create an attorney–client relationship."
    }
