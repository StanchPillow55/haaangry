# 🎯 Interview Prep - Haaangry

**Last Updated:** 2026-04-30
**Event:** CalHacks 12.0

---

## 60-90 Second STAR Pitch

### Situation
Food delivery apps disconnect content discovery from ordering—users watch food videos on TikTok but must switch apps to order, losing context and momentum.

### Task
Build a TikTok-style food feed that enables instant ordering directly from video content, with AI-powered recipe recommendations and restaurant matching.

### Action
- Built **FastAPI backend** with video feed serving, mock ordering, and LLM-powered recommendations
- Integrated **Claude/Anthropic** with web search tools for real-time recipe link discovery and restaurant matching
- Created **iOS Swift frontend** with TikTok-style vertical video feed and native ordering flow
- Designed **intent extraction system** mapping video titles to restaurant menus and menu items
- Implemented **dual LLM modes:** JSON-enforced responses for structured data, web search for recipe discovery

### Result

| Feature | Status | Evidence |
|---------|--------|----------|
| Video feed API | **Confirmed** | `/feed` endpoint serves playable URLs |
| Restaurant recommendations | **Confirmed** | `/recommend` returns 3 restaurants, 3 items each |
| Recipe link discovery | **Confirmed** | Claude web search returns article + YouTube links |
| Mock ordering flow | **Confirmed** | `/orders` endpoint with confirmation |
| iOS frontend | **Confirmed** | Swift app with fixtures fallback |

---

## Technical Deep Dive

### Architecture
- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic
- **LLM:** Claude Haiku 4.5 via Anthropic API with web tools
- **Frontend:** iOS Swift with AVPlayer for video playback
- **Data:** Local JSON catalogs (videos, restaurants, menus)

### API Endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /feed` | Returns playable video feed with local URLs |
| `GET /order/options` | Rule-based intent → restaurant/menu mapping |
| `POST /orders` | Mock order confirmation |
| `GET /recipes` | Claude web search for recipe articles + YouTube |
| `POST /recommend` | LLM picks 3 restaurants, 3 items each from catalog |
| `POST /llm/text` | Text intent → restaurant suggestions |
| `POST /llm/voice` | Voice transcript → restaurant suggestions |

### Claude Integration

**Two modes:**
1. `ask_enforce_json()` - Forces JSON output via system prompt + brace-slicing
2. `ask_web_enforce_json()` - Enables `web_search_20250305` and `web_fetch_20250910` tools

**Recipe flow:**
```
Video title/description → Claude web search → Up to 3 article links + 3 YouTube links → Flattened response
```

**Recommendation flow:**
```
Video metadata + Restaurant catalog → Claude picks 3 restaurants → Server maps to MenuItem models → avg_price_cents computed
```

---

## Drill-Down Q&A

### Q1: "How does video-to-order work?"

**Answer (Confirmed):**
1. User watches video in TikTok-style feed
2. Tap triggers `/order/options?video_id=X`
3. Backend extracts intent from video title
4. Returns matching restaurants, prefilled items, and suggestions
5. User confirms → `/orders` POST

**Evidence:** `app/main.py:89-101`, `app/mock_data.py`

### Q2: "How does the LLM recommend restaurants?"

**Answer (Confirmed):**
1. `/recommend` receives video_id
2. Looks up video title/description
3. Sends minimal restaurant catalog to Claude
4. Claude returns exactly 3 restaurant IDs + 3 item names each
5. Server maps to full MenuItem models with price_cents

**Evidence:** `app/main.py:373-455`

### Q3: "How do you enforce JSON from Claude?"

**Answer (Confirmed):**
- System prompt demands JSON-only output
- Brace-slicing extracts first `{...}` block
- Minification cleans whitespace
- Falls back to `{}` on parse failure

**Evidence:** `app/src/ClaudeClient.py:80-110`

### Q4: "What's the iOS fallback strategy?"

**Answer (Confirmed):**
- iOS is "online-first, offline-safe"
- On API error/timeout, app loads bundled fixture data
- User experience continues with demo content

**Evidence:** `README.md:172`

### Q5: "Why Claude web tools instead of scraping?"

**Answer (Confirmed):**
- `web_search_20250305` finds current recipe pages
- `web_fetch_20250910` retrieves with citations
- No scraping infrastructure needed
- Returns labeled article vs video links

**Evidence:** `app/src/ClaudeClient.py:53-78`, `app/main.py:226-255`

---

## Project Structure

```
haaangry/
├── haaangry-backend/
│   ├── app/
│   │   ├── main.py           # FastAPI endpoints
│   │   ├── config.py         # Environment config
│   │   ├── data_loader.py    # Video feed builder
│   │   ├── mock_data.py      # Intent → restaurant mapping
│   │   ├── schemas.py        # Pydantic models
│   │   └── src/
│   │       └── ClaudeClient.py  # Anthropic wrapper
│   └── data/
│       ├── videos.json       # Video metadata
│       └── restaurants.json  # Restaurant catalog
├── HaaangryFrontend/         # iOS Swift app
└── haaangry - slides - CalHacks 12.0.pdf
```

---

## Reflection

### Technical Debt (Confirmed)

| Item | Issue |
|------|-------|
| No persistent DB | In-memory state only |
| No auth | Single static profile |
| Mock payments | No real payment integration |
| Speech is client-side | Transcripts posted as text |

### What I'd Do Differently

| Change | Rationale |
|--------|-----------|
| Add PostgreSQL | Persist orders and user data |
| Real payment flow | Stripe integration |
| OAuth for delivery | Connect to DoorDash/Uber Eats APIs |
| Streaming responses | Better perceived latency for LLM calls |

---

## Quick Reference

| Topic | Evidence |
|-------|----------|
| API documentation | `README.md:84-163` |
| LLM integration | `README.md:175-180` |
| Data model | `README.md:58-71` |
| Known limitations | `README.md:209-214` |
