from fastapi import FastAPI
from src.api.routes import router

app = FastAPI(title="LangChain Chatbot")
app.include_router(router)
