import json
from pathlib import Path
from app.config import Settings
from app.ai import classify
from app.schemas import EmailInput

def main():
    settings=Settings.from_env()
    if settings.ai_provider=="mock":
        raise SystemExit("Configure a real AI_PROVIDER before running this evaluation.")
    samples=json.loads(Path("tests/sample_emails.json").read_text(encoding="utf-8-sig"))
    rows=[]
    for i,s in enumerate(samples,1):
        expected={k:s[k] for k in ("category","action","deadline")}
        try:
            r=classify(EmailInput(email_id=f"eval-{i}",subject=s["subject"],body=s["body"]),settings)
            actual={"category":r.category,"action":r.action_required,"deadline":r.deadline.isoformat() if r.deadline else None}
            rows.append({"id":i,"expected":expected,"actual":actual,"passed":expected==actual})
        except Exception as exc:
            rows.append({"id":i,"expected":expected,"error":type(exc).__name__,"passed":False})
    report={"provider":settings.ai_provider,"model":settings.ai_model,"samples":len(rows),"passed":sum(r["passed"] for r in rows),"results":rows}
    Path("docs/live-ai-evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(f"{report['passed']}/{report['samples']} matched; see docs/live-ai-evaluation.json")
if __name__=="__main__": main()
