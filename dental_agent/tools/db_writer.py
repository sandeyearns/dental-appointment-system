# Building read tools at 1st 
from datetime import datetime #Knows the current date and time, so past slots can be hidden
import pandas as pd
from langchain_core.tools import tool

from dental_agent.db import engine # Your connection to MySQL, built in db.py
from sqlalchemy import text


# Book a slot: mark it as taken and save the patient ID, only if it is still free
BOOK = text("UPDATE appointments SET is_available = 0, patient_to_attend = :pid "
            "WHERE doctor_name = :doc AND date_slot = :slot AND is_available = 1")

# Free a slot: remove the patient ID and mark it open again, only if this patient had booked it
FREE = text("UPDATE appointments SET is_available = 1, patient_to_attend = NULL "
            "WHERE patient_to_attend = :pid AND date_slot = :slot AND is_available = 0")


# this function turns text such as "1/6/2027 9:00" into a real date. If it can't, it returns None.
def _dt(value: str):
    try:
        return pd.to_datetime(value, format="mixed", dayfirst=False).to_pydatetime()
    except Exception:
        return None
    
# builds the reply: did it work, and what message to show.
def _result(ok: bool, message: str) -> dict:
    return {"success": ok, "message": message}





@tool
def book_appointment(patient_id: str, doctor_name: str, date_slot: str) -> dict:
    """
    Book an appointment: mark slot as unavailable and assign patient_id.

    Args:
        patient_id: Numeric patient ID string, e.g. '1000082'.
        doctor_name: Doctor name (case-insensitive), e.g. 'emily johnson'.
        date_slot: Slot in M/D/YYYY H:MM format, e.g. '5/10/2026 9:00'.

    Returns:
        Dict with keys: success (bool), message (str).
    """

    slot, pid = _dt(date_slot), str(patient_id).strip() # Let me note the date and your ID properly.

    if not slot or slot < datetime.now(): # Is that a real date, and not in the past?
        return _result(False, "Invalid or past date_slot.")

    if not pid.isdigit():
        return _result(False, "patient id must be numeric")

    with engine.begin() as con: # I'll open the register.
        # booking actually save here
        n = con.execute(BOOK, {"pid" : pid, "doc" : doctor_name.lower().strip(), "slot" : slot}).rowcount # insturction is sent to MYSQL
        # .rowcount says how many rows changed and store on n

    if n != 1:
        return _result(False, "Slot not found or already booked.")

    # SUCCESS
    return _result(True, f"Appointment booked for patient {pid} with {doctor_name} at {date_slot}.")


@tool
def cancel_appointment(patient_id: str, date_slot: str) -> dict:
    """
    Cancel an appointment: mark slot available and clear patient_id.

    Args:
        patient_id: Patient whose appointment to cancel.
        date_slot: Slot in M/D/YYYY H:MM format to cancel.

    Returns:
        Dict with keys: success (bool), message (str).
    """

    slot = _dt(date_slot) # user type date convert into real date time using _dt function

    if not slot:
        return _result(False, f"Invalid date_slot format: {date_slot}")

    # NOTE: open MYSQL conncetion and after completing it save and disclose connection
    with engine.begin() as con:
        # FREE query le is_available column lai 1 banaucha ra patient ID hataucha.
        n = con.execute(FREE, {"pid": str(patient_id).strip(), "slot": slot}).rowcount

    if n == 0: # NOTE: Kunai row change bhayena, matlab tyo patient ko tyo time ma booking nai thiyena.
        return _result(False, f"No booked appointment found for patient {patient_id} at {date_slot}.")

    return _result(True, f"Appointment at {date_slot} for patient {patient_id} has been cancelled.")


@tool
def reschedule_appointment(
    patient_id: str,
    current_date_slot: str,
    new_date_slot: str,
    doctor_name: str,
) -> dict:
    """
    Reschedule by cancelling the old slot and booking a new one automically.

    Args:
        patient_id: Patient whose appointment to reschedule.
        current_date_slot: Existing booked slot to vacate (M/D/YYYY H:MM).
        new_date_slot: Desired new slot (M/D/YYYY H:MM).
        doctor_name: Doctor name (must match the booking's doctor).

    Returns:
        Dict with keys: success (bool), message (str).
    """

    old, new = _dt(current_date_slot), _dt(new_date_slot)
    pid = str(patient_id).strip()

    if not old or not new or new < datetime.now():
        return _result(False, "Invalid or past date.")

    # open database connection and start transcation and commit than file can be saved
    with engine.connect() as con:
      tx = con.begin()

      # check if there is old booking and Remove your name from the old time
      # if booking not found NOTE rollbakc() just  close things safely
      if con.execute(FREE, {"pid": pid, "slot": old}).rowcount != 1:
          tx.rollback()  # cancels that change, so the database stays as before.
          return _result(False, f"No existing booking found for patient {pid} at {current_date_slot}.")
          # tell the user and stop

        # NOTE: to book new time slot with user name id 
      if con.execute(BOOK,{"pid": pid, "doc": doctor_name.lower().strip(), "slot": new}).rowcount != 1:
          tx.rollback()   # old booking stays untouched
          # NOTE: tx.rollback() - If that time is already taken or doesn't exist, rollback gives you your old booking back,
          #  and you're told the new time isn't available.
          return _result(False, f"Slot {new_date_slot} is not available for {doctor_name}.")

      tx.commit() # If it works, commit saves both changes: the old time becomes free and the new time is yours.

    return _result(True, f"Rescheduled patient {pid} from {current_date_slot} to {new_date_slot} with {doctor_name}.")

    # Above function Example: you're moving from 9:00 to 10:00.

    #     10:00 is taken: you stay at 9:00.
    #     10:00 is free: you're now at 10:00.



          
