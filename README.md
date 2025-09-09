# ai_service

## Run
```bash
uvicorn main:app --reload --port 8001
```

## Chat Endpoint
```json
{
  "session_id": "abc123",
  "text": "I need a lawyer",
  "tenant_id": "t1",
  "template_id": "injury-v1"
}
```
