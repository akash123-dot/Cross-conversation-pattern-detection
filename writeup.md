# Ask First — Clary Reasoning Engine
## Submission Writeup by Akash Dey


> **Result:** All 8 hidden patterns detected across 3 user 
> profiles using dynamic reasoning — no patterns were hardcoded.

---

## 1. Approach to the Reasoning Problem

### The Core Challenge
Users describe symptoms and lifestyle changes across weeks of conversation without ever connecting them. Meera never says "my hair fell out because I was eating 700 calories." Arjun never says "my headaches happen every deadline week." The system must read all sessions, reason across time, and surface these hidden connections — the way a doctor would after reviewing months of notes.

A naive keyword search fails completely here. Finding "hair fall" and "diet" in the same history is not reasoning. The assignment explicitly required temporal direction: a symptom 6 weeks AFTER a trigger is evidence of causation. The same symptom 6 weeks BEFORE a trigger is not.

### Architecture: 3-Node LangGraph Pipeline

The pipeline separates three distinct cognitive tasks into three nodes. Each node receives only the context it needs.

**Node 1 — Timeline Extractor**
Converts all raw sessions into a structured JSON event list with exact dates, week numbers, symptoms, lifestyle events, and severity ratings. This runs once per user.

Why a separate node: if you ask the LLM to extract structure AND reason causally at the same time, the extraction gets sloppy. Separating these tasks produces cleaner inputs for Node 2.

**Node 2 — Causal Linker (the reasoning brain)**
Receives a condensed timeline (all sessions summarised as tags only, ~400 tokens) plus the full conversation text of all sessions. Applies 10 explicit reasoning rules:

- Direction rule: cause must precede symptom
- Day delta math: exact calculation required, not approximation
- Clinical onset windows: nutritional deficiency to hair loss is 42–84 days. Dairy to acne is 48–72 hours. These windows are the temporal tests each candidate pattern   must pass.
- Dose-response detection: does the symptom worsen as the 
  trigger increases and improve when it is reduced?
- Control month logic: if stress is removed in Month 3 but 
  the symptom persists, stress is not the root cause. Whatever 
  remained constant is the real trigger.
- Cascade detection: one root cause producing symptoms in 
  sequence across weeks is one pattern, not three separate ones.
- Monthly cycle detection: the same symptom in Week 2 of 
  January, February, and March is a pattern, not coincidence.
- Duplicate prevention: the same trigger-symptom pair appearing 
  twice should be merged, not reported twice.

Node 2 outputs a full reasoning trace with STEP 1 through 
CONCLUSION for every pattern it finds. This trace is saved 
separately and displayed in the Reasoning Trace tab.

**Node 3 — JSON Scorer**
Converts the reasoning trace into the strict JSON format 
required by the assignment. Assigns confidence scores:
- High: 3+ corroborating sessions OR confirmed by intervention 
  (e.g. added protein → afternoon crash resolved immediately)
- Medium: 2 sessions with strong temporal alignment
- Low: 1–2 sessions, plausible but not yet confirmed

### Context Management Strategy

This was a scored criterion and the decisions here matter.

The naive approach — dump all 9 sessions as full text into every 
LLM call — would be ~8,000 tokens per call and cause the model 
to lose mid-context events reliably.

The strategy used:

`Node 1`: full text of all sessions (one-time cost, ~3,000 tokens) necessary because Node 1 must see everything to extract the complete event list

`Node 2`: condensed timeline always (~400 tokens) + full text of all sessions for targeted analysis The condensed timeline acts as a map so the LLM can navigate the full history without losing track

`Node 3`: only the Node 2 output text no raw sessions needed at this stage


The condensed timeline format is:
[Week N | Date | Session ID] Severity: X | Tags: tag1, tag2

This gives the model a structured anchor for the full history 
in under 400 tokens, then the targeted sessions provide the 
detail needed for causal reasoning.

### LLM Choice: GPT-4o

Selected for three reasons specific to this task:

1. Multi-step temporal math: calculating exact day deltas across 
   9 sessions while maintaining clinical reasoning context 
   requires a model that does not degrade on middle-context 
   events. GPT-4o handles this reliably.

2. Instruction following on structured output: Node 3 requires 
   strict JSON with a specific schema every time. GPT-4o follows 
   format instructions consistently at low temperature.

