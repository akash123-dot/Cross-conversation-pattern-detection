import json
import pandas as pd
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "askfirst_synthetic_dataset.json"




def _build_rows(data: dict) -> list[dict]:
    
    rows = []

    for user in data["users"]:
        for convo in user["conversations"]:
            ts       = pd.to_datetime(convo["timestamp"])
            week_num = ((ts - pd.Timestamp("2026-01-01")).days // 7) + 1

            rows.append({
                # user meta
                "user_id"        : user["user_id"],
                "name"           : user["name"],
                "age"            : user["age"],
                "location"       : user["location"],
                "occupation"     : user["occupation"],
                "onboarding"     : user["onboarding_notes"],
                # session meta
                "session_id"     : convo["session_id"],
                "timestamp"      : ts,
                "week_number"    : week_num,
                "date_label"     : ts.strftime("%b %d"),
                # conversation content
                "user_message"   : convo.get("user_message", ""),
                "clary_questions": convo.get("clary_questions", []),
                "user_followup"  : convo.get("user_followup", ""),
                "clary_response" : convo.get("clary_response", ""),
                # classification
                "severity"       : convo.get("severity", "none"),
                "tags"           : convo.get("tags", []),
            })

    df = pd.DataFrame(rows)
    df = df.sort_values(by=["user_id", "timestamp"]).reset_index(drop=True)
    return df.to_dict(orient="records")




def load_from_upload(uploaded_file) -> list[dict]:
   
    data = json.load(uploaded_file)
    return _build_rows(data)


def load_from_path() -> list[dict]:
    
    with open(DATA_PATH, "r") as f:
        data = json.load(f)
    return _build_rows(data)



def get_users_list(all_records: list[dict]) -> list[dict]:
    
    seen  = set()
    users = []
    for r in all_records:
        if r["user_id"] not in seen:
            seen.add(r["user_id"])
            users.append({
                "user_id"   : r["user_id"],
                "name"      : r["name"],
                "age"       : r["age"],
                "location"  : r["location"],
                "occupation": r["occupation"],
                "onboarding": r["onboarding"],
            })
    return users


def get_sessions_for_user(all_records: list[dict], user_id: str) -> list[dict]:
    
    return [r for r in all_records if r["user_id"] == user_id]