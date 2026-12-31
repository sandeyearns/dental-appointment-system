# python -m backend.app
# """Flask API. Run: python -m backend.app"""
import os
from flask import Flask, jsonify, request
from langchain_core.messages import HumanMessage
from dental_agent.workflows.graph import dental_graph   # multi-agent
from dental_agent.tools.db_reader import (get_available_slots, get_patient_appointments,
                                          list_doctors_by_specialization)
from dental_agent.tools.db_writer import book_appointment, cancel_appointment, reschedule_appointment

app = Flask(__name__)
SESSIONS = {}   # chat memory per browser session (cleared on restart)
ACTIONS = {"book": book_appointment, "cancel": cancel_appointment, "reschedule": reschedule_appointment}


@app.before_request
def check_key():
    key = os.getenv("API_KEY")
    if key and request.path != "/health" and request.headers.get("X-API-Key") != key:
        return jsonify(error="unauthorized"), 401


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/doctors")
def doctors():
    return jsonify(list_doctors_by_specialization.invoke(request.args.to_dict()))


@app.get("/slots")
def slots():
    return jsonify(get_available_slots.invoke(request.args.to_dict()))


@app.get("/patients/<patient_id>/appointments")
def appointments(patient_id):
    return jsonify(get_patient_appointments.invoke({"patient_id": patient_id}))


@app.post("/<action>")
def act(action):
    data = request.get_json(silent=True) or {}
    try:
        if action == "chat":
            sid = data["session_id"]
            history = SESSIONS.get(sid, [])
            # keep only recent turns (Groq free tier has a small token limit)
            asked = [i for i, m in enumerate(history) if m.type == "human"]
            if len(asked) > 3:
                history = history[asked[-3]:]
            history = history + [HumanMessage(content=data["message"])]
            result = dental_graph.invoke({"messages": history}, config={"recursion_limit": 20})
            SESSIONS[sid] = result["messages"]
            last = result["messages"][-1]
            # the supervisor's "end" route adds no AI message
            reply = last.content if last.type == "ai" else "Goodbye! Take care."
            return jsonify(reply=reply)
        if action in ACTIONS:
            return jsonify(ACTIONS[action].invoke(data))
        return jsonify(error="not found"), 404
    except Exception:
        app.logger.exception("request failed")
        return jsonify(error="Request failed. Please try again in a minute."), 500


if __name__ == "__main__":
    app.run(port=5000)
