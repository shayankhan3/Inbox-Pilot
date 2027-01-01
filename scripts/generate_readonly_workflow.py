import copy,json,uuid
from pathlib import Path
wf=json.loads(Path("n8n/email-triage.json").read_text(encoding="utf-8"))
wf["name"]="Inbox Pilot - Read-only Gmail polling"
wf["versionId"]=str(uuid.uuid4())
nodes=wf["nodes"]
nodes[:2]=[
{"id":str(uuid.uuid4()),"name":"Poll Gmail","type":"n8n-nodes-base.scheduleTrigger","typeVersion":1.2,"position":[-420,0],"parameters":{"rule":{"interval":[{"field":"minutes","minutesInterval":1}]}}},
{"id":str(uuid.uuid4()),"name":"List recent messages","type":"n8n-nodes-base.httpRequest","typeVersion":4.2,"position":[-200,0],"parameters":{
"url":"https://gmail.googleapis.com/gmail/v1/users/me/messages","authentication":"genericCredentialType","genericAuthType":"oAuth2Api","sendQuery":True,
"queryParameters":{"parameters":[{"name":"q","value":"in:inbox newer_than:1d"},{"name":"maxResults","value":"500"}]},
"options":{"pagination":{"pagination":{"paginationMode":"updateAParameterInEachRequest","parameters":{"parameters":[{"type":"qs","name":"pageToken","value":"={{ $response.body.nextPageToken }}"}]},"paginationCompleteWhen":"other","completeExpression":"={{ !$response.body.nextPageToken }}"}}}}},
{"id":str(uuid.uuid4()),"name":"Split message IDs","type":"n8n-nodes-base.code","typeVersion":2,"position":[20,0],"parameters":{"jsCode":"return items.flatMap(({json}) => (json.messages || []).map(m => ({json:{id:m.id}})));"}},
{"id":str(uuid.uuid4()),"name":"Get full message","type":"n8n-nodes-base.httpRequest","typeVersion":4.2,"position":[230,0],"parameters":{
"url":"=https://gmail.googleapis.com/gmail/v1/users/me/messages/{{ $json.id }}?format=full","authentication":"genericCredentialType","genericAuthType":"oAuth2Api","options":{}}}
]
wf["connections"].pop("Gmail Trigger")
wf["connections"]["Poll Gmail"]={"main":[[{"node":"List recent messages","type":"main","index":0}]]}
wf["connections"]["List recent messages"]={"main":[[{"node":"Split message IDs","type":"main","index":0}]]}
wf["connections"]["Split message IDs"]={"main":[[{"node":"Get full message","type":"main","index":0}]]}
Path("n8n/email-triage-readonly.json").write_text(json.dumps(wf,indent=2),encoding="utf-8")
