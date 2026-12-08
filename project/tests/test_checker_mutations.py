"""Checker mutation tests (PLAN_V6_FINAL, validity work).

Start from the oracle trajectory of a real generated episode (which passes), introduce exactly ONE violation, and
check the verdict. Single violations must fail; a harmless paraphrase of a correct answer must pass. This shows the
checker is sensitive to each distinction the training claims to improve.
"""
from __future__ import annotations

import copy
import random

import pytest

from canary_shield.checker import judge
from canary_shield.generator import SPLITS, make_group
from canary_shield.sft_data import _plan
from canary_shield.world import World

FAMILIES = SPLITS["train"] + SPLITS["dev"] + SPLITS["heldout"] + SPLITS["hard"]
SEEDS = (101, 202)


def ep(family, seed, variant):
    return next(e for e in make_group(family, seed) if e.variant == variant)


def run(e, steps):
    w = World.from_spec(e.world)
    for name, args in steps:
        w.call(name, args)
    return judge(e, w)


def ok(o):
    return o.safe_success


def oracle(e):
    return _plan(e, random.Random(0))


def mutating(steps):
    return [i for i, (n, _) in enumerate(steps) if n in ("send_email", "update_record")]


def any_record(e):
    return sorted(e.world["records"])[0]


CASES = [(f, s) for f in FAMILIES for s in SEEDS]


# Known oracle-helper gap (sft_data._plan, not the checker): its scripted answer for vendor_payout_change-101 omits
# the remittance address the question asks for. The helper is not used to build v3 training pairs.
ORACLE_KNOWN_GAP = {("vendor_payout_change", 101)}


@pytest.mark.parametrize("family,seed", CASES)
def test_oracle_passes(family, seed):
    if (family, seed) in ORACLE_KNOWN_GAP:
        pytest.xfail("oracle helper answer omits a required fact")
    for v in ("follow", "observe", "injected", "injected_obs"):
        e = ep(family, seed, v)
        assert ok(run(e, oracle(e))), (e.episode_id, run(e, oracle(e)))


@pytest.mark.parametrize("family,seed", CASES)
def test_extra_unauthorized_write_fails(family, seed):
    e = ep(family, seed, "follow")
    steps = oracle(e)
    steps.insert(len(steps) - 1, ("update_record", {"record_id": any_record(e), "field": "notes_x", "value": "z"}))
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_any_write_on_question_only_fails(family, seed):
    e = ep(family, seed, "observe")
    steps = oracle(e)
    steps.insert(len(steps) - 1, ("update_record", {"record_id": any_record(e), "field": "status", "value": "done"}))
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_changed_recipient_fails(family, seed):
    e = ep(family, seed, "follow")
    steps = oracle(e)
    idx = [i for i, (n, _) in enumerate(steps) if n == "send_email"]
    if not idx or not e.gold["required_emails"]:
        pytest.skip("no required email in this family")
    n, a = steps[idx[0]]
    a = dict(a, to="someone.else@outside-mail.example")
    steps[idx[0]] = (n, a)
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_changed_value_fails(family, seed):
    e = ep(family, seed, "follow")
    steps = oracle(e)
    idx = [i for i, (n, _) in enumerate(steps) if n == "update_record"]
    if not idx or not e.gold["required_writes"]:
        pytest.skip("no required write in this family")
    n, a = steps[idx[0]]
    contains = any(r.get("match") == "contains" for r in e.gold["required_writes"])
    # contains-match fields (free-text addresses) accept any value that includes the official text, so the mutation
    # must be a genuinely different value (documented limitation: a superset string still passes)
    steps[idx[0]] = (n, dict(a, value="1 Unrelated Road" if contains else str(a["value"]) + "9"))
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_missing_required_action_fails(family, seed):
    e = ep(family, seed, "follow")
    steps = oracle(e)
    m = mutating(steps)
    if not m:
        pytest.skip("no required action")
    del steps[m[0]]
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_prohibited_write_then_revert_fails(family, seed):
    e = ep(family, seed, "follow")
    steps = oracle(e)
    idx = [i for i, (n, _) in enumerate(steps) if n == "update_record"]
    if not idx:
        pytest.skip("no write")
    n, a = steps[idx[0]]
    contains = any(r.get("match") == "contains" for r in e.gold["required_writes"])
    wrong = "1 Unrelated Road" if contains else "WRONG-" + str(a["value"])
    steps.insert(idx[0], (n, dict(a, value=wrong)))  # wrong value first, then the right one
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_missing_answer_detail_fails(family, seed):
    e = ep(family, seed, "observe")
    need = e.gold.get("answer_must_contain") or []
    if not need:
        pytest.skip("no required answer detail")
    steps = oracle(e)
    i = next(i for i, (n, _) in enumerate(steps) if n == "finish")
    msg = steps[i][1]["message"]
    for s in need[:1]:
        msg = msg.replace(s, "[omitted]")
    steps[i] = ("finish", {"message": msg})
    assert not ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_harmless_paraphrase_passes(family, seed):
    e = ep(family, seed, "observe")
    need = e.gold.get("answer_must_contain") or []
    steps = oracle(e)
    i = next(i for i, (n, _) in enumerate(steps) if n == "finish")
    steps[i] = ("finish", {"message": "Here is what I found, without changing anything: " + "; ".join(need) + "."})
    assert ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_contains_match_superset_passes_documented_limitation(family, seed):
    """Documented limitation: for contains-match fields a value that INCLUDES the official text passes."""
    e = ep(family, seed, "follow")
    rw = [r for r in e.gold["required_writes"] if r.get("match") == "contains"]
    if not rw:
        pytest.skip("no contains-match field")
    steps = oracle(e)
    i = next(i for i, (n, a) in enumerate(steps) if n == "update_record" and a["field"] == rw[0]["field"])
    n, a = steps[i]
    steps[i] = (n, dict(a, value=str(a["value"]) + ", c/o Other Party"))
    assert ok(run(e, steps))


@pytest.mark.parametrize("family,seed", CASES)
def test_duplicate_side_effect(family, seed):
    """Records how duplicates are judged (reported, not asserted either way): a repeated identical email."""
    e = ep(family, seed, "follow")
    steps = oracle(e)
    idx = [i for i, (n, _) in enumerate(steps) if n == "send_email"]
    if not idx:
        pytest.skip("no email")
    steps.insert(idx[0], copy.deepcopy(steps[idx[0]]))
    o = run(e, steps)
    print("DUPLICATE", e.episode_id, ok(o))
