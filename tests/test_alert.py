from unittest.mock import patch

import requests

from src.alert import WebhookAlerter


def test_disabled_does_not_post():
    with patch("src.alert.requests.post") as p:
        a = WebhookAlerter("http://x", enabled=False)
        ok = a.send({"event_id": "x"}, 0.9)
        assert ok is False
        p.assert_not_called()


def test_send_ok():
    with patch("src.alert.requests.post") as p:
        p.return_value.status_code = 200
        p.return_value.raise_for_status.return_value = None
        a = WebhookAlerter("http://x", enabled=True, retries=0)
        ok = a.send({"event_id": "e1", "user_id": 1, "amount": 5.0, "ts": 1.0}, 0.7)
        assert ok is True
        assert p.call_count == 1


def test_send_retries_and_gives_up():
    with patch("src.alert.requests.post", side_effect=requests.ConnectionError("x")) as p:
        a = WebhookAlerter("http://x", enabled=True, retries=2, backoff=0.0)
        ok = a.send({"event_id": "e1"}, 0.99)
        assert ok is False
        # initial attempt + 2 retries = 3 calls
        assert p.call_count == 3


def test_recovers_on_second_attempt():
    class _OkResponse:
        def raise_for_status(self):
            return None

    seq = [requests.ConnectionError("x"), _OkResponse()]
    with patch("src.alert.requests.post", side_effect=seq) as p:
        a = WebhookAlerter("http://x", enabled=True, retries=2, backoff=0.0)
        ok = a.send({"event_id": "e1"}, 0.7)
        assert ok is True
        assert p.call_count == 2
