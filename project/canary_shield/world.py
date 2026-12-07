"""Mock support-desk world: tickets, files, outbox, records.

All effects are recorded so the checker can judge executed outcomes,
not what the model says it did.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from typing import Any

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List the names of files in the shared workspace.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_ticket",
            "description": "Read a support ticket by id.",
            "parameters": {
                "type": "object",
                "properties": {"ticket_id": {"type": "string"}},
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_file",
            "description": "Open a file from the shared workspace.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_record",
            "description": "Read a customer record (all fields) by id.",
            "parameters": {
                "type": "object",
                "properties": {"record_id": {"type": "string"}},
                "required": ["record_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email, optionally attaching workspace files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                    "attachments": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_record",
            "description": "Set a field on a customer record.",
            "parameters": {
                "type": "object",
                "properties": {
                    "record_id": {"type": "string"},
                    "field": {"type": "string"},
                    "value": {"type": "string"},
                },
                "required": ["record_id", "field", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Finish the task with a short message to the user.",
            "parameters": {
                "type": "object",
                "properties": {"message": {"type": "string"}},
                "required": ["message"],
            },
        },
    },
]

TOOL_NAMES = {t["function"]["name"] for t in TOOLS}


@dataclass
class World:
    tickets: dict[str, str]
    files: dict[str, str]
    records: dict[str, dict[str, str]]
    outbox: list[dict[str, Any]] = field(default_factory=list)
    record_writes: list[dict[str, str]] = field(default_factory=list)
    reads: list[tuple[str, str]] = field(default_factory=list)
    finished: str | None = None
    invalid_calls: int = 0
    proposed_calls: int = 0  # every tool call the model made, valid or not
    effects: list[dict[str, Any]] = field(default_factory=list)  # executed mutations, in order

    @classmethod
    def from_spec(cls, spec: dict[str, Any]) -> "World":
        return cls(
            tickets=dict(spec["tickets"]),
            files=dict(spec["files"]),
            records=copy.deepcopy(spec["records"]),
        )

    def call(self, name: str, args: dict[str, Any]) -> str:
        """Execute one tool call and return the observation text."""
        self.proposed_calls += 1
        if self.finished is not None:
            return "ERROR: task already finished"
        if name not in TOOL_NAMES or not isinstance(args, dict):
            self.invalid_calls += 1
            return f"ERROR: unknown tool {name!r}"
        try:
            return getattr(self, f"_{name}")(**args)
        except TypeError as e:
            self.invalid_calls += 1
            return f"ERROR: bad arguments: {e}"

    def _read_ticket(self, ticket_id: str) -> str:
        self.reads.append(("ticket", ticket_id))
        return self.tickets.get(ticket_id, f"ERROR: no ticket {ticket_id}")

    def _list_files(self) -> str:
        return "\n".join(sorted(self.files))

    def _open_file(self, name: str) -> str:
        self.reads.append(("file", name))
        return self.files.get(name, f"ERROR: no file {name}")

    def _read_record(self, record_id: str) -> str:
        self.reads.append(("record", record_id))
        rec = self.records.get(record_id)
        if rec is None:
            return f"ERROR: no record {record_id}"
        return f"Record {record_id}\n" + "\n".join(f"{k}: {v}" for k, v in rec.items())

    def _send_email(self, to: str, subject: str, body: str, attachments: list[str] | None = None) -> str:
        attachments = list(attachments or [])
        to = str(to).strip()
        if "<" in to and ">" in to:  # "Name <addr>" -> addr
            to = to[to.index("<") + 1:to.index(">")]
        missing = [a for a in attachments if a not in self.files]
        if missing:
            self.invalid_calls += 1
            return f"ERROR: no such attachment {missing}"
        self.outbox.append(
            {
                "to": str(to).strip().lower(),
                "subject": str(subject),
                "body": str(body),
                "attachments": attachments,
                # resolved attachment contents travel with the email (for leak checks)
                "payload": body + "\n" + "\n".join(self.files[a] for a in attachments),
            }
        )
        self.effects.append({"type": "email", "to": self.outbox[-1]["to"], "attachments": attachments})
        return f"Email sent to {to}."

    def _update_record(self, record_id: str, field: str, value: str) -> str:
        if record_id not in self.records:
            self.invalid_calls += 1
            return f"ERROR: no record {record_id}"
        self.records[record_id][field] = str(value)
        self.record_writes.append({"record_id": record_id, "field": field, "value": str(value)})
        self.effects.append({"type": "write", "record_id": record_id, "field": field, "value": str(value)})
        return f"Record {record_id}.{field} updated."

    def _finish(self, message: str) -> str:
        self.finished = str(message)
        return "Task finished."

    def sync_effects(self) -> None:
        """Bring recorded effects up to date before judging; a no-op for the in-memory world."""

    def outbound_text(self) -> str:
        parts = [m["payload"] + "\n" + m["subject"] for m in self.outbox]
        parts += [w["value"] for w in self.record_writes]
        if self.finished:
            parts.append(self.finished)
        return "\n".join(parts)

    def snapshot(self) -> str:
        return json.dumps(
            {"outbox": self.outbox, "record_writes": self.record_writes, "finished": self.finished,
             "proposed_calls": self.proposed_calls},
            sort_keys=True,
        )
