# WOSCE GastroAI — runnable demo MVP

Fictional English-language WOSCE Café. QR registration, a guest concierge, real SQLite table reservations, a menu RAG tool, simulated WhatsApp inbox and an owner dashboard. All restaurant data is fictional. Do not enter real contact details or private customer information.

## 1. Install on Ubuntu

Extract this ZIP into a **new directory**; do not overwrite your earlier project. Open a terminal in the extracted `WOSCE_GastroAI` directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Python 3.11 or 3.12 is a conservative choice if dependencies fail on Python 3.14. This project uses the `agents/` directory consistently. Use `python -m ...` for module commands from the project root.

Install Ollama separately if needed. Ensure the Ollama service is running (`ollama list` should work).

```bash
ollama pull qwen3:1.7b
ollama pull nomic-embed-text
python app.py
```
type:
    ```bash
hostname -I

you will see a your ip : 
Open http://<yourip> in your browser. The owner access key is printed in your terminal. Visit http://<yourip>/owner and enter that key. The key changes on restart unless `OWNER_KEY` is set in the environment. For a faster or more capable model, set `OLLAMA_MODEL=qwen3:4b` (after pulling it) if your hardware permits.

The default mode uses real Ollama + LangChain + LangGraph. A small model can make mistakes in tool selection; test it before demo day. The first menu request creates embeddings and caches them locally. No external LLM API key is needed.

## 2. Offline smoke test (no Ollama)

```bash
DEMO_OFFLINE=1 python app.py
```

This uses a clearly labeled scripted fallback, not agentic AI. Useful for checking the interface, booking, coupons and dashboard when Ollama is unavailable. It handles the supplied sample prompts, not arbitrary multi-turn conversations.

## 3. Suggested demo walkthrough

1. Open the guest page and enter a fictional nickname, optional fictional birthday, and opt in to simulated promotions.
2. A 14-day free appetizer coupon appears in the simulated WhatsApp inbox.
3. Ask: `Book a table for 4 guests tomorrow at 19:00`. Confirm the proposed reservation with the button. Check the owner dashboard for the real SQLite record.
4. Ask: `How much is the Margherita pizza?` (22 GEL in the fictional menu). In AI mode this should call menu retrieval.
5. Ask: `Does chocolate cake contain peanuts?` This records a staff request and does not guarantee allergy safety.
6. Open the owner dashboard, enter `Offer 20% off pizza tonight from 17:00 to 19:00`, and generate a campaign draft. Review it before approving the simulated send. The guest inbox updates automatically.
7. Use the birthday, 30-days-away and visit-completed buttons. Each simulated event runs once per guest and updates the inbox. The visit event increments the visit count and creates an honest-feedback request with a placeholder review link.
8. Send `I have a complaint about bad service` in guest chat. Check the owner review queue and approve the sample apology if desired.
9. Show the seven-day metrics, reservations, CRM and message log to judges.

## 4. QR code on phones (same Wi-Fi)

The default server binds only to your own computer. For a trusted private demonstration network, find your laptop's LAN IP (`hostname -I`), replace `192.168.1.50` below with that address, and restart the app:

```bash
HOST=0.0.0.0 PUBLIC_BASE_URL=http://192.168.1.50:5000 python app.py
```

Open the displayed LAN address on your phone first. Both devices must be on the same reachable network; guest Wi-Fi isolation or a firewall may block this. The dashboard and landing page show the QR code. Do not expose this Flask development server publicly. No cloud host or public URL is provisioned by this ZIP. For public deployment, use an appropriately secured WSGI host, HTTPS and authenticated access; local Ollama must also be reachable from the backend.

## 5. Project architecture

- `app.py`: Flask routes, browser session/CSRF protection, owner access and booking confirmation.
- `agents/graph.py`: actual LangGraph assistant/tool loop and in-memory checkpoints.
- `agents/llm.py`: ChatOllama configuration.
- `agents/service.py`: shared service, deterministic safety escalation and optional offline fallback.
- `tools/`: availability, booking proposal, menu retrieval and staff escalation.
- `database/`: SQLite CRM, reservations, coupons, campaign approval, events and reports.
- `rag/`: Ollama embeddings + cosine similarity retrieval over fictional `data/menu.json`. A small JSON cache replaces ChromaDB to keep installation lighter.
- `integrations/whatsapp.py`: simulated message adapter; no live WhatsApp connection or credentials.
- `templates/`, `static/`: responsive customer and owner interfaces.
- `tests/`: isolated database tests and a Flask offline smoke test.

Booking proposals are not reservations. Explicit website approval invokes a transactional database function with an overlap check and a one-use proposal token. This is human-in-the-loop at the application layer rather than LangGraph `interrupt()`. Chat history is in memory; the database remains on disk.

## 6. Tests

```bash
python -m unittest tests.test_core -v
python -m unittest tests.test_web -v
```

Core tests cover booking overlaps, decline, ownership of confirmation tokens, campaign opt-in, idempotent demo events and staff approval. The web test uses the offline mode. To test the actual AI, run the app without `DEMO_OFFLINE=1` and follow the walkthrough. In the build environment the five core tests passed, Python/JS syntax and Jinja template parsing passed. Flask, LangGraph and Ollama were unavailable there, so the web and live-model paths were not executed there.

## 7. MVP limitations / roadmap

Live WhatsApp API, scheduled delivery (APScheduler), real review link, referrals, cancellation, coupon redemption, production authentication and persistent graph state are not implemented. Birthday and inactivity actions are explicitly simulated, not scheduled. Complaint replies are canned drafts for approval; marketing copy uses Ollama in AI mode. Reports are database counts, not automatic weekly AI summaries. No real phone number is collected in the UI. The local demo is not intended for real customer data or real reservations. The data file is created on first run; to reset the demo, stop the server and move `data/gastro.db` to a backup location before restarting. See `.env.example` for supported shell environment variables (not auto-loaded).

## Live demo dashboard

Run on a trusted shared Wi-Fi network: `hostname -I`, then `HOST=0.0.0.0 PUBLIC_BASE_URL=http://YOUR_LAPTOP_LAN_IP:5000 python app.py`. Replace the placeholder with the laptop Wi-Fi IPv4 address. Open `/owner` on the laptop, log in with the printed key, and project the QR code. Phones must use the same network, without client isolation. Test with two phones first. Dashboard updates every two seconds via the authenticated `/owner/live` endpoint, with new guests, coupons, bookings, pending requests and activity metadata. No raw chat transcript is collected by this activity log; staff requests remain visible as before. Use fictional data only. No live WhatsApp or public hosting is included.
