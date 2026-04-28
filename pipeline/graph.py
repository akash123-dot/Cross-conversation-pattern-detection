import json
import re
import os
from typing import TypedDict
from langgraph.graph import StateGraph, END
from openai import OpenAI

from pipeline.context_manager import (
    build_condensed_timeline,
    build_targeted_sessions,
    build_full_user_context,
)
from pipeline.prompts import (
    TIMELINE_BUILDER_PROMPT,
    CAUSAL_LINKER_PROMPT,
    JSON_SCORER_PROMPT,
)



def _get_client():

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY not found. "
        )
    return OpenAI(api_key=api_key)



class HealthState(TypedDict):
    user_id:          str
    sessions:         list[dict]          
    timeline:         list[dict]          
    causal_findings:  str                 
    patterns_json:    list[dict]          
    reasoning_trace:  str                 
    error:            str                 




def _extract_json(text: str):
   
    text = text.strip()
    
    text = re.sub(r"^```(?:json)?", "", text, flags=re.MULTILINE)
    text = re.sub(r"```$", "", text, flags=re.MULTILINE)
    return json.loads(text.strip())


def _call_openai(system_prompt: str, user_content: str, stream: bool = False):
    client = _get_client()      

    if stream:
        return client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_content},
            ],
            temperature=0.2,
            stream=True,
        )

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_content},
        ],
        temperature=0.2,
        stream=False,
    )
    return response.choices[0].message.content


# NODE 1 


def node_timeline_extractor(state: HealthState) -> HealthState:
    print("[Node 1] Extracting structured timeline...")

    full_context = build_full_user_context(state["sessions"])

    system_prompt = TIMELINE_BUILDER_PROMPT.format(full_context=full_context)

    raw_output = _call_openai(system_prompt, "Extract the health timeline now.")

    try:
        timeline = _extract_json(raw_output)
    except json.JSONDecodeError:
        return {**state, "error": f"Node 1 JSON parse failed: {raw_output[:300]}"}

    print(f"[Node 1] Extracted {len(timeline)} session events.")
    return {**state, "timeline": timeline, "error": ""}



# NODE 2


def node_causal_linker(state: HealthState) -> HealthState:
    print("[Node 2] Running causal pattern analysis...")

    condensed   = build_condensed_timeline(state["sessions"])

   
    all_ids     = [s["session_id"] for s in state["sessions"]]
    targeted    = build_targeted_sessions(state["sessions"], all_ids)

    system_prompt = CAUSAL_LINKER_PROMPT.format(
        condensed_timeline = condensed,
        targeted_sessions  = targeted,
    )

    raw_output = _call_openai(system_prompt, "Find all hidden health patterns now.")

    print(f"[Node 2] Causal analysis complete. Length: {len(raw_output)} chars.")
    return {
        **state,
        "causal_findings": raw_output,
        "reasoning_trace": raw_output,   
    }



# NODE 3 — JSON SCORER  (STREAMING)


def node_json_scorer(state: HealthState) -> HealthState:
    print("[Node 3] Formatting patterns to JSON...")

    system_prompt = JSON_SCORER_PROMPT.format(
        causal_findings = state["causal_findings"],
        user_id         = state["user_id"],
    )

    raw_output = _call_openai(system_prompt, "Format the findings to JSON now.")

    try:
        patterns_json = _extract_json(raw_output)
    except json.JSONDecodeError:
        return {**state, "error": f"Node 3 JSON parse failed: {raw_output[:300]}"}

    print(f"[Node 3] Found {len(patterns_json)} patterns.")
    return {**state, "patterns_json": patterns_json}



# NODE 3 


def stream_json_scorer(causal_findings: str, user_id: str):
  
    system_prompt = JSON_SCORER_PROMPT.format(
        causal_findings = causal_findings,
        user_id         = user_id,
    )

    stream = _call_openai(system_prompt, "Format the findings to JSON now.", stream=True)

    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta




def build_graph():
    graph = StateGraph(HealthState)

    graph.add_node("timeline_extractor", node_timeline_extractor)
    graph.add_node("causal_linker",      node_causal_linker)
    graph.add_node("json_scorer",        node_json_scorer)

    graph.set_entry_point("timeline_extractor")
    graph.add_edge("timeline_extractor", "causal_linker")
    graph.add_edge("causal_linker",      "json_scorer")
    graph.add_edge("json_scorer",        END)

    return graph.compile()




def run_pipeline(user_id: str, sessions: list[dict]) -> dict:
    
    graph = build_graph()

    initial_state: HealthState = {
        "user_id":         user_id,
        "sessions":        sessions,
        "timeline":        [],
        "causal_findings": "",
        "patterns_json":   [],
        "reasoning_trace": "",
        "error":           "",
    }

    final_state = graph.invoke(initial_state)

    return {
    "patterns_json":   final_state["patterns_json"],
    "reasoning_trace": final_state["reasoning_trace"],
    "causal_findings": final_state["causal_findings"],
    "error":           final_state["error"],
    
}