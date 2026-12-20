# Vakya-AI

A multilingual voice AI payment-collection agent built for India. It combines a FastAPI backend, a deterministic conversation state machine, a SQLite persistence layer, a frontend management dashboard, and Exotel/UPI integration (with a safe dry-run mode for local demos and testing).

## Features

- **Customer Management Dashboard:** View, search, filter, add, edit, and delete customer accounts (`frontend/`).
- **Simulated & Live Call Flow:** Trigger AI payment-reminder calls from the UI, step through identity verification and due-amount confirmation, and generate `upi://pay?...` links.
- **Dry-Run Safety Mode:** Runs end-to-end without dialing real phone numbers or sending real payments when `DRY_RUN=true`.
- **SQLite Persistence:** Stores call records and webhook `event_id` idempotency logs in `vakya.db` via `backend/database.py`.
- **Exotel Telephony Integration:** Outbound calling adapter in `voice/telephony.py` using Exotel's `/v1/Accounts/{sid}/Calls/connect` API.
- **Cost-Aware Architecture:** Designed around a ~₹1.69/min target (telephony, STT, TTS, LLM, and backend infrastructure) paired with pre-call filtering.

## Project Structure

```text
Vakya-AI/
├── backend/
│   ├── database.py         # SQLite schema & helpers (calls, webhook_events)
│   ├── main.py             # FastAPI app, CORS, /health, /call/initiate, /webhook/telephony
│   ├── requirements.txt    # Python dependencies (Python 3.9–3.14 compatible)
│   └── state_machine.py    # Conversation state transitions & replies
├── frontend/
│   ├── index.html          # Dashboard UI (served via Live Server)
│   ├── api.js              # Fetch wrapper for FastAPI backend
│   ├── customer.js         # Customer table, modal, Trigger AI Call & Send UPI Link flow
│   ├── app.js              # UI navigation and shared helpers
│   └── style.css           # Dashboard styling
├── voice/
│   ├── pipeline.py         # STT -> LLM -> TTS pipeline
│   ├── telephony.py        # Exotel outbound call adapter (with dry-run fallback)
│   └── cache_manager.py    # Audio/response caching
├── payments/
│   └── upi_whatsapp.py     # UPI link & WhatsApp reminder logic
├── tests/
│   └── smoke_test.py       # Backend smoke test
├── docs/                   # Project documentation
├── .env.example            # Template for environment variables
├── .gitignore              # Ignores .env, vakya.db, *.db, .venv
└── README.md
