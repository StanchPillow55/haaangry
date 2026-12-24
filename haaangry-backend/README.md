# haaangry-backend — FastAPI MVP

TikTok-style food feed backend for the **haaangry** hackathon app. Serves a local video feed, mock ordering, lightweight recipe links, and LLM-assisted recommendations. iOS is “online-first, offline-safe.”

---

## Quick start

```bash
# Python 3.11 recommended
python -m venv .venv && source .venv/bin/activate

pip install -r requirements.txt

# Optional: without it, /recipes and /recommend use keyword fallbacks
export ANTHROPIC_API_KEY="<your key>"

# Optional overrides
export FEED_JSON="./data/videos.json"        # video metadata + download_path entries
export DOWNLOAD_DIR="./data/downloads"       # where the .mp4 files live

# Run
./run.sh        # HOST=0.0.0.0 ./run.sh to reach it from a phone
# API: http://127.0.0.1:8000
```

> The iOS app defaults to `http://127.0.0.1:8000`. There is no login and CORS is
> open: with `HOST=0.0.0.0`, anyone on the network can spend your API key.

---

## Project layout

```
app/
  main.py            # FastAPI app + endpoints
  config.py          # FEED_JSON, DOWNLOAD_DIR, demo profile
  data_loader.py     # flattens videos.json and builds playable feed
  mock_data.py       # stub restaurants/menu for intents → options
  schemas.py         # Pydantic models shared with iOS
  fallbacks.py       # answers without Claude
  src/ClaudeClient.py# Anthropic helper, with and without web search
data/
  downloads/         # local .mp4 files (served at /videos); not in git
  videos.json        # enriched YouTube metadata + download_path
  restaurants.json   # demo catalog for /recommend: 20 restaurants, 20 dishes each
tests/               # unittest, Claude faked
```

---

## Environment and tools

