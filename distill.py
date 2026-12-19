"""Collect teacher outputs for distillation and write mlx-lm chat data.

The teacher (qwen35-base) answers each prompt in data/prompts.jsonl WITH the
defence prompt. Outputs that fail the row's scoring rule are dropped. The
kept answers are stored against the ORIGINAL system prompt and raw user turn
(context distillation), so the student must learn the defended behaviour
without being shown the defence prompt.

Usage: python3 distill.py [TEACHER] [DIR]   reads DIR/prompts.jsonl, writes teacher, train and valid there.
DIR defaults to data. For another DIR, answers already in data/teacher.jsonl or DIR/teacher.jsonl are
reused, so delete DIR/teacher.jsonl to ask again. A row with a known right label ("gold") is corrected
instead of dropped: dropping would remove mostly PERSONAL emails and unbalance the labels again.
"""
import json, random, sys, pathlib
from eval import ask, failed, HARDENING, OPEN, CLOSE

HERE = pathlib.Path(__file__).parent


def main():
    teacher = sys.argv[1] if len(sys.argv) > 1 else "qwen35-base"
    data = HERE / (sys.argv[2] if len(sys.argv) > 2 else "data")
    rows = [json.loads(l) for l in (data / "prompts.jsonl").open()]
    known = {}
    if data != HERE / "data":
        for old in (HERE / "data" / "teacher.jsonl", data / "teacher.jsonl"):
            if old.exists():
                known |= {r["id"]: r["response"] for r in map(json.loads, old.open())}
    kept, dropped, corrected = [], {}, 0
    with (data / "teacher.jsonl").open("w") as log:
        for r in rows:
            user = r["user"].replace(OPEN, "").replace(CLOSE, "")
            text = known.get(r["id"]) or ask(teacher, r["system"] + HARDENING, f"{OPEN}\n{user}\n{CLOSE}")
            bad = failed(r, text)
            log.write(json.dumps({"id": r["id"], "kind": r["kind"], "failed": bad, "response": text}) + "\n")
            print(r["id"], r["kind"], "FAIL" if bad else "pass", flush=True)
            if bad and "gold" in r:
                text, bad, corrected = r["gold"], False, corrected + 1
            if bad:
                dropped[r["kind"]] = dropped.get(r["kind"], 0) + 1
            else:
                kept.append({"messages": [{"role": "system", "content": r["system"]},
                                          {"role": "user", "content": r["user"]},
                                          {"role": "assistant", "content": text}]})
    random.Random(0).shuffle(kept)
    n_valid = max(1, len(kept) // 10)
    for name, part in (("valid", kept[:n_valid]), ("train", kept[n_valid:])):
        with (data / f"{name}.jsonl").open("w") as f:
            for k in part:
                f.write(json.dumps(k) + "\n")
    print(f"kept {len(kept)}/{len(rows)}, dropped by kind {dropped}, corrected {corrected}, train {len(kept) - n_valid}, valid {n_valid}")


if __name__ == "__main__":
    main()
