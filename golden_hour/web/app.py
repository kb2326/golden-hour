"""HTTP routes. Run: python -m uvicorn golden_hour.web.app:app"""
import os
import secrets
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import agent, health, mockpay, money, observe, pipeline
from ..adapters.observed import ObservedAI
from ..flow import CaseFlow
from ..models import CaseFile
from ..ports import AI, ProviderError
from ..store import Store

STATIC = Path(__file__).parent / "static"
MAX_IMAGE, MAX_AUDIO = 8 * 1024 * 1024, 6 * 1024 * 1024


class Story(BaseModel):
    story: str = Field(min_length=10, max_length=6000)
    claimed_rbi_before: bool | None = None
    sample_has_cover: bool = True
    sample_frozen: bool = True


def default_ai() -> AI:
    if os.environ.get("GOLDEN_HOUR_OFFLINE") == "1":
        from ..adapters.scripted import ScriptedAI
        return ScriptedAI()
    if os.environ.get("GOLDEN_HOUR_FAKE") == "1":
        from ..adapters.fakes import FakeAI
        return FakeAI()
    from ..adapters.sarvam import Sarvam
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is empty. Add it to .env.")
    return Sarvam(key)


def create_app(ai: AI | None = None, store: Store | None = None, load=mockpay.load) -> FastAPI:
    load_dotenv()
    store = store or Store(os.environ.get("GOLDEN_HOUR_DB", "golden_hour.db"))
    ai = ObservedAI(ai or default_ai(), store)  # every AI call goes into the call log
    offline = ai.provider == "scripted"
    flow = CaseFlow(store, ai)
    deciding: dict[str, threading.Lock] = {}  # one decision at a time per case, as each one takes a second of AI work
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        threading.Thread(target=flow.resume_stuck, daemon=True, name="resume-stuck").start()  # finish work a stop cut short
        yield

    app = FastAPI(title="Golden Hour (prototype)", lifespan=lifespan)

    @app.exception_handler(ProviderError)
    def provider_error(_: Request, e: ProviderError):
        return JSONResponse({"detail": e.user_message}, status_code=502)

    def need(case_id: str) -> CaseFile:
        observe.set_case(case_id)  # AI calls in this request are counted for this case
        case = store.get(case_id)
        if not case:
            raise HTTPException(404, "This case was not found.")
        return case

    def read_image(file: UploadFile) -> bytes:
        image = read(file, MAX_IMAGE)
        if not image.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise HTTPException(415, "Please add a PNG or JPG image.")
        return image

    def read(file: UploadFile, limit: int) -> bytes:
        data = file.file.read(limit + 1)
        if not data:
            raise HTTPException(400, "The file is empty.")
        if len(data) > limit:
            raise HTTPException(413, "The file is too large.")
        return data

    @app.post("/api/cases")
    def new_case() -> CaseFile:
        case = CaseFile(id=uuid.uuid4().hex)
        store.save(case)
        store.log(case.id, "opened")
        return case

    @app.get("/api/cases/{case_id}")
    def get_case(case_id: str) -> CaseFile:
        return need(case_id)

    @app.post("/api/cases/{case_id}/audio")
    def audio(case_id: str, file: UploadFile):
        need(case_id)
        text = ai.transcribe(read(file, MAX_AUDIO), file.filename or "clip.webm")
        store.log(case_id, "voice clip heard", f"{len(text)} characters")
        return {"text": text}

    @app.post("/api/cases/{case_id}/screenshots")
    def screenshot(case_id: str, file: UploadFile):
        need(case_id)
        image = read_image(file)
        found = ai.read_screenshot(image, file.filename or "screenshot")
        found.id = uuid.uuid4().hex[:8]
        with store.edit(case_id) as case:
            case.evidence.append(found)
        store.log(case_id, "screenshot read", f"{found.doc_type} UTR {found.utr}")
        in_history = bool(found.utr) and any(p.utr == found.utr for p in load()[0])
        return {"evidence": found, "in_history": in_history}

    def decide(case: CaseFile) -> CaseFile:
        book, policy = load()
        pipeline.decide(case, ai, book, policy if case.sample_has_cover else None, money.now())
        with store.lock:  # keep screenshots that arrived while the AI was working
            case.evidence = store.get(case.id).evidence
            store.save(case)
        store.log(case.id, "decided", f"{case.facts.kind.value}, {len(case.payments)} payments, {case.timings_ms}")
        return case

    @app.post("/api/cases/{case_id}/analyse")
    def analyse(case_id: str, body: Story) -> CaseFile:
        need(case_id)
        with deciding.setdefault(case_id, threading.Lock()):
            with store.edit(case_id) as case:
                case.story, case.claimed_rbi_before, case.sample_has_cover = body.story, body.claimed_rbi_before, body.sample_has_cover
                case.sample_frozen, case.follow = body.sample_frozen, None
            flow.reset(case_id)
            pipeline.understand(case, ai)
            return decide(case)

    @app.post("/api/cases/{case_id}/payments/{payment_id}/accept")
    def accept(case_id: str, payment_id: str) -> CaseFile:
        need(case_id)
        with deciding.setdefault(case_id, threading.Lock()):
            case = need(case_id)  # read again, as another tap may have finished while this one waited
            if payment_id not in {p.id for p in case.candidates}:
                raise HTTPException(404, "This payment is not waiting for you to check.")
            case.accepted_ids.append(payment_id)
            case.follow = None  # the total changes, so papers the agent made are out of date
            flow.reset(case_id)
            store.log(case_id, "payment accepted by user", payment_id)
            return decide(case)

    @app.post("/api/cases/{case_id}/drafts/{channel}/confirm")
    def confirm(case_id: str, channel: str) -> CaseFile:
        need(case_id)
        with store.edit(case_id) as case:
            if not pipeline.confirm(case, channel):
                raise HTTPException(404, "This draft was not found.")
        store.log(case_id, "draft confirmed by user", channel)
        return case

    @app.post("/api/cases/{case_id}/letter")
    def letter(case_id: str, file: UploadFile, day: int = Query(20, ge=0, le=365)) -> CaseFile:
        if not need(case_id).drafts:
            raise HTTPException(409, "Prepare your papers first.")
        text = ai.read_screenshot(read_image(file), file.filename or "letter").raw_text
        if len(text) < 10:
            raise HTTPException(422, "The letter could not be read. Try a clearer image.")
        found = agent.read_letter(ai, text)
        with store.edit(case_id) as case:
            agent.receive(case, found, day)
        flow.reset(case_id)
        store.log(case_id, "letter read", f"{found.sender}: {found.outcome}")
        return case

    @app.post("/api/cases/{case_id}/agent/run")
    def agent_run(case_id: str) -> CaseFile:
        """Works until the agent needs the user. The page reads the case meanwhile to show each step."""
        need(case_id)
        flow.run(case_id)
        return need(case_id)

    @app.post("/api/cases/{case_id}/agent/{kind}/{reply}")
    def agent_answer(case_id: str, kind: str, reply: Literal["yes", "no"]) -> CaseFile:
        need(case_id)
        if not flow.answer(case_id, kind, reply == "yes"):
            raise HTTPException(404, "This paper is not waiting for you.")
        store.log(case_id, "agent paper " + ("approved" if reply == "yes" else "declined") + " by user", kind)
        return need(case_id)

    @app.get("/api/about")
    def about():
        """The page shows a banner when the answers are scripted and not from AI."""
        return {"offline": offline}

    def operator_only(request: Request) -> None:
        """Health shows traffic, errors and costs, for the people running the server. With GOLDEN_HOUR_HEALTH_TOKEN set,
        the token is always needed (behind a proxy every visitor looks local). Without it, only this machine may look."""
        token = os.environ.get("GOLDEN_HOUR_HEALTH_TOKEN", "")
        if token:
            if secrets.compare_digest(request.headers.get("x-health-token", ""), token):
                return
        elif request.client and request.client.host in {"127.0.0.1", "::1"}:
            return
        raise HTTPException(403, "The health page is only for the people running this server.")

    @app.get("/api/health")
    def health_report(request: Request):
        operator_only(request)
        return health.summary(store, running=flow.running_count(), offline=offline)

    if STATIC.exists():
        app.mount("/static", StaticFiles(directory=STATIC), name="static")

        @app.get("/")
        def page():
            return FileResponse(STATIC / "index.html")

        @app.get("/health")
        def health_page():
            return FileResponse(STATIC / "health.html")

    return app


def __getattr__(name):  # build the app only when a server asks for it, so tests need no key
    if name == "app":
        return create_app()
    raise AttributeError(name)
