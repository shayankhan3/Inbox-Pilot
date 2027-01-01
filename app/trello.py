import hashlib
from .schemas import Classification

def marker_for(source, email_id):
    return "triage-ref:" + hashlib.sha256(f"{source}:{email_id}".encode()).hexdigest()

def create_card(source, email_id, result: Classification, settings):
    marker = marker_for(source, email_id)
    if settings.trello_mode == "mock":
        return {"card_id": "mock-" + marker[-20:], "url": None, "mode": "mock"}
    import httpx
    auth = {"key":settings.trello_api_key, "token":settings.trello_token}
    base = "https://api.trello.com/1"
    with httpx.Client(timeout=20) as client:
        # Reconcile previous ambiguous POST outcomes, including cards moved within the board.
        response = client.get(f"{base}/boards/{settings.trello_board_id}/cards",
                              params={**auth,"filter":"all","fields":"id,desc,url"})
        response.raise_for_status()
        for card in response.json():
            if marker in card.get("desc", "").splitlines():
                return {"card_id":card["id"], "url":card.get("url"), "mode":"live"}
        payload = {"idList":settings.trello_list_id,"name":result.task_title,
                   "desc":f"{result.task_description}\n\nPriority: {result.priority}\n{marker}"}
        label = getattr(settings, "label_" + result.priority.lower())
        if label:
            payload["idLabels"] = label
        if result.deadline:
            payload["due"] = result.deadline.isoformat() + "T23:59:59Z"
        # Do not retry an uncertain POST automatically.
        response = client.post(f"{base}/cards", params=auth, json=payload)
        response.raise_for_status()
        card = response.json()
        return {"card_id":card["id"], "url":card.get("url"), "mode":"live"}
