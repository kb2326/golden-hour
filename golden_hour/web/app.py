"""HTTP routes. Run: python -m uvicorn golden_hour.web.app:app"""
import os
import uuid
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import agent, mockpay, money, pipeline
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
    ai, store = ai or default_ai(), store or Store(os.environ.get("GOLDEN_HOUR_DB", "golden_hour.db"))
    app = FastAPI(title="Golden Hour (prototype)")

    @app.exception_handler(ProviderError)
    def provider_error(_: Request, e: ProviderError):
        return JSONResponse({"detail": e.user_message}, status_code=502)

    def need(case_id: str) -> CaseFile:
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
        case = need(case_id)
        case.story, case.claimed_rbi_before, case.sample_has_cover = body.story, body.claimed_rbi_before, body.sample_has_cover
        case.sample_frozen, case.follow = body.sample_frozen, None
        store.save(case)
        pipeline.understand(case, ai)
        return decide(case)

    @app.post("/api/cases/{case_id}/payments/{payment_id}/accept")
    def accept(case_id: str, payment_id: str) -> CaseFile:
        case = need(case_id)
        if payment_id not in {p.id for p in case.candidates}:
            raise HTTPException(404, "This payment is not waiting for you to check.")
        case.accepted_ids.append(payment_id)
        case.follow = None  # the total changes, so papers the agent made are out of date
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
        store.log(case_id, "letter read", f"{found.sender}: {found.outcome}")
        return case

    @app.post("/api/cases/{case_id}/agent/step")
    def agent_step(case_id: str, lang: str = "en") -> CaseFile:
        case = need(case_id)
        before = len(case.follow.steps) if case.follow else 0
        agent.step(case, ai, money.now(), lang)
        with store.lock:
            now = store.get(case_id)
            if now.follow is None or len(now.follow.steps) != before or len(now.follow.letters) != len(case.follow.letters):
                return now  # another request moved the case on, so this step is dropped
            now.follow = case.follow  # keep anything else that changed meanwhile
            store.save(now)
        if len(case.follow.steps) > before:
            s = case.follow.steps[-1]
            store.log(case_id, "agent step", f"{s.tool}: {'done' if s.ok else 'not allowed'}")
        return now

    @app.post("/api/cases/{case_id}/agent/{kind}/{reply}")
    def agent_answer(case_id: str, kind: str, reply: Literal["yes", "no"]) -> CaseFile:
        need(case_id)
        with store.edit(case_id) as case:
            if not agent.answer(case, kind, reply == "yes"):
                raise HTTPException(404, "This paper is not waiting for you.")
        store.log(case_id, "agent paper " + ("approved" if reply == "yes" else "declined") + " by user", kind)
        return case

    if STATIC.exists():
        app.mount("/static", StaticFiles(directory=STATIC), name="static")

        @app.get("/")
        def page():
            return FileResponse(STATIC / "index.html")

    return app


def __getattr__(name):  # build the app only when a server asks for it, so tests need no key
    if name == "app":
        return create_app()
    raise AttributeError(name)
