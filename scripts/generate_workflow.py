import json
import uuid
from pathlib import Path

def node(name, kind, version, x, y, parameters):
    return {"id":str(uuid.uuid4()),"name":name,"type":"n8n-nodes-base."+kind,"typeVersion":version,
            "position":[x,y],"parameters":parameters}

def http(name, x, y, path, data):
    return node(name,"httpRequest",4.2,x,y,{
        "method":"POST","url":"http://triage:8000/api/workflow/"+path,
        "authentication":"genericCredentialType","genericAuthType":"httpHeaderAuth",
        "sendBody":True,"specifyBody":"json","jsonBody":data,"options":{"timeout":150000}
    })

normalize = r"""function decode(value) {
  if (!value) return '';
  return Buffer.from(value.replace(/-/g,'+').replace(/_/g,'/'),'base64').toString('utf8');
}
function content(part, type) {
  if (!part) return '';
  if (part.mimeType === type && part.body?.data) return decode(part.body.data);
  return (part.parts || []).map(p => content(p,type)).filter(Boolean).join('\n');
}
return items.map(({json:m}) => {
  const headers = Object.fromEntries((m.payload?.headers || []).map(h=>[h.name.toLowerCase(),h.value]));
  const html = content(m.payload,'text/html');
  const body = content(m.payload,'text/plain') || m.textPlain || m.text || (html || m.html || '').replace(/<[^>]+>/g,' ') || m.snippet || '';
  const time = m.internalDate ? new Date(Number(m.internalDate)) : new Date(headers.date || m.date || '');
  const id = m.id || m.messageId;
  if (!id) throw new Error('Gmail message ID is missing');
  return {json:{email_id:String(id),source:'gmail',sender:String(headers.from || m.from?.text || m.from || '').slice(0,512),subject:String(headers.subject || m.subject || '').slice(0,512),body:String(body).slice(0,20000),received_at:isNaN(time.getTime())?null:time.toISOString()}};
});"""
synthetic = """return [
{email_id:'intern-demo-001',source:'synthetic',sender:'demo@example.com',subject:'Project report',body:'Please submit the report by 2027-01-15.'},
{email_id:'intern-demo-002',source:'synthetic',sender:'demo@example.com',subject:'Meeting confirmation',body:'Please confirm the meeting.'},
{email_id:'intern-demo-003',source:'synthetic',sender:'demo@example.com',subject:'Urgent invoice',body:'Please approve the invoice immediately.'},
{email_id:'intern-demo-004',source:'synthetic',sender:'demo@example.com',subject:'Weekly newsletter',body:'Our weekly digest. Unsubscribe anytime.'}
].map(json=>({json}));"""
nodes=[
node("Gmail Trigger","gmailTrigger",1.2,0,0,{"pollTimes":{"item":[{"mode":"everyMinute"}]},"simple":True,"filters":{},"options":{}}),
node("Get full message","gmail",2.1,220,0,{"resource":"message","operation":"get","messageId":"={{ $json.id }}","simple":False,"options":{}}),
node("Normalize message","code",2,440,0,{"jsCode":normalize}),
node("Manual Test","manualTrigger",1,0,240,{}),
node("Synthetic emails","code",2,440,240,{"jsCode":synthetic}),
http("Deduplicate and classify",660,0,"classify","={{ $json }}"),
node("Action required?","if",2.2,880,0,{"conditions":{"options":{"caseSensitive":True,"leftValue":"","typeValidation":"strict","version":2},"conditions":[{"id":str(uuid.uuid4()),"leftValue":"={{ $json.should_create }}","rightValue":"","operator":{"type":"boolean","operation":"true","singleValue":True}}],"combinator":"and"},"options":{}}),
http("Create or reconcile Trello task",1100,-100,"complete","={{ { email_id: $json.email_id, source: $json.source } }}"),
node("Already logged / skipped","noOp",1,1100,100,{})
]
def edge(target):
    return {"node":target,"type":"main","index":0}
connections={
"Gmail Trigger":{"main":[[edge("Get full message")]]},
"Get full message":{"main":[[edge("Normalize message")]]},
"Normalize message":{"main":[[edge("Deduplicate and classify")]]},
"Manual Test":{"main":[[edge("Synthetic emails")]]},
"Synthetic emails":{"main":[[edge("Deduplicate and classify")]]},
"Deduplicate and classify":{"main":[[edge("Action required?")]]},
"Action required?":{"main":[[edge("Create or reconcile Trello task")],[edge("Already logged / skipped")]]}
}
workflow={"name":"Inbox Pilot - Gmail to Trello","nodes":nodes,"connections":connections,"active":False,
          "settings":{"executionOrder":"v1","saveDataErrorExecution":"none","saveDataSuccessExecution":"none","saveManualExecutions":False},
          "pinData":{},"versionId":str(uuid.uuid4())}
Path("n8n/email-triage.json").write_text(json.dumps(workflow,indent=2),encoding="utf-8")
