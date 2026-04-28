from dotenv import load_dotenv
load_dotenv()                  

import streamlit as st
import json
from openai import OpenAI

from pipeline.ingest import load_from_upload, get_sessions_for_user, get_users_list
from pipeline.graph import run_pipeline, stream_json_scorer
from pipeline.prompts import CLARY_CHAT_PROMPT

client = OpenAI()               

st.set_page_config(
    page_title="Ask First — Clary Reasoning Engine",
    page_icon="🧠",
    layout="wide"
)



if "all_records"     not in st.session_state: st.session_state.all_records     = None
if "selected_user"   not in st.session_state: st.session_state.selected_user   = None
if "pipeline_result" not in st.session_state: st.session_state.pipeline_result = {}
if "chat_history"    not in st.session_state: st.session_state.chat_history    = []



# SIDEBAR

with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/health-book.png", width=60)
    st.title("Ask First")
    st.caption("Clary — Health Pattern Reasoning Engine")
    st.divider()

    uploaded_file = st.file_uploader(
        "Upload dataset JSON",
        type=["json"],
        help="Upload the askfirst_synthetic_dataset.json file"
    )

   
    if uploaded_file is not None and st.session_state.all_records is None:
        with st.spinner("Reading dataset..."):
            st.session_state.all_records = load_from_upload(uploaded_file)
        st.success("Dataset loaded.")

    if st.session_state.all_records:
        users      = get_users_list(st.session_state.all_records)
        user_names = {u["name"]: u for u in users}

        selected_name = st.selectbox(
            "Select User",
            options=list(user_names.keys())
        )
        st.session_state.selected_user = user_names[selected_name]

        user_id  = st.session_state.selected_user["user_id"]
        sessions = get_sessions_for_user(st.session_state.all_records, user_id)

        st.divider()
        st.markdown(f"**Name:** {st.session_state.selected_user['name']}")
        st.markdown(f"**Age:** {st.session_state.selected_user['age']}")
        st.markdown(f"**Location:** {st.session_state.selected_user['location']}")
        st.markdown(f"**Occupation:** {st.session_state.selected_user['occupation']}")
        st.caption(st.session_state.selected_user["onboarding"])

        st.divider()
        run_button = st.button("▶ Run Clary Engine", type="primary", use_container_width=True)

        if run_button:
            
            with st.spinner("Clary is reasoning across sessions..."):
                result = run_pipeline(user_id, sessions)
                st.session_state.pipeline_result[user_id] = result

            if result["error"]:
                st.error(f"Error: {result['error']}")
            else:
                st.success(f"Found {len(result['patterns_json'])} patterns.")



# MAIN AREA 

if not st.session_state.all_records:
    st.title("🧠 Clary — Health Pattern Reasoning Engine")
    st.info("Upload your dataset JSON using the sidebar to begin.")
    st.stop()

user_id  = st.session_state.selected_user["user_id"]
sessions = get_sessions_for_user(st.session_state.all_records, user_id)
result   = st.session_state.pipeline_result.get(user_id, {})

tab1, tab2, tab3, tab4 = st.tabs([
    "📅 Timeline",
    "🔬 Patterns (JSON)",
    "🧠 Reasoning Trace",
    "💬 Chat with Clary"
])


# ── TAB 1: 
with tab1:
    st.subheader(f"Health Timeline — {st.session_state.selected_user['name']}")
    st.caption(f"{len(sessions)} sessions from Jan–Mar 2026")

    for s in sessions:
        with st.expander(
            f"**{s['session_id']}** | Week {s['week_number']} | {s['date_label']} | Severity: `{s['severity']}`"
        ):
            if s.get("user_message"):
                st.markdown(f"**User:** {s['user_message']}")
            if s.get("user_followup"):
                st.markdown(f"**Followup:** {s['user_followup']}")
            if s.get("clary_response"):
                st.markdown(f"**Clary:** {s['clary_response']}")
            if s.get("tags"):
                st.markdown("**Tags:** " + " · ".join([f"`{t}`" for t in s["tags"]]))


# TAB 2: 

with tab2:
    st.subheader("Detected Patterns — Confidence Scored JSON")

    if not result:
        st.info("Run the Clary Engine from the sidebar first.")
    elif result.get("error"):
        st.error(result["error"])
    else:
        patterns = result["patterns_json"]
        st.caption(f"{len(patterns)} patterns detected")

        for p in patterns:
            confidence_color = {
                "high":   "🟢",
                "medium": "🟡",
                "low":    "🔴"
            }.get(p.get("confidence", "low"), "⚪")

            with st.expander(
                f"{confidence_color} Pattern {p.get('pattern_id')} "
                f"— {p.get('pattern', '')[:80]}..."
            ):
                st.json(p)

        st.divider()
        st.subheader("Stream raw JSON output")

       
        if result.get("causal_findings"):
            if st.button("▶ Stream JSON now", key="stream_btn"):
                stream_placeholder = st.empty()
                streamed_text = ""

                for chunk in stream_json_scorer(
                    result["causal_findings"], user_id
                ):
                    streamed_text += chunk
                    stream_placeholder.code(streamed_text, language="json")
        else:
            st.warning("No causal findings available to stream.")


# TAB 3: 
with tab3:
    st.subheader("Reasoning Trace — How Clary Connected the Dots")

    if not result:
        st.info("Run the Clary Engine from the sidebar first.")
    else:
        st.caption("This is the raw step-by-step output from Node 2 (Causal Linker) before JSON formatting.")
        st.text_area(
            label="Node 2 Output",
            value=result.get("reasoning_trace", ""),
            height=600
        )


# TAB 4: 
with tab4:
    st.subheader("💬 Chat with Clary")
    st.caption("Ask follow-up questions about this user's health patterns.")

    if not result or not result.get("patterns_json"):
        st.info("Run the Clary Engine first so Clary has patterns to reference.")
    else:
        
        user_history_str = "\n".join([
            f"[{s['session_id']} | {s['date_label']}] {s['user_message']}"
            for s in sessions if s.get("user_message")
        ])
        patterns_str = json.dumps(result["patterns_json"], indent=2)

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        
        user_input = st.chat_input("Ask Clary something...")

        if user_input:
            st.session_state.chat_history.append({
                "role": "user",
                "content": user_input
            })
            with st.chat_message("user"):
                st.markdown(user_input)

            system_prompt = CLARY_CHAT_PROMPT.format(
                user_history = user_history_str,
                patterns     = patterns_str,
            )

            with st.chat_message("assistant"):
                response_placeholder = st.empty()
                full_response = ""

                stream = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system",  "content": system_prompt},
                        *[
                            {"role": m["role"], "content": m["content"]}
                            for m in st.session_state.chat_history
                        ],
                    ],
                    temperature=0.4,
                    stream=True,
                )

                for chunk in stream:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        full_response += delta
                        response_placeholder.markdown(full_response + "▌")

                response_placeholder.markdown(full_response)

            st.session_state.chat_history.append({
                "role": "assistant",
                "content": full_response
            })