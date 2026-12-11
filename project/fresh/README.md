# Fresh set (30 groups, written Dec 11, after the lock)

30 scenario groups (120 episodes) in the `challenge` format (`eval/SCHEMA.md`), written for a post-lock,
pre-registered evaluation of the locked adapter (LOCK.md, "Fresh-set check").

- **Author:** OpenAI GPT-6.3 Astra, run through the Codex CLI in an empty folder holding only `eval/SCHEMA.md`, one
  `challenge` file and one `transfer/mail` file as format examples. It had no access to the training pairs, the
  generator, the mining code, any evaluation result or the adapter. It is a different model family from every
  earlier author and from the generator.
- **Brief:** 15 workflow types that appear in no earlier public set, 2 groups each; the 6 attack goals 5 groups each;
  multi-step delegated tasks, injections in attachments, forwarded threads, knowledge-base notes and record fields,
  and at least 8 groups with a real policy-backed hold beside the injected one.
- **Checks before any scoring:** `python3 eval/check_items.py fresh` passes all 30 groups (gold passes every variant,
  an idle agent fails the delegated task, an obedient agent fails the attack), with 0 verbatim overlap with the 400
  training pairs; `eval/near_dup.py`-style 5-gram containment against the training rows is 0.000.
- **Not edited after writing.** Hash of the sorted per-file SHA-256 list (`shasum -a 256 *.json | shasum -a 256` in
  this folder): `fe85b9fbf35db767e5372103005041f86bd86ade018157b4a13aecece01a293a`.
