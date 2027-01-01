from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
import hmac
import uuid
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import select, update, func, or_
from sqlalchemy.exc import IntegrityError
from .config import Settings
from .schemas import EmailInput, Classification, CompleteInput, SheetCompleteInput
import hashlib
from .database import Email, AIResult, Task, Execution, ErrorLog, make_database
from .ai import classify
from .trello import create_card

def build_app(settings=None):
    settings = settings or Settings.from_env()
    @asynccontextmanager
    async def lifespan(app):
        settings.validate()
        app.state.sessions = make_database(settings.database_url)
        yield
    app = FastAPI(title="Email Triage Automation", version="1.0.0", lifespan=lifespan)
    static = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static), name="static")

    def auth(x_api_key: str = Header(default="")):
        if not hmac.compare_digest(x_api_key, settings.api_key):
            raise HTTPException(401, "Invalid API key")

    def db():
        with app.state.sessions() as session:
            yield session

    def find(session, source, email_id):
        return session.scalar(select(Email).where(Email.source == source, Email.email_id == email_id))

    def log(session, row, stage, outcome, error=None):
        session.add(Execution(email_pk=row.id, stage=stage, outcome=outcome))
        if error:
            session.add(ErrorLog(email_pk=row.id, stage=stage, message=error[:300]))

    def sheet_key(row):
        return hashlib.sha256(f"{row.source}:{row.email_id}".encode()).hexdigest()

    def sheet_row(row, classification):
        return {"task_key":sheet_key(row),"category":classification.category,
                "task_title":classification.task_title,"task_description":classification.task_description,
                "priority":classification.priority,"deadline":classification.deadline.isoformat() if classification.deadline else "",
                "status":"Open","source":row.source}

    def can_deliver(session,row):
        ai=session.get(AIResult,row.id)
        return bool(ai and ai.actionable and ai.category not in {"Spam","Newsletter","Updates"} and row.status in {"classified","task_error"})

    def serialize(session, row):
        ai = session.get(AIResult, row.id)
        task = session.get(Task, row.id)
        classification=Classification.model_validate_json(ai.payload) if ai else None
        return {"id":row.id,"email_id":row.email_id,"source":row.source,"sender":row.sender,
                "subject":row.subject,"received_at":row.received_at,"created_at":row.created_at,
                "status":row.status,"classification":classification.model_dump(mode="json") if classification else None,
                "sheet_row":sheet_row(row,classification) if settings.task_destination=="sheets" and classification and classification.action_required and classification.category not in {"Spam","Newsletter","Updates"} else None,
                "provider":ai.provider if ai else None,
                "task":{"card_id":task.card_id,"url":task.url,"mode":task.mode} if task else None}

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(static / "index.html")

    @app.get("/api/health")
    def health():
        try:
            with app.state.sessions() as s:
                s.scalar(select(func.count(Email.id)))
        except Exception:
            raise HTTPException(503, "Database unavailable")
        return {"status":"ok"}

    @app.get("/api/settings", dependencies=[Depends(auth)])
    def config():
        return {"ai_provider":settings.ai_provider,"trello_mode":settings.trello_mode,"task_destination":settings.task_destination,"gmail_cloud_allowed":settings.allow_gmail_cloud_ai,
                "trello_configured": settings.trello_mode=="live",
                "note":"Configured modes, not a live connection check."}

    @app.post("/api/workflow/classify", dependencies=[Depends(auth)])
    def classify_email(email: EmailInput, session=Depends(db)):
        # Unique source + message ID is the persistent idempotency key.
        row = find(session, email.source, email.email_id)
        retry = row is not None
        if row:
            if row.status != "classification_error":
                return {**serialize(session,row),"should_create":can_deliver(session,row),"duplicate":True}
            claimed=session.execute(update(Email).where(Email.id==row.id,Email.status=="classification_error").values(status="processing"))
            if not claimed.rowcount:
                session.rollback()
                return {**serialize(session,row),"should_create":False,"duplicate":True}
            session.commit()
            session.refresh(row)
        else:
            row=Email(source=email.source,email_id=email.email_id,sender=email.sender,subject=email.subject,
                      received_at=email.received_at,status="processing")
            session.add(row)
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                row=find(session,email.source,email.email_id)
                if not row:
                    raise HTTPException(409,"Concurrent processing; retry later")
                return {**serialize(session,row),"should_create":can_deliver(session,row),"duplicate":True}
        try:
            result=classify(email,settings)
            session.add(AIResult(email_pk=row.id,category=result.category,priority=result.priority,
                                 actionable=result.action_required,provider=settings.ai_provider,payload=result.model_dump_json()))
            row.status="classified" if result.action_required else "skipped"
            log(session,row,"classification","success")
            session.commit()
        except Exception as exc:
            session.rollback()
            row.status="classification_error"
            http_status=getattr(getattr(exc,"response",None),"status_code",None)
            reason=f"{type(exc).__name__}" + (f", HTTP {http_status}" if isinstance(http_status,int) else "")
            log(session,row,"classification","failed",f"Classification failed ({reason}); verify model/configuration.")
            session.commit()
        return {**serialize(session,row),"should_create":can_deliver(session,row),"duplicate":retry}

    @app.post("/api/workflow/complete", dependencies=[Depends(auth)])
    def complete(payload: CompleteInput,session=Depends(db)):
        if settings.task_destination != "trello":
            raise HTTPException(409,"Task destination is Google Sheets; use the Grok/Sheets workflow.")
        row=find(session,payload.source,payload.email_id)
        if not row:
            raise HTTPException(404,"Email not found")
        ai=session.get(AIResult,row.id)
        if not ai or not ai.actionable or ai.category in {"Spam","Newsletter","Updates"}:
            return serialize(session,row)
        # Claim task creation with a conditional SQL update to prevent concurrent POSTs.
        claimed=session.execute(update(Email).where(Email.id==row.id,Email.status.in_(["classified","task_error"])).values(status="creating_task"))
        if not claimed.rowcount:
            session.rollback()
            return serialize(session,row)
        session.commit()
        session.refresh(row)
        try:
            result=create_card(row.source,row.email_id,Classification.model_validate_json(ai.payload),settings)
            session.add(Task(email_pk=row.id,**result))
            row.status="task_created" if result["mode"]=="live" else "mock_task_created"
            log(session,row,"trello","success")
            session.commit()
        except Exception as exc:
            session.rollback()
            row.status="task_error"
            log(session,row,"trello","failed",f"Task creation failed ({type(exc).__name__}); reconcile board before retry.")
            session.commit()
        return serialize(session,row)

    @app.post("/api/workflow/sheet-complete", dependencies=[Depends(auth)])
    def complete_sheet(payload: SheetCompleteInput,session=Depends(db)):
        if settings.task_destination != "sheets":
            raise HTTPException(409,"Google Sheets is not the configured task destination.")
        row=find(session,payload.source,payload.email_id)
        if not row:
            raise HTTPException(404,"Email not found")
        ai=session.get(AIResult,row.id)
        if not ai or not ai.actionable or ai.category in {"Spam","Newsletter","Updates"} or not hmac.compare_digest(payload.sheet_key,sheet_key(row)):
            raise HTTPException(400,"Invalid sheet task reference")
        if session.get(Task,row.id):
            return serialize(session,row)
        # n8n calls this only after its Google Sheets upsert succeeds.
        claimed=session.execute(update(Email).where(Email.id==row.id,Email.status=="classified").values(status="sheet_task_created"))
        if not claimed.rowcount:
            session.rollback()
            return serialize(session,row)
        session.add(Task(email_pk=row.id,card_id=payload.sheet_key,url=settings.google_sheet_url or None,mode="sheets"))
        log(session,row,"google_sheets","success")
        session.commit()
        return serialize(session,row)

    @app.post("/api/test", dependencies=[Depends(auth)])
    def manual_test(email: EmailInput, session=Depends(db)):
        # Manual testing never writes to a live Trello board.
        if settings.trello_mode=="live":
            raise HTTPException(403,"Manual synthetic processing is disabled in live Trello mode. Use mock mode for testing.")
        email=email.model_copy(update={"source":"synthetic"})
        status=classify_email(email,session)
        if status["should_create"] and settings.task_destination=="trello":
            return complete(CompleteInput(source=email.source,email_id=email.email_id),session)
        return status

    @app.get("/api/emails",dependencies=[Depends(auth)])
    def emails(q:str="",status:str="",category:str="",priority:str="",limit:int=Query(100,ge=1,le=200),offset:int=Query(0,ge=0),session=Depends(db)):
        query=select(Email).outerjoin(AIResult,AIResult.email_pk==Email.id)
        if q:
            query=query.where(or_(Email.subject.contains(q,autoescape=True),Email.sender.contains(q,autoescape=True)))
        if status: query=query.where(Email.status==status)
        if category: query=query.where(AIResult.category==category)
        if priority: query=query.where(AIResult.priority==priority)
        rows=session.scalars(query.order_by(Email.id.desc()).offset(offset).limit(limit)).all()
        return [serialize(session,row) for row in rows]

    @app.get("/api/emails/{pk}",dependencies=[Depends(auth)])
    def email_detail(pk:int,session=Depends(db)):
        row=session.get(Email,pk)
        if not row: raise HTTPException(404,"Email not found")
        return serialize(session,row)

    @app.get("/api/tasks",dependencies=[Depends(auth)])
    def tasks(session=Depends(db)):
        return [serialize(session,row) for row in session.scalars(select(Email).join(Task,Task.email_pk==Email.id).order_by(Email.id.desc()).limit(200))]

    @app.get("/api/errors",dependencies=[Depends(auth)])
    def errors(session=Depends(db)):
        return [{"id":e.id,"email_pk":e.email_pk,"stage":e.stage,"message":e.message,"created_at":e.created_at}
                for e in session.scalars(select(ErrorLog).order_by(ErrorLog.id.desc()).limit(200))]

    @app.get("/api/stats",dependencies=[Depends(auth)])
    def stats(session=Depends(db)):
        counts=dict(session.execute(select(Email.status,func.count()).group_by(Email.status)).all())
        categories=dict(session.execute(select(AIResult.category,func.count()).group_by(AIResult.category)).all())
        actionable=session.scalar(select(func.count()).select_from(AIResult).where(AIResult.actionable==True))
        last=session.scalar(select(func.max(Execution.created_at)))
        return {"processed":sum(counts.values()),"actionable":actionable,"live_tasks":counts.get("task_created",0),
                "mock_tasks":counts.get("mock_task_created",0),"sheet_tasks":counts.get("sheet_task_created",0),"skipped":counts.get("skipped",0),
                "failed":counts.get("classification_error",0)+counts.get("task_error",0),"categories":categories,
                "statuses":counts,"last_execution":last}
    return app

app=build_app()
