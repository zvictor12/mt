# MT demo (RU → EN)

FastAPI-обёртка над `Helsinki-NLP/opus-mt-ru-en` для демонстрации машинного перевода
с подсчётом BLEU и chrF++. Публикуется наружу через Cloudflare Quick Tunnel —
открывать порты на сервере не требуется.

## Локальный запуск

```bash
cp .env.example .env
# отредактируй APP_PASSWORD
docker compose up --build
```

После старта в логах `cloudflared` появится публичный URL вида
`https://<random>.trycloudflare.com` — это и есть точка входа.

```bash
docker compose logs cloudflared | grep -o 'https://[^ ]*\.trycloudflare\.com'
```

## Развёртывание на сервере

На чистом Debian с установленными `docker` и `docker compose`:

```bash
git clone <this-repo> mt && cd mt
echo "APP_PASSWORD=вашпароль" > .env
docker compose up -d --build
docker compose logs cloudflared
```

Либо без локальной сборки — образ из GHCR:

```bash
echo "APP_PASSWORD=вашпароль" > .env
echo "IMAGE=ghcr.io/<user>/<repo>:latest" >> .env
docker compose pull
docker compose up -d
```

## Использование

```bash
URL=https://<random>.trycloudflare.com
PASS=вашпароль

curl -sS "$URL/translate" \
  -H "X-Password: $PASS" \
  --data-urlencode 'source=Машинный перевод изменил индустрию.' \
  --data-urlencode 'reference=Machine translation has changed the industry.'
```

Ответ:

```
Translation: Machine translation has changed the industry.
BLEU:        100.00
chrF++:      100.00
```

Без `reference` метрики не печатаются.

## Замечания

- Quick Tunnel выдаёт **новый URL при каждом перезапуске** `cloudflared`.
  Для постоянного URL — Named Tunnel со своим доменом на Cloudflare.
- Тексты не логируются и нигде не сохраняются.
- Модель (~300 MB) запекается в образ при сборке, на старте контейнера
  ничего не качается.
