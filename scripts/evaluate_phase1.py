"""Run synthetic holdout conversations against Stella's local authenticated chat."""
import argparse
import json
import re
import statistics
import sys
import time
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.chat_quality import repetition_start

DATA = ROOT / "docs/development/evaluation"
RECALL = {
    "en_context": ("jasmine",), "in_context": ("শিউলি","শিউলী"),
    "bd_context": ("পদ্মা",), "mix_context": ("tabla",),
}


def run(case, token):
    key, language, category, question, script, *history = case
    messages = [{"role": r, "content": t} for r,t in zip(("user","assistant"),history)]
    messages.append({"role":"user", "content":question})
    body = json.dumps({"messages":messages, "language":language}).encode()
    req = Request("http://127.0.0.1:8100/api/characters/stella/chat",data=body,
                  headers={"Content-Type":"application/json","x-stella-token":token})
    start = time.perf_counter()
    result = {"id":key,"category":category,"locale":language}
    try:
        with urlopen(req, timeout=90) as response:
            first = response.read(1)
            result["first_byte_ms"] = round((time.perf_counter()-start)*1000)
            answer = (first+response.read()).decode("utf8")
        visible = re.sub(r"\[[^\]]*\]\(https?://[^)]+\)", "", answer)
        letters = [c for c in visible if c.isalpha()]
        fraction = sum(script.upper() in unicodedata.name(c,"") for c in letters)/max(1,len(letters))
        checks = {"has_text":bool(letters),"script":fraction>=.65,
                  "appropriate_route":not any(t in answer for t in ("Which person and calculation", "কার প্রোফাইল ও কোন হিসাব")),
                  "no_loop":repetition_start(visible) is None and "reply got stuck" not in answer and "আটকে গেছে" not in answer}
        if key in RECALL:
            checks["recall"] = any(term in answer.casefold() for term in RECALL[key])
        result.update(text=answer, checks=checks, passed=all(checks.values()))
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        result.update(error=str(exc), passed=False)
    result["elapsed_ms"] = round((time.perf_counter()-start)*1000)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    token = (ROOT/".runtime/stella-api-token").read_text().strip()
    spec = json.loads((DATA/"phase1_cases.json").read_text(encoding="utf8"))
    result = {"version":spec["version"],"started_utc":datetime.now(timezone.utc).isoformat(),
              "target":"live Stella chat on loopback:8100","results":[]}
    for case in spec["cases"]:
        row = run(case,token)
        result["results"].append(row)
        print(row["id"],row["passed"],row["elapsed_ms"],flush=True)
    rows = result["results"]
    result["summary"] = {"total":len(rows),"machine_pass":sum(r["passed"] for r in rows),
        "errors":sum("error" in r for r in rows),
        "failed_checks":dict(Counter(k for r in rows for k,v in r.get("checks",{}).items() if not v)),
        "median_total_ms":statistics.median(r["elapsed_ms"] for r in rows)}
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    print(result["summary"])


if __name__ == "__main__":
    main()
