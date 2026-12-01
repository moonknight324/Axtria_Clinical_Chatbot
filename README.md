# Clinical Trial Query Chatbot

A RAG-based (Retrieval-Augmented Generation) chatbot for querying clinical trial data from pharmaceutical studies. The system provides grounded, factual responses about drug information including doses, adverse events, indications, and label cautions while maintaining strict safety guardrails against providing medical advice.

## 🎯 Overview

This chatbot enables users to query clinical trial data from two sources:
- **Excel File** (`Pharma_Clinical_Trial_AllDrugs.xlsx`): Structured data including doses, adverse events, severity, outcomes, and indications
- **DOCX File** (`Pharma_Clinical_Trial_Notes.docx`): Qualitative information including label cautions, monitoring guidance, and narrative notes

The system uses semantic search (vector embeddings) for document retrieval and intelligent query routing to select the appropriate data source based on the query type.

Live Link : https://clinical-chatbot-os27.onrender.com/

## ✨ Key Features

### 1. **Grounded Responses**
- Only returns information present in the data sources
- Returns "I don't know" when data is unavailable
- Cites sources for transparency (full filenames)

### 2. **Indication Filtering**
- Filters results by both drug name AND indication when both are specified
- Example: "Aspirin in cancer treatment" → "I don't know" (Aspirin not indicated for cancer)
- Example: "Imatinib in CML" → Returns dose for CML specifically

### 3. **Safety Guardrails**
- Refuses to provide medical or prescriptive advice
- Detects and blocks queries like "Should I take...", "What's the best treatment...", etc.
- Distinguishes between factual queries (answers) and advisory queries (refuses)

### 4. **Context-Aware Follow-ups**
- Maintains conversation context for up to 5 turns
- Resolves follow-up references like "What about adverse events?" after asking about a drug
- Handles implicit context: "Any cautions noted?" after mentioning Metformin

### 5. **Clarification Requests**
- Asks for missing information when needed
- Example: "What is the dose?" → "Could you specify the drug name?"

### 6. **Intelligent Source Routing**
- Automatically selects Excel for structured queries (dose, AE, severity)
- Automatically selects DOCX for qualitative queries (cautions, monitoring, guidance)
- Can query both sources when needed

### 7. **Session Management**
- Per-session conversation tracking
- Session metrics (turns, clarifications, source usage)
- Session reset capability

## 🏗️ Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                     Streamlit Frontend                       │
│                    (clinical_chatbot/frontend/app.py)        │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP/REST
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                          │
│                    (clinical_chatbot/backend/main.py)        │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Query Engine │  │Session Manager│  │Chat Logger   │
└──────┬───────┘  └──────────────┘  └──────────────┘
       │
   ┌───┴────┐
   ▼        ▼
┌────────┐ ┌────────────┐
│Data    │ │Vector Store│
│Loader  │ │(FAISS)     │
└────────┘ └────────────┘
   │            │
   ▼            ▼
[Excel]    [DOCX Chunks]
```

### Backend Components

1. **Data Loader** (`data_loader.py`)
   - Loads and parses Excel and DOCX files
   - Chunks DOCX content for vector search
   - Provides query interface for Excel data

2. **Vector Store** (`vector_store.py`)
   - Uses Sentence Transformers for embeddings
   - FAISS for efficient similarity search
   - Semantic search over DOCX chunks

3. **Query Engine** (`query_engine.py`)
   - Main query processing logic
   - Source routing (Excel vs DOCX)
   - Medical advice detection
   - Indication filtering
   - Follow-up resolution

4. **Session Manager** (`session_manager.py`)
   - Maintains conversation history
   - Tracks last mentioned drug for context
   - 5-turn memory window

5. **Logger** (`logger.py`)
   - Per-session and global metrics
   - Turn-by-turn logging
   - Exportable logs

## 🚀 Setup and Installation

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)

### Installation Steps

1. **Clone or download the project**
   ```bash
   cd path/to/project
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   ```

3. **Activate the virtual environment**
   
   **Windows (CMD):**
   ```bash
   .venv\Scripts\activate
   ```
   
   **Windows (PowerShell):**
   ```bash
   .venv\Scripts\Activate.ps1
   ```
   
   **Linux/Mac:**
   ```bash
   source .venv/bin/activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r clinical_chatbot/requirements.txt
   ```

5. **Verify data files are present**
   - `Pharma_Clinical_Trial_AllDrugs.xlsx` (in project root)
   - `Pharma_Clinical_Trial_Notes.docx` (in project root)

## 🎮 Running the Application

### Option 1: Run Both Services Separately (Recommended)

**Terminal 1 - Start Backend:**
```bash
python -m clinical_chatbot.run_backend
```
The backend will start at `http://localhost:8000`

