# Building read tools at 1st 
from datetime import datetime #Knows the current date and time, so past slots can be hidden
import pandas as pd
from langchain_core.tools import tool

from dental_agent.db import engine # Your connection to MySQL, built in db.py



# helper function - load or fetches the appointments database
def _load_df() -> pd.DataFrame:
    df = pd.read_sql("SELECT date_slot, specialization, doctor_name, is_available, "
                     "patient_to_attend FROM appointments ORDER BY date_slot, doctor_name", engine)
    # NOTE: returns a table, sorted by date and doctor.

    df["is_available"] = df["is_available"].astype(bool) # turns 1/0 into True/False.
    df["date_slot"] = pd.to_datetime(df["date_slot"]) # to make date treated as dates
    df["patient_to_attend"] = df["patient_to_attend"].fillna("").astype(str)
    # turns an empty patient ID into blank text.
    return df

# It only changes how a date looks, for example to 1/5/2027 9:00.
def _fmt(col):
    # works on Windows too (the old %-m format does not)
    return col.map(lambda d: f"{d.month}/{d.day}/{d.year} {d.hour}:{d.minute:02d}")


# 4 Tools - Think of a clinic receptionist answering questions
# get_available_slots - "When is an orthodontist free?"	Lists up to 20 open future slots
# get_patient_appointments - "What have I booked?"	Finds all bookings for a patient ID
# check_slot_availability - "Is Dr. Kevin free on this date at 9?"	Says whether that one slot is free
# list_doctors_by_specialization - "Who are your orthodontists?"	Lists the doctors' name

@tool
def get_available_slots(
    specialization: str = "",
    doctor_name: str = "",
    date_filter: str = "",
) -> list:
    """
    Return available (is_available=TRUE) appointment slots.

    Args:
        specialization: Filter by specialization, e.g. 'orthodontist'. Leave empty to skip.
        doctor_name: Filter by doctor name (case-insensitive), e.g. 'emily johnson'. Leave empty to skip.
        date_filter: Filter by date string M/D/YYYY, e.g. '5/10/2026'. Leave empty to skip.

    Returns:
        List of dicts with keys: date_slot, specialization, doctor_name.
        Returns at most 20 rows to keep response concise.
    """
    df = _load_df()
    # takes those rows which has not booked till now from current or todat date not from past or till today
    mask = df["is_available"] & (df["date_slot"] >= datetime.now())

    if specialization: # this is will that one value user hase type for specializtion
        mask = mask & (df["specialization"] == specialization.lower().strip())
        
    if doctor_name: # this is will that one value user hase type for dpctpr name 
        mask = mask & (df["doctor_name"] == doctor_name.lower().strip())
    if date_filter: # this is will that one value user hase type for that date
        try:
            target_date = pd.to_datetime(date_filter).date()
            mask = mask & (df["date_slot"].dt.date == target_date)
        except Exception:
            pass
    
    # it takes that rows or future rows with only 3 columns to user speicaliztion, doctor name and date       
    result = df[mask][["date_slot", "specialization", "doctor_name"]].copy()

    result["date_slot"] = _fmt(result["date_slot"])
    return result.head(20).to_dict(orient="records")
# output looks -> [{'date_slot': '1/6/2027 9:00', 'specialization': 'orthodontist', 'doctor_name': 'kevin'}]



@tool
def get_patient_appointments(patient_id: str) -> list:
    """
    Return all booked appointments for a given patient ID.

    Args:
        patient_id: Numeric patient ID string, e.g. '1000082'.

    Returns:
        List of dicts with keys: date_slot, specialization, doctor_name, patient_to_attend.
    """
    df = _load_df()
    mask = df["patient_to_attend"] == str(patient_id).strip() # Tick the rows with your patient ID
    result = df[mask][["date_slot", "specialization", "doctor_name", "patient_to_attend"]].copy()
    result["date_slot"] = _fmt(result["date_slot"]) # Make dates readable

    return result.to_dict(orient="records") # Send them back as a list



# Is this doctor free at this time
def check_slot_availability(doctor_name: str, date_slot: str) -> dict:
    """
    Check if a specific doctor slot is available.

    Args:
        doctor_name: Doctor name, e.g. 'emily johnson'.
        date_slot: Slot string in M/D/YYYY H:MM format, e.g. '5/10/2026 9:00'.

    Returns:
        Dict with keys: found (bool), is_available (bool), patient_to_attend (str).
    """

    df = _load_df()

    try: # try turns your text into a real date.
        target_dt = pd.to_datetime(date_slot, format="mixed", dayfirst=False)
    except Exception:
        return {"found": False, "is_available": False, "patient_to_attend": ""}

    # mask looks for the row with that doctor and that time.
    mask = (df["doctor_name"] == doctor_name.lower().strip()) & (df["date_slot"] == target_dt)
    rows = df[mask]

    if rows.empty: # no such slot exists, so it answers "not found".
        return {"found": False, "is_available": False, "patient_to_attend": ""}

    
    row = rows.iloc[0] # takes the first matching row.
    return {
        "found": True,
        "is_available": bool(row["is_available"]),
        "patient_to_attend": row["patient_to_attend"],
    }
# Example: {'found': True, 'is_available': False, 'patient_to_attend': '1000082'} means the slot exists but is taken.


# Who are your orthodontists
@tool
def list_doctors_by_specialization(specialization: str) -> list:
    """
    Return distinct doctor names for a given specialization.

    Args:
        specialization: e.g. 'orthodontist'.

    Returns:
        Sorted list of doctor name strings.
    """

    df = _load_df()

    mask = df['specialization'] == specialization.lower().strip()

    return sorted(df[mask]['doctor_name'].unique().tolist())