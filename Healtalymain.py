import json
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, ToolMessage

from app.agent import create_coach_agent
from app.schemas import ChatRequest, ChatResponse
from app.store import diary_store

app = FastAPI(title="Healtaly AI Coach API", version="1.0.0")

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/diary/{user_id}/{date}")
def get_diary(user_id: str, date: str) -> dict:
    day = diary_store.get_or_create(user_id, date)
    return {"day": day.model_dump(), "summary": diary_store.summary(user_id, date)}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY non configurata")

    agent = create_coach_agent(user_id=req.user_id, date=req.date)
    config = {"configurable": {"thread_id": req.thread_id}}

    result = agent.invoke(
        {"messages": [{"role": "user", "content": req.message}]},
        config=config,
    )

    messages = result.get("messages", [])
    tools_used: list[str] = []
    for m in messages:
        if isinstance(m, ToolMessage) and m.name and m.name not in tools_used:
            tools_used.append(m.name)

    reply = ""
    for m in reversed(messages):
        if isinstance(m, AIMessage) and not m.tool_calls:
            reply = m.content if isinstance(m.content, str) else json.dumps(m.content, ensure_ascii=False)
            break

    return ChatResponse(
        thread_id=req.thread_id,
        reply=reply,
        tools_used=tools_used,
        summary=diary_store.summary(req.user_id, req.date),
    )


@app.post("/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY non configurata")

    agent = create_coach_agent(user_id=req.user_id, date=req.date)
    config = {"configurable": {"thread_id": req.thread_id}}

    def event_generator():
        for chunk, _metadata in agent.stream(
            {"messages": [{"role": "user", "content": req.message}]},
            config=config,
            stream_mode="messages",
        ):
            if isinstance(chunk, AIMessage) and chunk.content and not chunk.tool_calls:
                text = chunk.content if isinstance(chunk.content, str) else ""
                if text:
                    payload = json.dumps({"type": "token", "content": text}, ensure_ascii=False)
                    yield f"data: {payload}\n\n"
            elif isinstance(chunk, ToolMessage):
                payload = json.dumps({"type": "tool", "name": chunk.name}, ensure_ascii=False)
                yield f"data: {payload}\n\n"

        done_payload = json.dumps(
            {"type": "done", "summary": diary_store.summary(req.user_id, req.date)},
            ensure_ascii=False,
        )
        yield f"data: {done_payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
