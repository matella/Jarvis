

def test_atom_link_prefers_alternate_over_self() -> None:
    # An Atom entry with a rel=self .rss.xml link first + the real article as rel=alternate.
    from jarvis.connectors.feeds import parse_feed
    xml = b"""<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>Test</title>
        <id>urn:x</id>
        <link href="https://site/article~123.rss.xml"/>
        <link href="https://short.site/p.abc" rel="alternate" title="Test"/>
        <link href="https://img/x.jpg" rel="enclosure" type="image/jpeg"/>
        <summary>body</summary>
      </entry>
    </feed>"""
    items = parse_feed(xml)
    assert items[0].link == "https://short.site/p.abc"


def test_poll_once_continues_after_malformed_feed(monkeypatch) -> None:
    from contextlib import contextmanager

    from jarvis.connectors import feeds

    cfg = type("S", (), {
        "feed_urls": ["https://bad.example/rss", "https://good.example/rss"],
        "feed_max_items": 10,
    })()

    @contextmanager
    def _fake_conn():
        yield object()

    bad_xml = b"<html><body>not xml <unclosed>"
    good_xml = (
        b'<?xml version="1.0"?><rss><channel><item>'
        b"<title>Good</title><guid>g1</guid><link>https://good.example/1</link>"
        b"</item></channel></rss>"
    )

    def fake_req(url: str, *, timeout: float = 15):
        payload = bad_xml if "bad" in url else good_xml
        return type("R", (), {"read": staticmethod(lambda: payload)})()

    emitted: list = []
    monkeypatch.setattr(feeds, "get_settings", lambda: cfg)
    monkeypatch.setattr(feeds.db, "connect", _fake_conn)
    monkeypatch.setattr(feeds, "guarded_request", fake_req)
    monkeypatch.setattr(feeds, "_already_seen", lambda conn, ref: False)
    monkeypatch.setattr(feeds, "emit_event", emitted.append)

    assert feeds.poll_once() == 1
    assert len(emitted) == 1 and emitted[0].payload["title"] == "Good"
