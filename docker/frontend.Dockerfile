FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY clinical_chatbot/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir streamlit==1.28.2 requests==2.31.0

COPY clinical_chatbot/frontend/app.py /app/frontend/app.py

EXPOSE 8501

CMD ["streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
