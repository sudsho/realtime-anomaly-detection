"""push anomaly alerts to a webhook."""
import logging
import time
from typing import Dict

import requests

log = logging.getLogger("anomaly.alert")


class WebhookAlerter:
    def __init__(
        self,
        url: str,
        enabled: bool = True,
        timeout: float = 1.5,
        retries: int = 2,
        backoff: float = 0.25,
    ):
        self.url = url
        self.enabled = enabled
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff

    def send(self, event: Dict, score: float) -> bool:
        if not self.enabled:
            return False
        payload = {
            "event_id": event.get("event_id"),
            "user_id": event.get("user_id"),
            "amount": event.get("amount"),
            "score": round(score, 4),
            "ts": event.get("ts"),
            "reason": "ensemble_anomaly",
        }
        last_err = None
        for attempt in range(self.retries + 1):
            try:
                r = requests.post(self.url, json=payload, timeout=self.timeout)
                r.raise_for_status()
                return True
            except requests.RequestException as exc:
                last_err = exc
                time.sleep(self.backoff * (2 ** attempt))
        log.warning("alert post failed after retries: %s", last_err)
        return False
