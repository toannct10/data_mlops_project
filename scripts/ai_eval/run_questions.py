"""Send the project's AI test questions to a running API and store the raw answers.

    python scripts/ai_eval/run_questions.py --api http://127.0.0.1:8000 --out outputs/ai_eval/run

Questions are read from ALL_50_AI_QUESTIONS.md (or --questions FILE.json). Sales
questions use /sales-ai, Cross questions use /cross-analysis with the same scope as
the Intelligence page: the selected restaurant and 2025-01-01 up to today.
"""

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINE = re.compile(r"^- \*\*([SC]\d{2}) — [A-Z]+\*\*: (.+?)\s*$")


def original_questions():
    rows = []
    for line in (ROOT / "ALL_50_AI_QUESTIONS.md").read_text("utf-8-sig").splitlines():
        match = LINE.match(line)
        if match:
            text = match.group(2)
            rows.append({"id": match.group(1), "turns": [t.strip() for t in text.split("→")]})
    return rows


def post(api, path, body):
    request = urllib.request.Request(
        api + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=330) as response:
            status, payload = response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        status, payload = error.code, json.loads(error.read() or b"{}")
    except Exception as error:
        status, payload = 0, {"detail": type(error).__name__}
    return status, payload, round(time.time() - started, 1)


def ask(api, case, selected, start, end):
    state, turns = {}, []
    for question in case["turns"]:
        if case["id"].startswith("S"):
            status, payload, seconds = post(
                api, "/sales-ai", {"restaurant_id": selected, "question": question})
        else:
            status, payload, seconds = post(
                api, "/cross-analysis",
                {"question": question, "restaurant_id": selected, "start_date": start,
                 "end_date": end, "conversation_state": state})
            state = payload.get("conversation_state", state)
        answer = payload.get("answer") or payload.get("detail") or ""
        turns.append({"question": question, "http": status, "seconds": seconds,
                      "answer": answer, "payload": payload})
    return {"id": case["id"], "turns": turns}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--out", required=True)
    parser.add_argument("--questions", help="JSON list of {id, turns}")
    parser.add_argument("--only", help="Comma-separated IDs")
    parser.add_argument("--selected", default="145", help="Restaurant selected in the UI")
    parser.add_argument("--start", default="2025-01-01")
    parser.add_argument("--end", required=True, help="Today, as the UI would send it")
    args = parser.parse_args()
    cases = (json.loads(Path(args.questions).read_text("utf-8"))
             if args.questions else original_questions())
    if args.only:
        cases = [c for c in cases if c["id"] in set(args.only.split(","))]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for case in cases:
        result = ask(args.api, case, args.selected, args.start, args.end)
        (out / f"{case['id']}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
        last = result["turns"][-1]
        print(f"{case['id']} http={last['http']} {last['seconds']}s", flush=True)
    print(f"done: {len(cases)} cases -> {out}")


if __name__ == "__main__":
    main()
