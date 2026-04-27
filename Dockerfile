FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf \
    TRANSFORMERS_OFFLINE=0

WORKDIR /app

RUN pip install --no-cache-dir torch==2.5.1 \
    --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN python -c "from transformers import MarianMTModel, MarianTokenizer; \
    MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-ru-en'); \
    MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-ru-en')"

ENV TRANSFORMERS_OFFLINE=1 \
    HF_HUB_OFFLINE=1

COPY app.py .

EXPOSE 7860
CMD ["python", "app.py"]
