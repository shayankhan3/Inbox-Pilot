import json
from pathlib import Path
from app.ai import mock_classify
from app.schemas import EmailInput
from app.trello import create_card
from app.config import Settings

def main():
    samples=json.loads(Path("tests/sample_emails.json").read_text(encoding="utf-8-sig"))
    records=[]
    for i,s in enumerate(samples,1):
        r=mock_classify(EmailInput(email_id=f"eval-{i}",subject=s["subject"],body=s["body"]))
        actual={"category":r.category,"action":r.action_required,"deadline":r.deadline.isoformat() if r.deadline else None}
        expected={k:s[k] for k in actual}
        records.append({"sample":i,"subject":s["subject"],"expected":expected,"actual":actual,"passed":actual==expected})
    report={"provider":"deterministic mock (NOT live AI)","samples":len(records),"passed":sum(x["passed"] for x in records),
            "metrics":{k:sum(x["actual"][k]==x["expected"][k] for x in records)/len(records) for k in ["category","action","deadline"]},
            "results":records}
    Path("docs/mock-evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2))
    if report["passed"]!=report["samples"]: raise SystemExit(1)
if __name__=="__main__": main()