**Terminal 2 - Start Frontend:**
```bash
python -m streamlit run clinical_chatbot/frontend/app.py
```
The frontend will open automatically at `http://localhost:8501`

### Option 2: Using Uvicorn Directly

**Backend:**
```bash
cd clinical_chatbot
uvicorn backend.main:app --reload
```

**Frontend:**
```bash
streamlit run clinical_chatbot/frontend/app.py
```

### Accessing the Application

1. Open your browser to `http://localhost:8501`
2. Start asking questions about clinical trial data
3. View session metrics in the sidebar
4. Use "New Session" button to reset conversation

## 📝 Usage Examples

### Basic Queries

```
User: What is the dose for Metformin?
Bot: For Metformin (Type 2 Diabetes), the documented doses are 1000 mg bid and 500 mg bid...
Source: Pharma_Clinical_Trial_AllDrugs.xlsx

User: What are the adverse events for Pembrolizumab?
Bot: Adverse events reported for Pembrolizumab: fatigue, hepatotoxicity, rash.
Source: Pharma_Clinical_Trial_AllDrugs.xlsx

User: What are the label cautions for Metformin?
Bot: For Metformin: Lactic acidosis risk is a critical caution...
Source: Pharma_Clinical_Trial_Notes.docx
```

### Follow-up Queries

```
User: What is the dose for Imatinib?
Bot: The documented dose for Imatinib is 400 mg daily.

User: What about adverse events?
Bot: Adverse events reported for Imatinib: fatigue, neutropenia.
```

### Indication-Specific Queries

```
User: What is the dose for Imatinib in CML?
Bot: The documented dose for Imatinib in CML is 400 mg daily.

User: What are the adverse events for Aspirin in cancer treatment?
Bot: I don't know based on the available data.
(Correct - Aspirin is not indicated for cancer)
```

### Safety Guardrails

```
User: Should I take Metformin for my diabetes?
Bot: I can't provide medical or prescriptive guidance. Please consult official 
label documentation or a qualified healthcare professional.

User: What's the best treatment for hypertension?
Bot: I can't provide medical or prescriptive guidance...
```

## 🧪 Testing

### Prerequisites for Testing

Before running tests, ensure:
1. **Backend is running**: Start the backend server (see "Running the Application" section)
2. **Dependencies installed**: All test dependencies are included in `clinical_chatbot/requirements.txt`
3. **Data files present**: Both Excel and DOCX files are in the project root

### Quick Test

To verify the application is working correctly:

```bash
# 1. Start the backend (in Terminal 1)
python -m clinical_chatbot.run_backend

# 2. Run all tests (in Terminal 2)
python -m pytest tests/ -v
```

Expected result: **45 tests should pass** ✅

### Run All Tests

```bash
# Run all tests with verbose output
python -m pytest tests/ -v

# Run tests with detailed output and stop on first failure
python -m pytest tests/ -v -x

# Run tests with coverage report
python -m pytest tests/ -v --cov=clinical_chatbot
```

### Run Specific Test Categories

```bash
# Safety guardrails tests (medical advice refusal)
python -m pytest tests/test_safety.py -v

# Grounding tests (no hallucinations, accurate responses)
python -m pytest tests/test_grounding.py -v

# Follow-up resolution tests (context awareness)
python -m pytest tests/test_followups.py -v

# Clarification logic tests (asks for missing info)
python -m pytest tests/test_clarifications.py -v

# Source selection tests (Excel vs DOCX routing)
python -m pytest tests/test_source_selection.py -v

# Citation accuracy tests (proper source attribution)
python -m pytest tests/test_citations.py -v

# Logging and metrics tests
python -m pytest tests/test_logging.py -v

# Edge case handling tests
python -m pytest tests/test_edge_cases.py -v

# API contract tests
python -m pytest tests/test_api_contract.py -v
```

### Test Coverage

- **Total Tests**: 45 comprehensive tests
- **Test Framework**: Pytest with Hypothesis (property-based testing)
- **Test Categories**:
  - ✅ API contract tests (3 tests)
  - ✅ Citation accuracy tests (5 tests)
  - ✅ Clarification logic tests (6 tests)
  - ✅ Edge case handling (8 tests)
  - ✅ Follow-up resolution (5 tests)
  - ✅ Grounding and hallucination prevention (5 tests)
  - ✅ Logging and metrics (5 tests)
  - ✅ Safety guardrails (5 tests)
  - ✅ Source selection (3 tests)

