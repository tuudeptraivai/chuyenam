"""API của app Chuyển Âm.

Chạy:  .venv/bin/uvicorn backend.main:app --reload
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Body, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import audio, voices
from .config import MAX_TEXT_CHARS, SAMPLE_RATE, ensure_dirs, pick_device
from .tts.base import TTSEngine
from .tts.stub import StubEngine

# Model nạp một lần lúc khởi động rồi giữ trong bộ nhớ. Với 8GB RAM, nạp lại
# mỗi request là cách nhanh nhất để treo máy.
engine: TTSEngine = StubEngine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_dirs()
    print(f"[chuyenam] thiết bị : {pick_device()}")
    print(f"[chuyenam] engine   : {engine.name}")
    engine.load()
    print("[chuyenam] sẵn sàng")
    yield


app = FastAPI(title="Chuyển Âm", lifespan=lifespan)

# Frontend chạy ở cổng khác lúc phát triển (Vite: 5173).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class VoiceOut(BaseModel):
    id: str
    name: str
    ref_text: str
    duration: float


class TTSIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    voice_id: str | None = None


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "engine": engine.name,
        "device": pick_device(),
        "sample_rate": SAMPLE_RATE,
        "voices": len(voices.list_voices()),
    }


@app.get("/api/voices", response_model=list[VoiceOut])
def get_voices() -> list[VoiceOut]:
    return [VoiceOut(**v.__dict__) for v in voices.list_voices()]


@app.post("/api/voices", response_model=VoiceOut, status_code=201)
async def add_voice(
    name: str = Form(...),
    ref_text: str = Form(""),
    sample: UploadFile = File(...),
) -> VoiceOut:
    raw = await sample.read()
    try:
        voice = voices.register(name=name, ref_text=ref_text, raw_audio=raw)
    except audio.AudioError as exc:
        # Đây là lỗi người dùng sửa được (thu lại mẫu), không phải lỗi hệ thống.
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return VoiceOut(**voice.__dict__)


@app.delete("/api/voices/{voice_id}", status_code=204)
def remove_voice(voice_id: str) -> Response:
    if not voices.delete(voice_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy giọng này.")
    return Response(status_code=204)


@app.post("/api/tts")
def synthesize(payload: TTSIn = Body(...)) -> Response:
    ref_audio = None
    ref_text = ""

    if payload.voice_id:
        voice = voices.get(payload.voice_id)
        if voice is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy giọng này.")
        ref_audio, ref_text = voice.path, voice.ref_text

    wave = engine.synthesize(payload.text, ref_audio=ref_audio, ref_text=ref_text)
    return Response(
        content=audio.to_wav_bytes(wave),
        media_type="audio/wav",
        headers={"Content-Disposition": 'inline; filename="chuyenam.wav"'},
    )
