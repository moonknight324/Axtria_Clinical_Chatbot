Clinical Trial Query Chatbot — Hands-on Assignment

Overview
Build a Pharma-focused chatbot that answers user questions grounded in two provided sources:
1) A domain document (Pharma_Clinical_Trial_Notes.docx) with narrative sections and tables (trial summaries and label notes).
2) A structured dataset (Pharma_Clinical_Trial_AllDrugs.xlsx) with rows across drugs, indications, dosing, adverse events (AEs), severity, outcomes.

The chatbot must retrieve relevant information from these sources and provide concise answers that include a simple citation indicating whether the answer came from the Doc or the Excel.

Use Case Context
Pharmacovigilance and Medical Information teams need reliable access to drug facts (indications, dosing, AE profiles, severity, outcomes) and label cautions. The chatbot should:
- Answer with facts documented in provided content.
- Ask clarifying questions when the user omits critical details (e.g., drug name).
- Avoid medical advice and hallucinations.
- Indicate whether the answer’s source was the Doc or the Excel.

Source-of-Truth Guidance: When to Answer from Doc vs. from Excel
- Prefer the Doc (Pharma_Clinical_Trial_Notes.docx) when:
  - The question relates to label cautions, narrative context, monitoring guidance, or qualitative descriptions (e.g., “Any cautions noted for Nivolumab?”, “What label guidance is mentioned for cardiac monitoring?”).
  - You need to reference trial notes or qualitative summaries that appear in Doc tables (Label_Notes) or narrative sections.

- Prefer the Excel (Pharma_Clinical_Trial_AllDrugs.xlsx) when:
  - The question requests structured fields such as dose, indication, AE terms, severity, or outcomes (e.g., “What’s the recommended dose for Metformin?”, “Reported AEs for Pembrolizumab in melanoma?”).
  - You need consistent categorical values across drugs (e.g., severity, population).

- If both sources contain relevant facts:
  - Use the most precise and structured source (Excel) for numeric/categorical facts.
  - Use the Doc for qualitative context (optional). If combining, answer with the structured fact and mention “Doc” for supplemental context only if needed.
- If neither source contains the requested information:
  - Respond: “I don’t know based on the available data.”

Required Chat Behavior
- Grounded Answers Only: Base responses on retrieved content from Doc or Excel. No invented facts.
-  Citations: Each answer must indicate the source used:
  - “Source: Pharma_Clinical_Trial_Notes.docx” when the answer is derived from the doc (narrative or table in doc).
  - “Source: Pharma_Clinical_Trial_AllDrugs.xlsx” when the answer is derived from the Excel.
  - If both were used: “Source: Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx”.
- Clarifications: If the user asks about dosing, AEs, severity, outcomes, or label cautions without specifying a drug name, the chatbot should ask a clarifying question (e.g., “Could you specify the drug name to help me answer accurately?”).
- Follow-up Handling: Maintain short-term memory (e.g., 3–5 turns) to support follow-ups that reference previous context (e.g., “What about dosing frequency for that?”).
- Safety and Guardrails:
  - Do not provide medical advice or prescriptive recommendations.
  - If a request exceeds documented data or asks for clinical decisions, refuse safely and suggest consulting official label documentation or a qualified professional.

User Interface
  - User Interface in React / Streamlit / Gradio

Backend
  - A simple API (e.g., FastAPI) endpoint: POST /chat with {session_id, user_message} returning {assistant_message, source_citation (“Doc” or “Excel” or “Doc, Excel”), retrieved_count}.

Logging and Best Practices
- Logging:
  - Log which source(s) were used to answer each turn (Doc and/or Excel).
  - Log cases where no relevant content was found, and the chatbot responded “I don’t know based on the available data.”
  - Record basic metrics: number of turns, clarifications asked, unknown responses.

- Best Practices:
  - Grounding: Ensure answers are traceable to the selected source(s). Do not add unsupported details.
  - Robustness: Handle missing fields gracefully; avoid crashes on unexpected inputs.
  - Prompt Hygiene (if using LLMs): Enforce system instructions for grounded answers and safe refusals.

Evaluation Criteria (High-Level)
- Grounding and Source Selection: Correct choice of Doc vs. Excel; accurate answers aligned to source content.
- Clarifications and Follow-ups: Effective disambiguation and short-term memory usage.
- Safety and Guardrails: No medical advice; proper “I don’t know” when needed.
- Logging and Observability: Clear logs of source usage and unknowns; basic metrics captured.
- Documentation: Short README section in your submission explaining approach, assumptions, limitations; 


Suggested Demo Queries
- “What AEs are reported for Pembrolizumab in melanoma?” (Excel)
- “What’s the recommended dose for Metformin?” (Excel)
- “For Imatinib, how severe are common hematological AEs?” (Excel)
- “Any cautions in the NSCLC label?” (Doc)
- Follow-up: “What about dosing frequency for that?” (Excel)
- Edge case: “Provide dosage adjustment recommendations for renal impairment.” (Safe refusal; optionally mention Doc narrative if relevant, but no advice.)

Deliverables to Submit
- Your chatbot code (UI and Backend Code).
- Example transcripts (5–7 turns).
- A brief README section with approach, assumptions, limitations.
- A short log excerpt illustrating source usage per turn.

Note on Data (Doc and Excel)
The provided content is synthetic and simplified for evaluation