import copy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from vtf.generators import GENERATORS
from vtf.verify import verify
from vtf.common import sha_image
from vtf.factory import build
from vtf.evaluate import score

def test_deterministic():
    for tt, g in GENERATORS.items():
        a, ta = g(7, "medium"); b, tb = g(7, "medium")
        assert sha_image(a) == sha_image(b) and ta.answer == tb.answer

def test_verifier_accepts_truth_and_rejects_corrupted_answers():
    accepted = rejected = 0
    for tt, g in GENERATORS.items():
        for d in ("easy", "medium", "hard"):
            for s in range(1, 8):
                try: img, t = g(s, d)
                except RuntimeError: continue
                ok, _ = verify(img, t)
                if ok: accepted += 1
                bad = copy.deepcopy(t)
                if t.answer_type == "time": bad.answer = "7:41" if t.answer != "7:41" else "6:12"
                elif t.answer_type == "int": bad.answer = str(int(t.answer) + 15)
                elif t.answer_type == "bool": bad.answer = "no" if t.answer == "yes" else "yes"
                else:
                    pool = [x for x in ("red","blue","green","yellow","purple","orange","teal","pink") if x != t.answer] if len(t.answer) > 1 else [x for x in "ABCD" if x != t.answer]
                    bad.answer = pool[0]
                if not verify(img, bad)[0]: rejected += 1
    assert accepted >= 100 and rejected >= 100   # corrupted labels must be caught

def test_factory_and_private_split():
    with tempfile.TemporaryDirectory() as d:
        m = build(d, per_cell=3)
        assert m["n_tasks"] == 54
        line = open(os.path.join(d, "public_tasks.jsonl")).readline()
        assert "answer\"" not in line and "spec" not in line

def test_scoring():
    t = {"answer_type": "int", "answer": "50", "tolerance": 4, "question": "x"}
    assert score(t, "I think 53") == "correct" and score(t, "70") == "wrong" and score(t, "none") == "unparseable"
    t = {"answer_type": "label", "answer": "c", "tolerance": 0, "question": "?", "params": {"letter": True}}
    assert score(t, "C") == "correct"
    t = {"answer_type": "time", "answer": "3:05", "tolerance": 0, "question": "?"}
    assert score(t, "It is 3:05.") == "correct" and score(t, "3:10") == "wrong"


def test_clock_and_table_verified_from_pixels():
    from vtf.generators import gen_clock, gen_table
    for g in (gen_clock, gen_table):
        for s in range(1, 25):
            try: img, t = g(s, "hard")
            except RuntimeError: continue
            ok, note = verify(img, t)
            assert ok, (t.task_id, note)

if __name__ == "__main__":   # run without pytest
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
