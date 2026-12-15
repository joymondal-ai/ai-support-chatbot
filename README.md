# AI Support Chatbot (RAG)

**A support assistant that actually knows your business.** Drop your FAQs, policies, price lists and manuals into a folder, add one `<script>` tag to your website, and customers get instant, accurate answers 24/7, with sources, on your website and on WhatsApp.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Claude](https://img.shields.io/badge/AI-Claude-D97757)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Cloud%20API-25D366?logo=whatsapp&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Why this one is different

Most chatbots either know nothing about your business or confidently make things up. This one:

- **Answers only from your documents** (retrieval-augmented generation) and shows the source of every answer
- **Says "I don't know" and hands off to a human** instead of guessing prices or policies
- **Logs every unanswered question**, so you know exactly which help article to write next
- **Works with no vector database and no embedding bill**: built-in BM25 search, a single small Python service
- **Keeps working without AI**: with no API key it returns the best matching passage from your docs
- **Speaks your customer's language** and is hardened against prompt injection

```mermaid
flowchart LR
    U[Customer] -->|website widget| A[/api/chat/]
    W[WhatsApp] -->|Cloud API webhook| A
    A --> S[BM25 search over<br/>knowledge/ folder]
    S --> C{Claude<br/>answer + sources}
    C -->|answered| U
    C -->|not in docs| H[Human handoff +<br/>unanswered log]
```

## Quick start (2 minutes)

```bash
git clone https://github.com/joymondal-ai/ai-support-chatbot.git
cd ai-support-chatbot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then set ANTHROPIC_API_KEY, BUSINESS_NAME, SUPPORT_CONTACT
uvicorn app.main:app --reload
```

Open <http://localhost:8000> and click the chat bubble. The demo ships with sample content for a fictional gym. Try:

- *"How much is a monthly membership?"*
- *"Can I cancel?"*
- *"Do you have parking?"*
- *"What's the capital of Mongolia?"* (watch it hand off politely)

### Docker

```bash
docker build -t ai-support-chatbot .
docker run -p 8000:8000 --env-file .env -v $(pwd)/knowledge:/app/knowledge -v bot-data:/data ai-support-chatbot
```

## Use your own content

1. Delete the sample files in `knowledge/`.
2. Add your own `.md`, `.txt` or `.pdf` files. Markdown headings (`## Refund policy`) make the best sections.
3. Restart, or call `POST /api/reload` with your admin token.

## Add it to any website

```html
<script src="https://YOUR-SERVER/static/chat-widget.js"
        data-endpoint="https://YOUR-SERVER/api/chat"
        data-title="Support"
        data-color="#0f766e"
        data-greeting="Hi! How can I help?"></script>
```

Works on WordPress, Shopify, Webflow, Wix, Squarespace and custom sites. Set `ALLOWED_ORIGINS` to your domain in production.

## WhatsApp

1. Create an app in Meta for Developers and add the WhatsApp product.
2. Set `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN` and `WHATSAPP_APP_SECRET` in `.env`.
3. Set the webhook URL to `https://YOUR-SERVER/whatsapp` with the same verify token and subscribe to `messages`.

Incoming signatures are verified, and replies are sent in the background so Meta always gets a fast `200`.

## API

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/chat` | public | `{"message": "...", "history": [...]}` returns `{answer, sources, handoff}` |
| `POST` | `/api/reload` | admin token | Re-index the knowledge folder |
| `GET` | `/api/unanswered` | admin token | Questions the bot could not answer |
| `GET/POST` | `/whatsapp` | Meta signature | WhatsApp webhook |
| `GET` | `/health` | public | Status, chunk count, AI and WhatsApp on/off |

## Configuration

See [.env.example](.env.example). Key settings: `ANTHROPIC_API_KEY`, `BUSINESS_NAME`, `BOT_NAME`, `SUPPORT_CONTACT`, `KNOWLEDGE_DIR`, `ADMIN_TOKEN`, `ALLOWED_ORIGINS`, `CLAUDE_MODEL` (default `claude-opus-5-5`), `CLAUDE_EFFORT` (default `low`, which keeps it fast and cheap).

## Tests

```bash
pip install pytest httpx
pytest -q
```

## Ideas to extend

- Live-agent handoff into Slack, Intercom, Zendesk or email
- Sync the knowledge base from Google Drive, Notion or your help center
- Order-status lookups from Shopify / WooCommerce
- Messenger, Instagram and Telegram channels
- Analytics: top questions, satisfaction, deflection rate

---

## Want this trained on your business?

**[AI Xperts Hub](https://aixpertshub.com)** is a video production studio for brands and agencies (AI video ads, motion graphics, product films and editing) with an AI automation team that builds systems like this one. We set up the knowledge base, match your brand, connect WhatsApp and your helpdesk, and host it for you.

**[Get in touch at aixpertshub.com](https://aixpertshub.com)**

## License

MIT: free to use, modify and sell. See [LICENSE](LICENSE).
