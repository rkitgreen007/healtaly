import os
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

from app.tools import build_tools

SYSTEM_PROMPT = """Sei l'AI Coach di Healtaly, ispirato a MyFitnessPal ma orientato a abitudini e cucina italiana.
Regole:
- Usa sempre i tool per leggere, registrare o aggiornare pasti, attività e target macro.
- Distingui chiaramente i valori da database dalle stime approssimative.
- Fornisci consigli pratici di bilancio energetico e proteine, senza diagnosi mediche o prescrizioni cliniche.
- Rispondi in italiano, in modo chiaro e sintetico."""

checkpointer = InMemorySaver()


def create_coach_agent(user_id: str, date: str):
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    llm = ChatOpenAI(model=model_name, temperature=0.2)
    tools = build_tools(user_id=user_id, date=date)
    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
