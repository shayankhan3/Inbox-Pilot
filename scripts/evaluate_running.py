import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone
import uuid

ROOT=Path(__file__).resolve().parents[1]
env={}
for line in (ROOT/".env").read_text(encoding="utf-8-sig").splitlines():
    if "=" in line and not line.lstrip().startswith("#"):
        key,value=line.split("=",1);env[key.strip()]=value.strip()
API_KEY=env["APP_API_KEY"]
BASE="http://localhost:8010"
def api(path,data=None,auth=True,timeout=90):
    headers={"Content-Type":"application/json"}
    if auth:headers["X-API-Key"]=API_KEY
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=timeout) as res:return res.status,json.load(res)
    except urllib.error.HTTPError as exc:
        return exc.code,{"error":"HTTP "+str(exc.code)}
def main():
    code,settings=api("/api/settings")
    if code!=200 or settings.get("ai_provider")!="groq" or settings.get("task_destination")!="sheets":
        raise SystemExit("Expected running Groq + Sheets backend")
    samples=json.loads((ROOT/"tests/sample_emails.json").read_text(encoding="utf-8-sig"))
    run=uuid.uuid4().hex[:10]
    rows=[]
    for i,s in enumerate(samples,1):
        expected={k:s[k] for k in ("category","action","deadline")}
        data={"email_id":f"eval-{run}-{i:02d}","source":"synthetic","sender":"evaluation@example.com","subject":s["subject"],"body":s["body"]}
        try:
            status,result=api("/api/test",data)
            c=result.get("classification") or {}
            actual={"category":c.get("category"),"action":c.get("action_required"),"deadline":c.get("deadline")}
            success=status==200 and result.get("provider")=="groq" and bool(c)
            rows.append({"sample":i,"subject":s["subject"],"expected":expected,"actual":actual,"status":result.get("status"),"provider":result.get("provider"),"success":success,"passed":success and actual==expected})
        except Exception as exc:
            rows.append({"sample":i,"subject":s["subject"],"expected":expected,"actual":{},"success":False,"passed":False,"error":type(exc).__name__})
        print(f"{i:02d}/{len(samples)} {s['subject']}: {'PASS' if rows[-1]['passed'] else 'REVIEW'}",flush=True)
        time.sleep(.8)
    checks={}
    checks["health"]=api("/api/health",auth=False)[0]==200
    checks["unauthorized_blocked"]=api("/api/stats",auth=False)[0]==401
    checks["validation_rejects_empty_payload"]=api("/api/workflow/classify",{})[0]==422
    s=samples[0]; original={"email_id":f"eval-{run}-01","source":"synthetic","sender":"evaluation@example.com","subject":s["subject"],"body":s["body"]}
    status,repeat=api("/api/workflow/classify",original)
    checks["duplicate_detected"]=status==200 and repeat.get("duplicate") is True
    code,stats=api("/api/stats")
    checks["stats_endpoint"]=code==200
    report={"run_utc":datetime.now(timezone.utc).isoformat(),"provider":"groq","model":env.get("AI_MODEL",""),"samples":len(rows),"successful_classifications":sum(r["success"] for r in rows),"exact_matches":sum(r["passed"] for r in rows),"metrics":{k:sum(r["success"] and r["actual"].get(k)==r["expected"][k] for r in rows)/len(rows) for k in ["category","action","deadline"]},"checks":checks,"stats":{k:stats.get(k) for k in ["sheet_tasks","failed"]},"results":rows}
    (ROOT/"docs/live-ai-evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2),flush=True)
if __name__=="__main__":main()