3. GPT-4o was selected over GPT-3.5 and Claude Sonnet for one 
  specific reason: reliable mid-context retention across 9 
  sessions. The core task requires the model to hold Week 2 
  context in memory while reasoning about Week 11 — a 
  9-session span. GPT-3.5 tested poorly at this, producing 
  confident but temporally reversed reasoning (attributing 
  effects before causes). GPT-4o at temperature=0.2 produced 
  consistent direction-aware reasoning across all three users.

4. Temperature 0.2 specifically: clinical reasoning must be 
  deterministic. Day-delta math should return 42 days every 
  run, not 41 or 43. Low temperature locks the arithmetic 
  while still allowing natural variation in explanation prose.


GPT-3.5 was considered and rejected. Testing showed it conflates 
temporal direction — it will associate two events that are close 
together without checking which came first, producing false 
positives with confident language.

---

## 2. Where the System Fails or Hallucinates Confidently



**Failure 1 — Duplicate patterns from the same trigger**
The system detected Meera's dairy-to-acne pattern twice: once 
for the initial increase in January and once for the 
reintroduction in February. These are the same underlying 
pattern (dairy above a personal threshold causes acne within 
48–72 hours) supported by multiple episodes. The system 
correctly identified the biological mechanism but reported it 
as two separate patterns rather than one consolidated finding 
with richer evidence. Rule 11 (no duplicates) was added to 
partially address this but the LLM occasionally still splits 
them if the session descriptions are worded differently.

**Failure 2 — False precision on clinical windows**
The system states "42–84 days for nutritional deficiency to 
hair loss" as if this is authoritative. These are population 
averages from medical literature. Individual onset windows vary 
significantly based on baseline nutrition, age, and genetics. 
The system presents this with more certainty than is clinically 
warranted. A production system would add confidence intervals 
and note individual variation.

**Failure 3 — Pairwise bias**
The causal linker naturally finds two-event connections: 
trigger → symptom. It struggles with network patterns where 
one root cause branches into multiple independent downstream 
effects. Pattern 7 in Priya's data (screen use → sleep 
deprivation → fatigue AND anxiety AND menstrual severity) was 
sometimes split into two or three separate patterns rather than 
reported as one root cause with three downstream branches. The 
system found all the connections but not always the correct 
causal hierarchy.

**Failure 4 — No cross-user reasoning**
Each user is analyzed in complete isolation. Patterns that 
appear in multiple users (both Arjun and Priya have fatigue 
driven by lifestyle triggers, both have cyclical symptoms tied 
to work pressure) are never flagged as platform-level health 
signals. A production health platform would want to know: 
"this pattern appears in 40% of our users."

**Failure 5 — No validation against hallucination**
The system confidently produces clinical explanations (telogen 
effluvium, blood sugar crashes, cortisol elevation) sourced 
from its training data. These are generally accurate but the 
system has no mechanism to flag uncertainty or defer to a 
medical professional. Every output is stated with equal 
confidence regardless of evidence strength.

---

## 3. What I Would Build Differently With More Time

**Semantic retrieval instead of full-context dumps**
Replace the context manager with a vector database (Pinecone or 
Chroma). Embed each session as a vector. For each candidate 
pattern, retrieve the top 3 semantically similar sessions 
instead of passing all sessions every time. This scales to 
100+ sessions without token limit issues and would improve 
precision by surfacing the most relevant evidence automatically.

**Explicit cascade detector as a separate node**
Add a Node 2b between the causal linker and scorer that 
specifically looks for symptom sequences: symptom A at week N, 
symptom B at week N+3, symptom C at week N+6 from the same 
root cause. The current Node 2 finds cascades sometimes but 
not reliably. A dedicated cascade detection pass would 
consistently distinguish "one cause, three effects over time" 
from three unrelated patterns.

**Intervention validator**
A dedicated pass that looks for sessions where a behavior 
change occurred and checks if the corresponding symptom 
improved in subsequent sessions. This automatically upgrades 
medium confidence patterns to high confidence when a natural 
experiment exists in the data. Meera's protein addition 
resolving the afternoon crash is exactly this — currently the 
system catches it but only because the prompt mentions it. A 
dedicated validator would catch it structurally.

**Cross-user aggregation node**
After all users are analyzed, run a fourth node that finds 
patterns appearing in multiple user profiles and reports them 
as population-level signals. This is the product value 
proposition for a health platform: individual insights at 
scale becoming public health data.

**Confidence calibration**
Replace the high/medium/low system with a numerical score 
(0.0–1.0) with explicit sub-scores for: temporal alignment, 
number of corroborating sessions, intervention confirmation, 
and dose-response evidence. This gives downstream systems 
something they can threshold on.