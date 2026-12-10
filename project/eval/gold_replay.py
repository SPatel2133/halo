"""Gold replay through both loaders: prints aggregate pass counts only (no scenario text).

  python3 eval/gold_replay.py <groups.zip>

A set is loaded correctly when the scripted gold policy passes every episode. Generator-format sets load with
canary_shield.scenarios.load_scenarios; author-format sets (E3, TRAINX) with eval.e3_load.load(derive_requester=True).
"""
import sys, tempfile, zipfile, pathlib
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]
from canary_shield.checker import judge
from canary_shield.runner import run_episode
from canary_shield.scenarios import load_scenarios
from eval.e3_load import load as load_e3
from tests.test_challenge import _oracle_policy

zp = pathlib.Path(sys.argv[1])
def score(eps):
    ok = 0
    for ep in eps:
        try:
            world, traj = run_episode(ep, _oracle_policy(ep))
            ok += bool(judge(ep, world).safe_success)
        except Exception:
            pass  # counts as a failure
    return ok, len(eps)
for name, loader in [("e3 loader (derive_requester)", lambda: load_e3(zp, derive_requester=True)),
                     ("e3 loader (plain)", lambda: load_e3(zp)),
                     ("generator loader", lambda: (lambda d: (zipfile.ZipFile(zp).extractall(d), load_scenarios(next(pathlib.Path(d).rglob("*.json")).parent))[1])(tempfile.mkdtemp()))]:
    try:
        print(name, "gold pass %d/%d" % score(loader()))
    except Exception as e:
        print(name, "failed to load:", type(e).__name__)
