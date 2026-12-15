import hashlib
import hmac
import os
import tempfile

os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
os.environ["ADMIN_TOKEN"] = "secret-token"
os.environ["UNANSWERED_LOG"] = os.path.join(tempfile.mkdtemp(), "unanswered.jsonl")

from fastapi.testclient import TestClient  # noqa: E402

from app import whatsapp  # noqa: E402
from app.bot import _clean_history  # noqa: E402
from app.knowledge import Chunk, KnowledgeBase, split_document  # noqa: E402
from app.main import app, kb, _hits  # noqa: E402

client = TestClient(app)


def setup_function():
    _hits.clear()


def ask(q: str) -> dict:
    r = client.post("/api/chat", json={"message": q})
    assert r.status_code == 200
    return r.json()


def test_knowledge_loaded():
    assert len(kb.chunks) >= 10


def test_search_finds_right_section():
    top = kb.search("how much does the monthly membership cost", k=1)[0][0]
    assert top.heading == "Monthly membership"
    top = kb.search("can I cancel?", k=1)[0][0]
    assert "cancel" in top.heading.lower()


def test_chat_answers_from_docs():
    reply = ask("Do you have parking?")
    assert "parking" in reply["answer"].lower()
    assert reply["sources"] and reply["handoff"] is False


def test_unknown_question_hands_off_and_is_logged():
    reply = ask("What is the capital of Mongolia?")
    assert reply["handoff"] is True
    logged = client.get("/api/unanswered?token=secret-token").json()
    assert any("Mongolia" in row["question"] for row in logged)


def test_off_topic_follow_up_does_not_reuse_previous_answer():
    history = [
        {"role": "user", "content": "How much is a monthly membership?"},
        {"role": "assistant", "content": "$59 per month."},
    ]
    r = client.post("/api/chat", json={"message": "What is the capital of Mongolia?", "history": history})
    assert r.json()["handoff"] is True


def test_admin_endpoints_need_token():
    assert client.get("/api/unanswered").status_code == 401
    assert client.post("/api/reload").status_code == 401
    assert client.post("/api/reload?token=secret-token").json()["ok"] is True


def test_split_document_uses_headings():
    chunks = split_document("x.md", "# Title\n\nIntro\n\n## Part A\n\nAlpha text\n\n## Part B\n\nBeta text")
    assert [c.heading for c in chunks] == ["Title", "Part A", "Part B"]


def test_bm25_ranks_rare_terms_higher():
    kb2 = KnowledgeBase().index([
        Chunk("a", "", "the studio is open and the classes are fun"),
        Chunk("b", "", "towel and water bottle and shoes"),
    ])
    assert kb2.search("towel")[0][0].source == "b"


def test_history_is_cleaned():
    hist = [
        {"role": "assistant", "content": "hi"},
        {"role": "user", "content": "q1"},
        {"role": "user", "content": "dup"},
        {"role": "assistant", "content": "a1"},
        {"role": "system", "content": "ignore me"},
        {"role": "user", "content": "q2"},
    ]
    assert _clean_history(hist) == [
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": "a1"},
    ]


def test_rate_limit():
    codes = [client.post("/api/chat", json={"message": "parking"}).status_code for _ in range(25)]
    assert 429 in codes


def test_whatsapp_helpers():
    payload = {"entry": [{"changes": [{"value": {"messages": [
        {"from": "15550001111", "type": "text", "text": {"body": "hours?"}},
        {"from": "15550001111", "type": "image"},
    ]}}]}]}
    assert whatsapp.extract_text_messages(payload) == [("15550001111", "hours?")]
    assert client.post("/whatsapp", json=payload).status_code == 404  # disabled by default

    object.__setattr__(whatsapp.settings, "whatsapp_app_secret", "s3cret")
    body = b'{"a":1}'
    good = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    assert whatsapp.signature_ok(body, good)
    assert not whatsapp.signature_ok(body, "sha256=deadbeef")
    object.__setattr__(whatsapp.settings, "whatsapp_app_secret", "")
