# supervisor.py - Reads your message and picks an agent
from langchain_core.messages import HumanMessage, SystemMessage
from dental_agent.llm import get_llm
from dental_agent.models.state import AppointmentState

# word from the AI -> (intent, agent)
ROUTES = {
    "info": ("get_info", "info_agent"),
    "book": ("book", "booking_agent"),
    "cancel": ("cancel", "cancellation_agent"),
    "reschedule": ("reschedule", "rescheduling_agent"),
    "end": ("end", "end"),
}

SUPERVISOR_SYSTEM = """You are the router for a dental appointment system.
Read the chat and decide what the user's LAST message is about.
Reply with exactly one word and nothing else:
info       - questions about doctors, slots or existing appointments, or anything unclear
book       - make a new appointment
cancel     - cancel an appointment
reschedule - move an appointment
end        - the user says goodbye
If the last message answers the assistant's question (like "yes" or a patient ID), keep the same task."""


def supervisor_node(state: AppointmentState) -> dict:
    chat = [f"{m.type}: {m.content}" for m in state["messages"]
            if m.type in ("human", "ai") and m.content]
    reply = get_llm().invoke([SystemMessage(content=SUPERVISOR_SYSTEM),
                              HumanMessage(content="\n".join(chat[-6:]))])
    word = reply.content.strip().lower().strip(".*`'\"")
    intent, agent = ROUTES.get(word, ROUTES["info"])
    return {"intent": intent, "next_agent": agent}
