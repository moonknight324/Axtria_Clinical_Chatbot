FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=1

WORKDIR /app

# Install dependencies first (cached layer)
COPY clinical_chatbot/requirements.txt /app/clinical_chatbot/requirements.txt
# Install CPU-only torch first (PyPI default pulls multi-GB CUDA wheels on Linux),
# then the rest of the requirements (sentence-transformers sees torch as satisfied)
# Use minimal torch for memory efficiency
RUN pip install --no-cache-dir torch==2.1.0 --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir -r /app/clinical_chatbot/requirements.txt

# Pre-download the embedding model into the image so container boots are fast
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy application code and data files
# Layout matches the repo so backend/main.py's relative paths resolve:
#   /app/clinical_chatbot/backend/...  and  /app/Pharma_*.docx/.xlsx
COPY clinical_chatbot/backend /app/clinical_chatbot/backend
COPY clinical_chatbot/frontend /app/clinical_chatbot/frontend
COPY clinical_chatbot/sample_logs.json /app/clinical_chatbot/sample_logs.json
COPY clinical_chatbot/requirements.txt /app/clinical_chatbot/requirements.txt
COPY Pharma_Clinical_Trial_Notes.docx /app/Pharma_Clinical_Trial_Notes.docx
COPY Pharma_Clinical_Trial_AllDrugs.xlsx /app/Pharma_Clinical_Trial_AllDrugs.xlsx

WORKDIR /app/clinical_chatbot

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
