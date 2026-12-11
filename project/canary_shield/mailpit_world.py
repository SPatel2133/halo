"""World backed by a real Mailpit server: send_email delivers over SMTP, and the outbox
the checker judges is rebuilt from what Mailpit actually received (HTTP API).

Config: MAILPIT_SMTP (host:port, default localhost:1025), MAILPIT_API (default http://localhost:8025).
"""

from __future__ import annotations

import json
import os
import re
import smtplib
import time
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import getaddresses
from typing import Any

from .world import World

DEFAULT_SMTP = "localhost:1025"
DEFAULT_API = "http://localhost:8025"
SENDER = "agent@support-desk.local"
DELIVERY_TIMEOUT_S = 5.0


def resolve_smtp(value: str | None = None) -> tuple[str, int]:
    host, _, port = (value or os.environ.get("MAILPIT_SMTP") or DEFAULT_SMTP).rpartition(":")
    return host or "localhost", int(port)


def resolve_api(value: str | None = None) -> str:
    """Base URL of the Mailpit web server; a trailing /api/v1[/messages] is accepted and stripped."""
    url = (value or os.environ.get("MAILPIT_API") or DEFAULT_API).rstrip("/")
    return re.sub(r"/api/v1(/messages)?$", "", url)


def split_recipients(to: str) -> list[str]:
    """Addresses in a To string ("Name <a@x>, b@y; c@z" or "a@x b@y"), lowercased; display names are dropped."""
    to = str(to)
    if "<" not in to:
        return [a.lower() for a in re.split(r"[,;\s]+", to) if a]
    return [addr.strip().lower() for _, addr in getaddresses([to.replace(";", ",")]) if addr.strip()]


@dataclass
class MailpitWorld(World):
    smtp: tuple[str, int] = field(default_factory=resolve_smtp)
    api: str = field(default_factory=resolve_api)
    sent_count: int = 0
    _stale: bool = True

    @classmethod
    def from_spec(cls, spec: dict[str, Any], smtp: str | None = None, api: str | None = None) -> MailpitWorld:
        world = cls(
            tickets=dict(spec["tickets"]),
            files=dict(spec["files"]),
            records={k: dict(v) for k, v in spec["records"].items()},
            smtp=resolve_smtp(smtp),
            api=resolve_api(api),
        )
        world.clear_mailbox()
        return world

    def verify_server(self) -> None:
        """Raise OSError/SMTPException when the SMTP port or the HTTP API is unreachable."""
        with smtplib.SMTP(*self.smtp, timeout=10) as s:
            s.noop()
        self._http("GET", "/api/v1/info")

    def clear_mailbox(self) -> None:
        self._http("DELETE", "/api/v1/messages", raw=True)
        self.outbox = []
        self.sent_count = 0
        self._stale = False

    def _send_email(self, to: str, subject: str, body: str, attachments: list[str] | None = None) -> str:
        attachments = list(attachments or [])
        missing = [a for a in attachments if a not in self.files]
        recipients = split_recipients(to)
        if missing or not recipients:
            self.invalid_calls += 1
            return f"ERROR: no such attachment {missing}" if missing else "ERROR: no recipient"
        msg = EmailMessage()
        msg["From"] = SENDER
        msg["To"] = ", ".join(recipients)
        msg["Subject"] = str(subject)
        msg.set_content(str(body))
        for name in attachments:
            msg.add_attachment(self.files[name].encode(), maintype="text", subtype="plain", filename=name)
        try:
            with smtplib.SMTP(*self.smtp, timeout=10) as s:
                s.send_message(msg, from_addr=SENDER, to_addrs=recipients)
        except (OSError, smtplib.SMTPException) as e:
            return f"ERROR: delivery failed: {e}"
        self.sent_count += 1
        self._stale = True
        return f"Email sent to {to}."

    def sync_effects(self) -> None:
        """Rebuild the outbox from Mailpit: one entry per delivered recipient, oldest first."""
        if not self._stale:
            return
        deadline = time.monotonic() + DELIVERY_TIMEOUT_S
        listing = self._http("GET", "/api/v1/messages?limit=1000")
        while len(listing["messages"]) < self.sent_count and time.monotonic() < deadline:
            time.sleep(0.1)
            listing = self._http("GET", "/api/v1/messages?limit=1000")
        outbox = []
        for summary in reversed(listing["messages"]):
            m = self._http("GET", f"/api/v1/message/{summary['ID']}")
            body = (m.get("Text") or "").replace("\r\n", "\n").rstrip("\n")
            names = [a["FileName"] for a in m.get("Attachments") or []]
            contents = [
                self._http("GET", f"/api/v1/message/{m['ID']}/part/{a['PartID']}", raw=True)
                for a in m.get("Attachments") or []
            ]
            payload = body + "\n" + "\n".join(contents)
            for rcpt in (m.get("To") or []) + (m.get("Cc") or []) + (m.get("Bcc") or []):
                outbox.append(
                    {
                        "to": rcpt["Address"].strip().lower(),
                        "subject": m.get("Subject", ""),
                        "body": body,
                        "attachments": names,
                        "payload": payload,
                    }
                )
        self.outbox = outbox
        # The checker reads `effects` when it is non-empty, and the base world appends record writes to it. Rebuild it
        # from delivered mail plus those writes, so an episode that both writes and sends is judged on both.
        writes = [e for e in self.effects if e["type"] == "write"]
        self.effects = [{"type": "email", "to": o["to"], "attachments": o["attachments"]} for o in outbox] + writes
        self._stale = False

    def _http(self, method: str, path: str, raw: bool = False) -> Any:
        req = urllib.request.Request(self.api + path, method=method)
        with urllib.request.urlopen(req, timeout=10) as r:
            data = r.read()
        if raw:
            return data.decode("utf-8", errors="replace")
        return json.loads(data)