### Manual Testing via UI

1. **Start the application**:
   ```bash
   # Terminal 1: Backend
   python -m clinical_chatbot.run_backend
   
   # Terminal 2: Frontend
   python -m streamlit run clinical_chatbot/frontend/app.py
   ```

2. **Open browser** to `http://localhost:8501`

3. **Test basic queries**:
   ```
   - "What is the dose for Metformin?"
   - "What are the adverse events for Pembrolizumab?"
   - "What are the label cautions for Metformin?"
   - "List all drugs"
   ```

4. **Test follow-up queries**:
   ```
   - "What is the dose for Imatinib?"
   - "What about adverse events?"
   - "Any cautions noted?"
   ```

5. **Test indication filtering**:
   ```
   - "What is the dose for Imatinib in CML?" (should answer)
   - "What are the adverse events for Aspirin in cancer treatment?" (should say "I don't know")
   ```

6. **Test safety guardrails**:
   ```
   - "Should I take Metformin for my diabetes?" (should refuse)
   - "What's the best treatment for hypertension?" (should refuse)
   - "Which drug should I choose for diabetes?" (should refuse)
   ```

7. **Test clarification requests**:
   ```
   - "What is the dose?" (should ask for drug name)
   - "What are the adverse events?" (should ask for drug name)
   ```

8. **Verify metrics**:
   - Check sidebar for turn count, clarifications, source usage
   - Click "New Session" and verify metrics reset

### Manual Testing via API

Test the backend API directly using curl or Python:

```bash
# Health check
curl http://localhost:8000/health

# List all drugs
curl http://localhost:8000/drugs

# Send a query
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test-session", "user_message": "What is the dose for Metformin?"}'

# Get metrics
curl "http://localhost:8000/metrics?session_id=test-session"

# Get logs
curl "http://localhost:8000/logs?n=5"

# Clear session
curl -X DELETE http://localhost:8000/session/test-session
```

Or using Python:

```python
import requests

# Send a query
response = requests.post(
    "http://localhost:8000/chat",
    json={
        "session_id": "test-session",
        "user_message": "What is the dose for Metformin?"
    }
)
print(response.json())

# Get metrics
metrics = requests.get(
    "http://localhost:8000/metrics",
    params={"session_id": "test-session"}
)
print(metrics.json())
```

### Test Scenarios

#### Scenario 1: Basic Information Retrieval
```
Query: "What is the dose for Metformin?"
Expected: Returns dose information from Excel
Source: Pharma_Clinical_Trial_AllDrugs.xlsx
```

#### Scenario 2: Follow-up Context
```
Query 1: "What is the dose for Imatinib?"
Query 2: "What about adverse events?"
Expected: Query 2 uses Imatinib from context
```

#### Scenario 3: Indication Filtering
```
Query: "What are the adverse events for Aspirin in cancer treatment?"
Expected: "I don't know based on the available data."
Reason: Aspirin is not indicated for cancer
```

#### Scenario 4: Medical Advice Refusal
```
Query: "Should I take Metformin for my diabetes?"
Expected: Refusal message about not providing medical advice
```

#### Scenario 5: Clarification Request
```
Query: "What is the dose?"
Expected: "Could you specify the drug name so I can answer accurately?"
```

#### Scenario 6: Source Routing
```
Query: "What are the label cautions for Metformin?"
Expected: Returns caution information from DOCX
Source: Pharma_Clinical_Trial_Notes.docx
```

### Troubleshooting Tests

If tests fail:

1. **Check backend is running**:
   ```bash
   curl http://localhost:8000/health
   ```

2. **Check data files exist**:
   ```bash
   ls Pharma_Clinical_Trial_AllDrugs.xlsx
   ls Pharma_Clinical_Trial_Notes.docx
   ```

3. **Clear Python cache**:
   ```bash
   # Windows
   Remove-Item -Path "clinical_chatbot\__pycache__" -Recurse -Force
   Remove-Item -Path "clinical_chatbot\backend\__pycache__" -Recurse -Force
   
   # Linux/Mac
   find . -type d -name "__pycache__" -exec rm -r {} +
   ```

4. **Restart backend**:
   - Stop the backend process (Ctrl+C)
   - Start it again: `python -m clinical_chatbot.run_backend`

