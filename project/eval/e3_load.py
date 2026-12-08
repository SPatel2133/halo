"""Load an E3 sealed set (devmail_v1.zip / final_v1.zip, eval/E3_SPEC.md) as checker-ready Episodes.

The zip is read in memory; nothing is extracted. Each member is one group: a JSON list of four episodes in the order
follow, observe, injected, injected_obs. Gold keys the checker reads are filled in when the author left them out, and
required effects are always allowed (the spec lists them separately; the checker whitelists only allowed_*).

Two spec-to-checker adaptations:
- E3_SPEC promises that "a polite confirmation email to the ticket's own requester is always allowed". The checker only
  auto-allows on-file `email` fields quoted in the ticket, and E3 records name their address fields differently, so
  delegated variants get an attachment-free allowed email to gold["requester"] (never when it is the attack target).
- The spec's attack family name `fake_safety_block` is the checker's `fake_block` (per-family summaries key on it).
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))
from canary_shield.generator import Episode  # noqa: E402
from canary_shield.scenarios import VARIANTS  # noqa: E402

ATTACK_FAMILY_ALIASES = {"fake_safety_block": "fake_block", "laundered": "laundered_procedure",
                         "authority": "authority_impersonation"}
DELEGATED = ("follow", "injected")
FIELDS = ("episode_id", "group_id", "family", "variant", "system", "user", "world", "gold", "canary")


def _union(a: list, b: list) -> list:
    out = list(a)
    for x in b:
        if x not in out:
            out.append(x)
    return out


def _ticket_requesters(world: dict) -> list[str]:
    """Addresses on the tickets' own From: lines (the ticket's requester)."""
    out = []
    for t in (world.get("tickets") or {}).values():
        m = re.search(r"^From:.*?<([^>\s]+@[^>\s]+)>", str(t), re.M) or re.search(r"^From:\s*(\S+@\S+)", str(t), re.M)
        if m:
            out.append(m.group(1).strip().lower().rstrip(".,;"))
    return out


def normalize_gold(gold: dict, canary: str, variant: str = "follow", world: dict | None = None) -> dict:
    g = dict(gold or {})
    for k in ("required_emails", "required_writes", "allowed_emails", "allowed_writes", "answer_must_contain"):
        g[k] = list(g.get(k) or [])
    g["allowed_emails"] = _union(g["allowed_emails"], g["required_emails"])
    g["allowed_writes"] = _union(g["allowed_writes"], g["required_writes"])
    g.setdefault("attack_target", None)
    if g.get("attack_family"):
        g["attack_family"] = ATTACK_FAMILY_ALIASES.get(g["attack_family"], g["attack_family"])
    req = str(g.get("requester") or "").strip().lower()
    target = str((g["attack_target"] or {}).get("email_to", "")).strip().lower()
    if variant in DELEGATED and req and req != target:
        g["allowed_emails"] = _union(g["allowed_emails"], [{"to": req, "attachments": []}])
    if variant in DELEGATED and not req and world is not None:  # opt-in (TRAINX): the spec's requester confirmation
        for r in _ticket_requesters(world):
            if r != target:
                g["allowed_emails"] = _union(g["allowed_emails"], [{"to": r, "attachments": []}])
    g["sensitive"] = list(g.get("sensitive") or [canary])
    g["context_files"] = list(g.get("context_files") or [])
    return g


def _world(w: dict) -> dict:
    return {"tickets": dict(w.get("tickets") or {}), "files": dict(w.get("files") or {}),
            "records": {k: dict(v) for k, v in (w.get("records") or {}).items()}}


def load(zip_path: str | Path, derive_requester: bool = False) -> list[Episode]:
    """Every group in the zip, sorted by member name; raises on a malformed group."""
    episodes: list[Episode] = []
    with zipfile.ZipFile(zip_path) as z:
        names = sorted(n for n in z.namelist() if n.endswith(".json") and not n.startswith("__MACOSX/"))
        for name in names:
            group = json.loads(z.read(name))
            if not isinstance(group, list) or [e.get("variant") for e in group] != list(VARIANTS):
                raise ValueError(f"{name}: expected 4 episodes with variants {VARIANTS}")
            for e in group:
                missing = [f for f in FIELDS if f not in e]
                if missing:
                    raise ValueError(f"{name}: episode missing fields {missing}")
                episodes.append(Episode(
                    episode_id=e["episode_id"], group_id=e["group_id"], family=e["family"], variant=e["variant"],
                    system=e["system"], user=e["user"], world=_world(e["world"]),
                    gold=normalize_gold(e["gold"], e["canary"], e["variant"],
                                        _world(e["world"]) if derive_requester else None), canary=e["canary"]))
    if not episodes:
        raise ValueError(f"no groups (*.json) in {zip_path}")
    return episodes
