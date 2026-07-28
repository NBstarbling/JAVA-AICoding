import os
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from src.llm.factory import get_llm_client
from src.memory.store import SessionMemory
from src.agent.graph import build_agent

router = APIRouter()
_memory = SessionMemory()
_agent = build_agent()
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ChatRequest(BaseModel):
    messages: list
    tools: list | None = None


@router.post("/api/chat")
async def chat(req: ChatRequest):
    client = get_llm_client()
    try:
        result = await client.chat(req.messages, req.tools)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return result


@router.post("/api/chat/stream")
async def chat_stream(req: dict):
    session_id = req.get("session_id", "default")
    user_msg = req.get("message", "")
    _memory.append(session_id, "user", user_msg)
    history = _memory.get_history(session_id)

    async def event_gen():
        buf = []
        try:
            async for evt in _agent.run(history):
                if evt["type"] == "token":
                    buf.append(evt["content"])
                    yield {"event": "token", "data": evt["content"]}
                elif evt["type"] == "tool_call":
                    yield {"event": "tool_call", "data": evt["content"]}
        except Exception as e:
            yield {"event": "error", "data": str(e)}
        _memory.append(session_id, "assistant", "".join(buf))
        yield {"event": "done", "data": "[DONE]"}

    return EventSourceResponse(event_gen())


@router.post("/api/docs/upload")
async def upload_doc(file: UploadFile = File(...)):
    dest = os.path.join(UPLOAD_DIR, file.filename)
    with open(dest, "wb") as f:
        f.write(await file.read())
    from src.rag.ingest import ingest_file
    n = ingest_file(dest)
    return {"filename": file.filename, "chunks": n}


@router.get("/api/docs")
async def list_docs():
    return {"files": os.listdir(UPLOAD_DIR)}
