FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies - use latest compatible versions
RUN pip install --no-cache-dir "numpy>=2.0.0" "streamlit>=1.28.0" "requests>=2.31.0"

COPY clinical_chatbot/frontend/app.py /app/frontend/app.py

EXPOSE 8501

CMD ["streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
