import logging
import os
import secrets

import sacrebleu
import torch
import uvicorn
from fastapi import FastAPI, Form, Header, HTTPException, status
from fastapi.responses import PlainTextResponse
from transformers import MarianMTModel, MarianTokenizer

logging.getLogger("uvicorn.access").disabled = True
logging.getLogger("transformers").setLevel(logging.ERROR)

MODEL_NAME = "Helsinki-NLP/opus-mt-ru-en"
PASSWORD = os.environ.get("APP_PASSWORD", "demo")
PORT = int(os.environ.get("APP_PORT", "7860"))
SSL_CERTFILE = os.environ.get("SSL_CERTFILE")
SSL_KEYFILE = os.environ.get("SSL_KEYFILE")
MAX_LEN = 512
NUM_BEAMS = 4

print("Loading model...", flush=True)
tokenizer = MarianTokenizer.from_pretrained(MODEL_NAME)
model = MarianMTModel.from_pretrained(MODEL_NAME)
model.eval()

with torch.no_grad():
    _warm = tokenizer(["Привет, мир!"], return_tensors="pt")
    model.generate(**_warm, max_length=32, num_beams=NUM_BEAMS)
print("Model loaded.", flush=True)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def check_password(provided: str | None) -> None:
    if provided is None or not secrets.compare_digest(provided, PASSWORD):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="access denied",
        )


def translate(text: str) -> str:
    with torch.no_grad():
        batch = tokenizer(
            [text], return_tensors="pt", truncation=True, max_length=MAX_LEN
        )
        gen = model.generate(**batch, max_length=MAX_LEN, num_beams=NUM_BEAMS)
        return tokenizer.batch_decode(gen, skip_special_tokens=True)[0]


USAGE = f"""MT demo: RU -> EN  (Helsinki-NLP/opus-mt-ru-en)

curl -sS http://<host>:{PORT}/translate \\
  -H 'X-Password: <password>' \\
  --data-urlencode 'source=Привет, как дела?' \\
  --data-urlencode 'reference=Hello, how are you?'

`reference` опционально; если задан — посчитаются BLEU и chrF++.
"""


@app.get("/", response_class=PlainTextResponse)
def index() -> str:
    return USAGE


@app.post("/translate", response_class=PlainTextResponse)
def do_translate(
    source: str = Form(...),
    reference: str = Form(""),
    x_password: str | None = Header(default=None, alias="X-Password"),
) -> str:
    check_password(x_password)

    src = source.strip()
    if not src:
        raise HTTPException(status_code=400, detail="empty source")

    hyp = translate(src)

    lines = [f"Translation: {hyp}"]
    ref = reference.strip()
    if ref:
        bleu = sacrebleu.sentence_bleu(hyp, [ref]).score
        chrf = sacrebleu.sentence_chrf(hyp, [ref], word_order=2).score
        lines.append(f"BLEU:        {bleu:.2f}")
        lines.append(f"chrF++:      {chrf:.2f}")

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT,
        access_log=False,
        log_level="warning",
        ssl_certfile=SSL_CERTFILE,
        ssl_keyfile=SSL_KEYFILE,
    )
