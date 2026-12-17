"""Mail sync — full parse + ingest (upsert + triage + events), all mocked. No IMAP/DB/LLM."""

from __future__ import annotations

from contextlib import contextmanager
from email.message import EmailMessage

import pytest

from jarvis.mail import sync
from jarvis.mail.models import CachedMessage, Importance, Triage


def _raw(subject: str = "Hi", body: str = "hello body", frm: str = "a@b.com") -> bytes:
    m = EmailMessage()
    m["From"] = frm
    m["To"] = "me@x.com"
    m["Subject"] = subject
    m["Date"] = "Tue, 02 Jun 2026 09:00:00 +0000"
    m["Message-ID"] = "<abc@b.com>"
    m.set_content(body)
    return m.as_bytes()


def test_parse_full_keeps_real_sender_and_subject() -> None:
    msg = sync.parse_full(_raw(), uid="7", account="default")
    assert msg.from_addr == "a@b.com" and msg.subject == "Hi"  # raw, for client display
    assert "hello body" in msg.body_text and msg.received_at is not None
    assert msg.message_id == "<abc@b.com>" and msg.entity_ref.startswith("mail:")


def test_html_only_email_yields_readable_body() -> None:
    m = EmailMessage()
    m["From"] = "n@news.com"
    m["Subject"] = "Newsletter"
    m.set_content("<html><body><p>Hello there</p><script>track()</script>"
                  "<div>Second line</div></body></html>", subtype="html")
    msg = sync.parse_full(m.as_bytes(), uid="1", account="default")
    assert "Hello there" in msg.body_text and "Second line" in msg.body_text
    assert "track()" not in msg.body_text  # script/style dropped


def test_html_to_text_is_resilient() -> None:
    assert "Hi" in sync._html_to_text("<p>Hi</p>")
    assert sync._html_to_text("") == ""
    assert "Bye" in sync._html_to_text("<div>Bye<broken")  # malformed still yields text


def test_ingest_raw_upserts_triages_and_emits(monkeypatch: pytest.MonkeyPatch) -> None:
    upserted: list[CachedMessage] = []
    events: list = []

    @contextmanager
    def _fake_conn():
        yield object()

    monkeypatch.setattr(sync.repository, "existing_uids", lambda conn, acct, uids: set())
    monkeypatch.setattr(sync.repository, "upsert", lambda conn, m: upserted.append(m))
    monkeypatch.setattr(sync, "emit_event", events.append)
    monkeypatch.setattr(sync.triage, "classify",
                        lambda **k: Triage(importance=Importance.high, needs_reply=True,
                                           summary="urgent"))
    n = sync.ingest_raw([("7", _raw("Deadline"))], account="default", conn_factory=_fake_conn)
    assert n == 1
    assert upserted[0].subject == "Deadline" and upserted[0].triage.importance is Importance.high
    types = {e.type for e in events}
    assert "mail.received" in types and "mail.flagged_important" in types  # high → flagged


def test_ingest_normal_mail_is_not_flagged(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list = []

    @contextmanager
    def _fake_conn():
        yield object()

    monkeypatch.setattr(sync.repository, "existing_uids", lambda conn, acct, uids: set())
    monkeypatch.setattr(sync.repository, "upsert", lambda conn, m: None)
    monkeypatch.setattr(sync, "emit_event", events.append)
    monkeypatch.setattr(sync.triage, "classify", lambda **k: Triage())  # normal, no reply
    sync.ingest_raw([("8", _raw())], account="default", conn_factory=_fake_conn)
    assert {e.type for e in events} == {"mail.received"}  # not flagged


def test_ingest_skips_already_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    triaged: list = []

    @contextmanager
    def _fake_conn():
        yield object()

    # uid "9" already cached → skipped entirely (no upsert, no triage, no event).
    monkeypatch.setattr(sync.repository, "existing_uids", lambda conn, acct, uids: {"9"})
    monkeypatch.setattr(sync.repository, "upsert", lambda conn, m: triaged.append(m))
    monkeypatch.setattr(sync, "emit_event", lambda e: None)
    monkeypatch.setattr(sync.triage, "classify", lambda **k: triaged.append("TRIAGED") or Triage())
    n = sync.ingest_raw([("9", _raw())], account="default", conn_factory=_fake_conn)
    assert n == 0 and triaged == []  # no re-triage / re-upsert of seen mail


def test_parse_full_missing_message_id_is_none() -> None:
    m = EmailMessage()
    m["From"] = "a@b.com"
    m["Subject"] = "No MID"
    m.set_content("hello")
    msg = sync.parse_full(m.as_bytes(), uid="10", account="default")
    assert msg.message_id is None


def test_sync_account_enforces_egress_and_passes_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import imaplib

    from jarvis.connectors.mail import MailAccount
    from jarvis.security.egress import EgressBlocked

    acct = MailAccount("default", "imap.evil.lan", 993, "U", "P")
    monkeypatch.setattr("jarvis.connectors.mail._accounts", lambda: [acct])
    monkeypatch.setattr(
        "jarvis.security.secrets.get_provider",
        lambda: type("P", (), {"required": staticmethod(lambda k: "v")})(),
    )

    monkeypatch.setattr("jarvis.security.egress.allowed", lambda host: False)
    with pytest.raises(EgressBlocked):
        sync.sync_account()

    seen: dict = {}

    class _FakeIMAP:
        def __init__(self, host: str, port: int, *, timeout: int | None = None) -> None:
            seen["host"], seen["port"], seen["timeout"] = host, port, timeout

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def login(self, u, p):
            return "OK", []

        def select(self, mailbox):
            return "OK", [b"0"]

        def search(self, *a):
            return "OK", [b""]

    @contextmanager
    def _fake_conn():
        yield object()

    monkeypatch.setattr("jarvis.security.egress.allowed", lambda host: True)
    monkeypatch.setattr(imaplib, "IMAP4_SSL", _FakeIMAP)
    monkeypatch.setattr(sync.db, "connect", _fake_conn)
    monkeypatch.setattr(sync.repository, "existing_uids", lambda conn, acct, uids: set())
    assert sync.sync_account() == 0
    assert seen == {"host": "imap.evil.lan", "port": 993, "timeout": 30}
