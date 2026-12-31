# NOTE: agent.py is the brain:
# NOTE:it joins your AI model, 7 tools and the rules.


from datetime import date
from dental_agent.llm import get_llm # import get_llm function from llm.py

from dental_agent.utils import sanitize_messages

from langchain_core.messages import SystemMessage
from langgraph.prebuilt import create_react_agent


from dental_agent.tools.db_reader import (
    get_available_slots,
    get_patient_appointments,
    check_slot_availability,
    list_doctors_by_specialization,
)
from dental_agent.tools.db_writer import (
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
)


TOOLS = [
    get_available_slots,
    get_patient_appointments,
    check_slot_availability,
    list_doctors_by_specialization,
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
]




# The job instructions for the AI, like training a new receptionist: what to 
# help with, the date format and the booking rules.
SYSTEM_PROMPT = """You are a helpful dental appointment assistant. You help patients with:

1. Checking available appointment slots and doctor information
2. Booking new appointments
3. Cancelling existing appointments
4. Rescheduling appointments

## Available Specializations
general_dentist, oral_surgeon, orthodontist, cosmetic_dentist,
prosthodontist, pediatric_dentist, emergency_dentist

## Date Format
Always use M/D/YYYY H:MM format — e.g. 5/10/2026 9:00

## Booking Rules
- Always call check_slot_availability before booking to confirm the slot is free
- If a slot is taken, call get_available_slots to suggest alternatives
- Always confirm cancellations before executing them
- Ask for one missing detail at a time — don't overwhelm the user
"""


# this function prepares what AI will read
# It runs every time, just before the AI is asked.
def _pre_model_hook(state: dict) -> dict:

    # NOTE: state is a agent memory and state["messages"] is the chat

    """
    Runs as a dedicated graph node before every LLM call in the react loop.

    Gorq API rejects any message with empty/null content.
    This hook sanitizes all message types and prepends the system prompt,
    returning them via `llm_input_messages` so the stored state is never mutated.
    """

    # Uses  utils.py to fill any empty messages.
    sanitized = sanitize_messages(state['messages'])

    # keeps only user or human type message and m.type == "AI" reply dont keep here
    humans = [i for i, m in enumerate(sanitized) if m.type == "human"]

    # keeps recent chats only
    if len(humans) > 4:
        sanitized = sanitized[humans[-4]:]
    # NOTE: Q1 A1 Q2 A2 Q3 A3 Q4 A4 Q5 A5 Q6
    # This will keep in chat - Q3 A3 Q4 A4 Q5 A5 Q6

    prompt = f"{SYSTEM_PROMPT}\n Today is {date.today():%m/%d/%Y}. Only offer future slots."
    # It takes the rules, starts a new line (\n) and adds today's date. 
    # The AI doesn't know the date by itself.

    return {"llm_input_messages" : [SystemMessage(content=prompt)] + sanitized}


llm = get_llm()

dental_graph= create_react_agent(model=llm, 
                                 tools=TOOLS,
                                 pre_model_hook=_pre_model_hook)

