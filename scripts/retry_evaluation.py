import json,time
from pathlib import Path
from scripts.evaluate_running import api,ROOT
p=ROOT/"docs/live-ai-evaluation.json"
first=json.loads(p.read_text())
samples=json.loads((ROOT/"tests/sample_emails.json").read_text(encoding="utf-8-sig"))
code,entries=api("/api/emails?limit=200")
if code!=200:raise SystemExit("Cannot read evaluation records")
retries=[]
for r in first["results"]:
    if r["success"]:continue
    i=r["sample"]; s=samples[i-1]
    matched=[e for e in entries if e.get("source")=="synthetic" and e.get("email_id","").startswith("eval-") and e.get("subject")==s["subject"] and e.get("status")=="classification_error"]
    if len(matched)!=1:
        print(f"{i}: no unique failed record",flush=True);continue
    payload={"email_id":matched[0]["email_id"],"source":"synthetic","sender":"evaluation@example.com","subject":s["subject"],"body":s["body"]}
    try:
        code,record=api("/api/test",payload)
        c=record.get("classification") or {}
        actual={"category":c.get("category"),"action":c.get("action_required"),"deadline":c.get("deadline")}
        success=code==200 and record.get("provider")=="groq" and bool(c)
        retries.append({"sample":i,"subject":s["subject"],"status":record.get("status"),"success":success,"expected":r["expected"],"actual":actual,"passed":success and actual==r["expected"]})
        print(f"Retry #{i}: {'PASS' if retries[-1]['passed'] else 'REVIEW'}",flush=True)
    except Exception as exc:
        retries.append({"sample":i,"subject":s["subject"],"success":False,"passed":False,"error":type(exc).__name__})
    time.sleep(4)
combined=[]
byid={r["sample"]:r for r in retries}
for row in first["results"]:
    retry=byid.get(row["sample"])
    combined.append(retry if retry and retry.get("success") else row)
report={"initial":{"successes":first["successful_classifications"],"exact_matches":first["exact_matches"]},"retry_results":retries,"combined":{"successes":sum(r["success"] for r in combined),"exact_matches":sum(r["passed"] for r in combined),"metrics":{k:sum(r["success"] and r["actual"].get(k)==r["expected"][k] for r in combined)/len(combined) for k in ("category","action","deadline")}},"results":combined}
(ROOT/"docs/live-ai-retry-evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2),flush=True)
