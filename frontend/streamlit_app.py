import os, uuid
from datetime import date
import requests
from dotenv import load_dotenv
import streamlit as st

load_dotenv()
API = os.getenv("BACKEND_URL", "http://localhost:5000").rstrip("/")
HEAD = {"X-API-Key": os.getenv("API_KEY", "")}
SPECS = ["general_dentist", "oral_surgeon", "orthodontist", "cosmetic_dentist",
         "prosthodontist", "pediatric_dentist", "emergency_dentist"]

st.set_page_config(page_title="Dental Appointments", page_icon="🦷")
st.title("🦷 Dental Appointment System")

if os.getenv("APP_PASSWORD") and st.sidebar.text_input("Password", type="password") != os.environ["APP_PASSWORD"]:
    st.info("Enter the password in the sidebar.")
    st.stop()


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, headers=HEAD, timeout=90, **kw)
        r.raise_for_status()
        return r.json()
    except requests.RequestException:
        st.error("Backend is not reachable or the request failed.")
        st.stop()


def show(res):
    (st.success if res["success"] else st.error)(res["message"])


st.session_state.setdefault("sid", str(uuid.uuid4()))
st.session_state.setdefault("chat", [])
chat, book, mine = st.tabs(["💬 Assistant", "📅 Book", "🗂️ My appointments"])

with chat:
    box = st.container(height=420)
    msg = st.chat_input("e.g. Show available slots for an orthodontist")
    if msg:
        st.session_state.chat.append(("user", msg))
        with st.spinner("Thinking..."):
            out = call("POST", "/chat", json={"session_id": st.session_state.sid, "message": msg})
        st.session_state.chat.append(("assistant", out["reply"]))
    for role, content in st.session_state.chat:
        box.chat_message(role).markdown(content)

with book:
    spec = st.selectbox("Specialization", SPECS, format_func=lambda s: s.replace("_", " ").title())
    doctor = st.selectbox("Doctor", call("GET", "/doctors", params={"specialization": spec}), format_func=str.title)
    day = st.date_input("Date", min_value=date.today())
    free = call("GET", "/slots", params={"doctor_name": doctor, "date_filter": day.isoformat()})
    if not free:
        st.warning("No open slots on this day. Try another date.")
    else:
        slot = st.selectbox("Time", [s["date_slot"] for s in free])
        pid = st.text_input("Patient ID", key="book_pid")
        if st.button("Book appointment", disabled=not pid):
            show(call("POST", "/book", json={"patient_id": pid, "doctor_name": doctor, "date_slot": slot}))

with mine:
    pid = st.text_input("Patient ID", key="my_pid")
    if pid.isdigit():
        rows = call("GET", f"/patients/{pid}/appointments")
        if not rows:
            st.info("No appointments found.")
        else:
            st.dataframe(rows, hide_index=True)
            pick = st.selectbox("Choose appointment", rows,
                                format_func=lambda r: f"{r['date_slot']} - {r['doctor_name'].title()}")
            if st.button("Cancel this appointment"):
                show(call("POST", "/cancel", json={"patient_id": pid, "date_slot": pick["date_slot"]}))
            new_day = st.date_input("New date", min_value=date.today(), key="new_day")
            free = call("GET", "/slots", params={"doctor_name": pick["doctor_name"], "date_filter": new_day.isoformat()})
            new = st.selectbox("New time", [s["date_slot"] for s in free])
            if st.button("Reschedule", disabled=not new):
                show(call("POST", "/reschedule", json={"patient_id": pid, "doctor_name": pick["doctor_name"],
                          "current_date_slot": pick["date_slot"], "new_date_slot": new}))
