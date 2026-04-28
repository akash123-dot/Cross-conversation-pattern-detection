import json
from datetime import datetime

def _json_serializer(obj):
   
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


def build_condensed_timeline(sessions: list[dict]) -> str:
    
    lines = []
    for s in sessions:
        tags_str = ", ".join(s["tags"]) if s["tags"] else "none"  
        lines.append(
            f"[Week {s['week_number']} | {s['date_label']} | {s['session_id']}] "
            f"Severity: {s['severity']} | Tags: {tags_str}"
        )
    return "\n".join(lines)


def build_targeted_sessions(sessions: list[dict], session_ids: list[str]) -> str:
    
    lines = []
    for s in sessions:
        if s["session_id"] not in session_ids:
            continue

        lines.append(f"=== {s['session_id']} | Week {s['week_number']} | {s['date_label']} ===")

        if s.get("user_message"):
            lines.append(f"USER: {s['user_message']}")

        questions = s.get("clary_questions", [])
        if questions:
            if isinstance(questions, list):
                lines.append(f"CLARY ASKED: {' / '.join(questions)}")
            else:
                lines.append(f"CLARY ASKED: {questions}")

        if s.get("user_followup"):
            lines.append(f"USER FOLLOWUP: {s['user_followup']}")

        if s.get("clary_response"):
            lines.append(f"CLARY RESPONSE: {s['clary_response']}")

        lines.append("")  

    return "\n".join(lines)


def build_full_user_context(sessions: list[dict]) -> str:
    
    all_ids = [s["session_id"] for s in sessions]
    return build_targeted_sessions(sessions, all_ids)