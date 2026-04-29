# Ask First — Clary Reasoning Engine

Cross-conversation health pattern detection with temporal reasoning.

## Setup

1. Clone the repo and create a virtual environment:
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # Mac/Linux

2. Install dependencies:
   pip install -r requirements.txt

3. Create a .env file in the root folder:
   OPENAI_API_KEY=your_key_here

4. Run the app:
   streamlit run app.py

## How to Use

1. Upload `askfirst_synthetic_dataset.json` using the sidebar
2. Select a user from the dropdown (Arjun, Meera, or Priya)
3. Click ▶ Run Clary Engine
4. View results across 4 tabs:
   - Timeline: All sessions in chronological order
   - Patterns: Confidence-scored JSON output
   - Reasoning Trace: Step-by-step Node 2 output
   - Chat with Clary: Ask follow-up questions

## Architecture

```
pipeline/
├── ingest.py            # JSON → structured session records
├── context_manager.py  # Condensed timeline + targeted session builder
├── prompts.py          # All LLM prompts (versioned here, not in graph.py)
└── graph.py            # LangGraph 3-node pipeline
app.py
```

## LLM

GPT-4o via OpenAI API. Temperature 0.2 for deterministic reasoning.
Solo build by Akash Dey
Email- deyakash81163@gmail.com