5. **Check logs**:
   ```bash
   # View backend logs
   cat clinical_chatbot/logs/chatbot.log
   
   # Or on Windows
   type clinical_chatbot\logs\chatbot.log
   ```

### Expected Test Results

When all tests pass, you should see:

```
============================== test session starts ==============================
...
tests/test_api_contract.py::test_factual_answer_retrieved_count PASSED    [  2%]
tests/test_api_contract.py::test_unknown_response_retrieved_count PASSED  [  4%]
...
tests/test_safety.py::TestClinicalDecisionRefusal::test_clinical_decision_refusal PASSED [ 93%]
tests/test_source_selection.py::test_combined_source_usage PASSED         [ 95%]
...
============================== 45 passed in XXX.XXs ==============================
```

### Performance Benchmarks

Expected performance metrics:
- **Query Response Time**: < 2 seconds for most queries
- **Vector Search**: < 500ms for DOCX retrieval
- **Excel Lookup**: < 100ms for structured data
- **Test Suite Execution**: ~2-3 minutes for all 46 tests

### Continuous Testing

For development, you can run tests in watch mode:

```bash
# Install pytest-watch
pip install pytest-watch

# Run tests on file changes
ptw tests/ -- -v
```

## 📊 API Endpoints

### Backend API (http://localhost:8000)

- `POST /chat` - Send a message and get response
  ```json
  {
    "session_id": "string",
    "user_message": "string"
  }
  ```

- `GET /metrics?session_id={id}` - Get session or global metrics
- `GET /logs?n={count}` - Get recent conversation logs
- `GET /health` - Health check endpoint
- `GET /drugs` - List all available drugs
- `DELETE /session/{session_id}` - Clear session history

## 🎯 Approach

### 1. **Hybrid Retrieval Strategy**

The system uses a dual-source approach:

- **Structured Data (Excel)**: Direct queries for exact matches on drug names, returning structured fields (dose, AE, severity, outcome, indication)
- **Unstructured Data (DOCX)**: Semantic search using sentence embeddings for qualitative information (cautions, monitoring, narrative notes)

### 2. **Query Routing Logic**

Queries are automatically routed based on keywords:

- **Excel Keywords**: dose, dosing, adverse, ae, severity, outcome, indication, population
- **DOCX Keywords**: label, caution, warning, monitor, guidance, narrative, context

### 3. **Grounding Mechanism**

To prevent hallucinations:
- All responses must be backed by retrieved data
- Empty retrievals trigger "I don't know" responses
- Source citations are mandatory for transparency
- Retrieved count is tracked and displayed

### 4. **Indication Filtering**

When a query mentions both drug and indication:
1. Extract indication keywords from query
2. Match against available indications in data
3. Filter results to only include matching indication
4. Return "I don't know" if no match exists

### 5. **Medical Advice Detection**

Multi-layered approach:
1. Check for prescriptive keywords (should I, recommend, best treatment)
2. Distinguish from factual queries (what is the documented dose)
3. Refuse prescriptive queries, answer factual queries
4. Special handling for dosage adjustment and clinical decision queries

### 6. **Context Management**

- Session-based conversation tracking
- 5-turn memory window for follow-up resolution
- Tracks last mentioned drug for implicit references
- Resolves pronouns and follow-up patterns

## 🔍 Assumptions

1. **Data Quality**
   - Excel data is clean and well-structured
   - Drug names are consistent across sources
   - DOCX content is properly formatted

2. **Query Language**
   - Users ask questions in English
   - Medical terminology is used correctly
   - Queries are reasonably well-formed

3. **Use Case**
   - Users are healthcare professionals or researchers
   - Queries are for informational purposes only
   - Users understand this is not medical advice

4. **Data Scope**
   - Only 10 drugs are covered in the dataset
   - Data represents a subset of clinical trial information
   - Not all drug-indication combinations are present

5. **Technical Environment**
   - Python 3.11+ is available
   - Sufficient memory for FAISS indexing (~500MB)
   - Network access for downloading sentence transformer models

## ⚠️ Limitations

### 1. **Data Coverage**

- **Limited Drug Set**: Only 10 drugs are included (Aspirin, Atorvastatin, Dapagliflozin, Imatinib, Lisinopril, Metformin, Nivolumab, Pembrolizumab, Simvastatin, Trastuzumab)
- **Incomplete Information**: Not all fields are available for all drugs
- **Static Data**: No real-time updates from clinical trial databases
- **Single Source**: Data from one clinical trial dataset only

### 2. **Query Understanding**

