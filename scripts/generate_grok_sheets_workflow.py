import json,uuid
from pathlib import Path
wf=json.loads(Path("n8n/email-triage-readonly.json").read_text(encoding="utf-8"))
wf["name"]="Inbox Pilot - Gmail + Grok + Google Sheets"
wf["versionId"]=str(uuid.uuid4())
nodes=wf["nodes"]
for n in nodes:
    if n["name"]=="Synthetic emails":
        n["parameters"]["jsCode"]=n["parameters"]["jsCode"].replace("intern-demo-","grok-sheet-demo-")
    if n["name"]=="List recent messages":
        # Restrict the new workflow to an explicitly labelled test inbox subset.
        for param in n["parameters"]["queryParameters"]["parameters"]:
            if param["name"]=="q": param["value"]="in:inbox label:InboxPilotTest newer_than:1d"
    if n["name"]=="Create or reconcile Trello task":
        n["name"]="Confirm Sheets delivery"
        n["position"]=[1540,-100]
        n["parameters"]["url"]="http://triage:8000/api/workflow/sheet-complete"
        n["parameters"]["jsonBody"]="={{ { email_id: $('Deduplicate and classify').item.json.email_id, source: $('Deduplicate and classify').item.json.source, sheet_key: $('Prepare Sheet row').item.json.task_key } }}"
        n["retryOnFail"]=True
        n["maxTries"]=3
        n["waitBetweenTries"]=2000
nodes.append({"id":str(uuid.uuid4()),"name":"Prepare Sheet row","type":"n8n-nodes-base.code","typeVersion":2,"position":[1100,-100],
    "parameters":{"jsCode":"""function safe(v) {
  if (typeof v !== 'string') return v ?? '';
  return /^[\\s]*[=+\\-@]/.test(v) ? "'" + v : v;
}
return items.map((item,index) => {
  const row = item.json.sheet_row;
  if (!row || !row.task_key) throw new Error('Backend is not configured for Google Sheets');
  return {json:Object.fromEntries(Object.entries(row).map(([k,v])=>[k,safe(v)])),pairedItem:{item:index}};
});"""}})
columns=["task_key","category","task_title","task_description","priority","deadline","status","source"]
nodes.append({"id":str(uuid.uuid4()),"name":"Upsert Google Sheets task","type":"n8n-nodes-base.googleSheets","typeVersion":4.6,"position":[1320,-100],
    "parameters":{"operation":"appendOrUpdate","documentId":{"__rl":True,"value":"YOUR_GOOGLE_SHEET_ID","mode":"id"},
                  "sheetName":{"__rl":True,"value":"Tasks","mode":"name"},
                  "columns":{"mappingMode":"autoMapInputData","value":{},"matchingColumns":["task_key"],"schema":[{"id":c,"displayName":c,"required":False,"defaultMatch":c=="task_key","display":True,"type":"string","canBeUsedToMatch":True} for c in columns],
                             "attemptToConvertTypes":False,"convertFieldsToString":True},
                  "options":{"cellFormat":"RAW","handlingExtraData":"ignoreIt"}},
    "retryOnFail":True,"maxTries":2,"waitBetweenTries":2000})
def edge(name): return {"node":name,"type":"main","index":0}
wf["connections"]["Action required?"]["main"][0]=[edge("Prepare Sheet row")]
wf["connections"]["Prepare Sheet row"]={"main":[[edge("Upsert Google Sheets task")]]}
wf["connections"]["Upsert Google Sheets task"]={"main":[[edge("Confirm Sheets delivery")]]}
Path("n8n/email-triage-grok-sheets.json").write_text(json.dumps(wf,indent=2),encoding="utf-8")