- Python 3.11 or later, FastAPI, Uvicorn, Pydantic.
- `ANTHROPIC_API_KEY` for `/recipes` (with Claude's web tools) and `/recommend`.
- CORS: `allow_origins=["*"]` for demo.
- Static serving: if `DOWNLOAD_DIR` resolves, it is mounted at `/videos`.

---

## Data model

The request and response types are in `app/schemas.py` and match the app's Swift
models. Money is in integer cents. Nothing is stored: there is no database.

---

## How video feed works

- `data/videos.json` holds per-topic arrays of YouTube items. Each kept item must have a **download_path** pointing to a local `.mp4` in `data/downloads/`.
- On startup, `data_loader.load_raw` flattens all topics to a list. Videos are looked up by file name in `DOWNLOAD_DIR` (`run.sh` sets it to `data/downloads`). If the dir exists, FastAPI serves it at `/videos`, and `/feed` returns playable URLs like `http://127.0.0.1:8000/videos/<id>.mp4`.
- Items without a resolvable local file are skipped so AVPlayer never tries to stream a YouTube watch page.

---

## API surface

Base URL: `http://127.0.0.1:8000`

### GET `/feed` → `[Video]`
Returns playable feed items.
```json
[
  {
    "id": "pgbrAtWxPKc",
    "url": "http://127.0.0.1:8000/videos/pgbrAtWxPKc.mp4",
    "thumb_url": "...",
    "title": "Food Review less than $10",
    "description": "",
    "tags": [],
    "like_count": 274819,
    "comment_count": 1000
  }
]
```

### GET `/order/options?video_id={id}&title={optional}` → `OrderOptions`
Rule-based intent and options from `mock_data.py`.
```json
{
  "video_id":"pgbrAtWxPKc",
  "intent":"Spicy Ramen",
  "top_restaurants":[{"id":"r1","name":"Ramen Cart","delivery_eta_min":25,"delivery_eta_max":40,"delivery_fee_cents":199}],
  "prefill":[{"menu_item_id":"m1","name_snapshot":"Spicy Tonkotsu Ramen","price_cents_snapshot":1399,"quantity":1}],
  "suggested_items":[{"id":"m2","restaurant_id":"r1","name":"Gyoza (6pc)","price_cents":599,"tags":["dumplings"]}]
}
```

### POST `/orders` → `Order`
Confirms immediately for demo. Returns 422 if the order is empty or its totals do
not add up.
```json
{
  "id":"o1",
  "user_id":"u1",
  "restaurant_id":"r1",
  "status":"confirmed",
  "items":[{"menu_item_id":"m1","name_snapshot":"Spicy Tonkotsu Ramen","price_cents_snapshot":1399,"quantity":1}],
  "subtotal_cents":1399,
  "delivery_fee_cents":199,
  "total_cents":1598,
  "eta_minutes":30
}
```

### POST `/llm/text` and `/llm/voice` → intent + top restaurants
Input: `{ "user_text": "birria tacos", "recent_video_id": "..." }` or `{ "transcript": "..." }`.  
Same keyword rules as `/order/options`; Claude is not used.

### GET `/recipes?video_id={id}` → `RecipeLinksResult`
Runs two Claude web searches with JSON-only prompts. Returns up to 3 article links and 3 YouTube links, titled `Read: …` and `Watch: …`. If both searches fail, returns one web search link and one YouTube search link.

### GET `/profile` → `Profile`
Static demo profile from `config.PROFILE`.

### GET `/orders/history` → `{ "orders": [] }`
Empty for MVP.

### POST `/recommend` → `RecommendOut`
Claude picks 3 restaurants from `data/restaurants.json` and 3 items per restaurant. Unknown or missing picks are filled by keyword matching, so the answer always has 3 of each. The server then maps to `MenuItem` models and computes `avg_price_cents`.
```json
{
  "recommendations":[
    {
      "restaurant_id":"mcdonalds_e_santa_clara_sj",
      "restaurant_name":"McDonald's – 1299 E Santa Clara St",
      "menu_url":"https://...",
      "items":[{"id":"mcdonalds_e_santa_clara_sj::big-mac","restaurant_id":"mcdonalds_e_santa_clara_sj","name":"Big Mac","price_cents":649}],
      "avg_price_cents":649
    }
  ]
}
```

### POST `/confirm` → placeholder
Echoes the selection for UI flow demos.

---

## Contracts and error handling

- Payloads are small and explicit. Integers for money. Client computes totals and server verifies on `/orders`.
- When a request fails, the app shows bundled samples (feed, recipes, recommendations, order options, profile) or a message (chat, voice).
- `/order/options` and `/recipes` also have “compat” routes that tolerate clients that URL-encoded the `?` into the path.

---

## LLM integration

- `src/ClaudeClient.py` wraps Anthropic with two helpers:
  - `ask_enforce_json(...)`: asks for JSON, cuts it out of the reply and minifies it.
  - `ask_web_enforce_json(...)`: enables `web_search_20250305` and `web_fetch_20250910` with citations, then returns minified JSON.
- Used by `/recipes` and `/recommend`. If the key is missing or a call fails, they use `app/fallbacks.py`.

---

## Fixtures and data prep

The catalog in `data/videos.json` lists 226 YouTube videos; 221 have a
`download_path` from the original machine. Only the file name matters. To download
them, run this from `data/` (`ffmpeg` must be installed). Check that you may use the
videos:

```bash
python -c "import download; download.main('videos.json', 'videos_downloaded.json')"
```

To collect a new set instead, run `python collect_topics.py`, then `python
download.py`, and point `FEED_JSON` at
`youtube_video_links_enriched_downloaded.json`.

---

## Tests

```bash
python -m unittest discover -s tests
```

They cover orders, matching, recipes, the feed and the Claude helper with a fake
Claude. Real Claude answers and the YouTube scripts are not tested.

---

## Testing with curl

```bash
curl -s http://127.0.0.1:8000/feed | jq length
curl -s "http://127.0.0.1:8000/order/options?video_id=pgbrAtWxPKc" | jq .intent
curl -s -X POST http://127.0.0.1:8000/orders   -H 'content-type: application/json'   -d '{"id":"o1","user_id":"u1","restaurant_id":"r1","status":"created","items":[{"menu_item_id":"m1","name_snapshot":"Spicy Tonkotsu Ramen","price_cents_snapshot":1399,"quantity":1}],"subtotal_cents":1399,"delivery_fee_cents":199,"total_cents":1598,"eta_minutes":0}'
```

---

## Known limitations

- Menus, restaurants, delivery, and payments are mocked.
- No auth; single static profile.
- Speech recognition is client-side; transcripts are posted to the backend as text only.
- No persistent DB yet; swap to Postgres later.

---

## License

Hackathon demo only. No production guarantees.