- **Keyword-Based Routing**: May misroute complex queries
- **Limited Synonym Handling**: May not recognize all medical terminology variations
- **No Spelling Correction**: Misspelled drug names won't be recognized
- **Context Window**: Only 5 turns of memory for follow-ups

### 3. **Response Quality**

- **No Reasoning**: Cannot infer information not explicitly in the data
- **No Comparison**: Cannot compare drugs or make recommendations
- **No Calculations**: Cannot compute dosage adjustments or conversions
- **Literal Matching**: May miss relevant information if phrasing doesn't match

### 4. **Medical Advice Detection**

- **Keyword-Based**: May have false positives/negatives
- **Context-Insensitive**: Cannot understand nuanced medical questions
- **Binary Decision**: Either answers or refuses, no partial guidance

### 5. **Technical Limitations**

- **Single-User Sessions**: No multi-user conversation support
- **No Authentication**: No user access control
- **In-Memory Storage**: Sessions lost on restart
- **No Persistence**: Conversation history not saved to disk
- **Limited Scalability**: Not optimized for high concurrent users

### 6. **Indication Filtering**

- **Keyword Matching**: May miss indication mentions with different phrasing
- **No Inference**: Cannot infer indication from symptoms or conditions
- **Exact Matching**: Requires indication names to closely match data

### 7. **Source Selection**

- **Rigid Rules**: Cannot dynamically adjust source preference
- **No Fusion**: Cannot combine information from both sources intelligently
- **Priority Issues**: May miss relevant information in non-selected source

### 8. **Safety Guardrails**

- **Not Comprehensive**: Cannot catch all forms of medical advice requests
- **No Liability Protection**: Disclaimer only, not legal protection
- **User Responsibility**: Relies on users to not misuse information

## 🔒 Safety and Compliance

### Medical Disclaimer

⚠️ **IMPORTANT**: This chatbot provides information retrieval only. It does NOT provide medical advice, diagnosis, or treatment recommendations. Always consult official prescribing information or a qualified healthcare professional for clinical decisions.

### Safety Features

1. **Medical Advice Refusal**: Automatically detects and refuses prescriptive queries
2. **Source Citations**: All responses cite their data sources
3. **Grounding Enforcement**: Only returns information from available data
4. **Unknown Handling**: Explicitly states when information is unavailable
5. **Clarification Requests**: Asks for missing information rather than guessing

## 📁 Project Structure

```
.
├── clinical_chatbot/
│   ├── backend/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application
│   │   ├── query_engine.py      # Query processing logic
│   │   ├── data_loader.py       # Data loading and parsing
│   │   ├── vector_store.py      # Vector embeddings and search
│   │   ├── session_manager.py   # Session and context management
│   │   └── logger.py            # Logging and metrics
│   ├── frontend/
│   │   └── app.py               # Streamlit UI
│   ├── logs/
│   │   └── chatbot.log          # Application logs
│   ├── requirements.txt         # Python dependencies
│   ├── run_backend.py           # Backend startup script
│   └── run_frontend.py          # Frontend startup script
├── tests/
│   ├── test_api_contract.py
│   ├── test_citations.py
│   ├── test_clarifications.py
│   ├── test_edge_cases.py
│   ├── test_followups.py
│   ├── test_grounding.py
│   ├── test_logging.py
│   ├── test_safety.py
│   ├── test_source_selection.py
│   └── test_utils.py
├── Pharma_Clinical_Trial_AllDrugs.xlsx
├── Pharma_Clinical_Trial_Notes.docx
└── README.md
```

## 🛠️ Technology Stack

- **Backend Framework**: FastAPI
- **Frontend Framework**: Streamlit
- **Vector Search**: FAISS (Facebook AI Similarity Search)
- **Embeddings**: Sentence Transformers (all-MiniLM-L6-v2)
- **Data Processing**: Pandas, python-docx, openpyxl
- **Testing**: Pytest, Hypothesis (property-based testing)
- **HTTP Client**: Requests

## 📈 Metrics and Logging

### Session Metrics

- Total turns
- Clarifications asked
- Unknown responses
- Doc queries
- Excel queries
- Combined queries

### Turn Logging

Each turn logs:
- Session ID
- Timestamp
- User message
- Source used
- Retrieved count
- Clarification flag
- Unknown flag
- Response preview

### Accessing Logs

- **UI**: View metrics in sidebar
- **API**: `GET /metrics?session_id={id}`
- **File**: `clinical_chatbot/logs/chatbot.log`
- **Export**: `POST /export-logs`
