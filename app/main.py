from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.services.analysis import AnalysisService
from app.services.video import VideoService

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

analysis_service = AnalysisService(DATA_DIR)
video_service = VideoService(DATA_DIR)

app = FastAPI(title="교육용 사례 영상 자동화 시스템")
app.mount("/assets", StaticFiles(directory=DATA_DIR / "assets"), name="assets")
app.mount("/videos", StaticFiles(directory=DATA_DIR / "videos"), name="videos")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/analyze")
async def analyze_report(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF 문서만 지원합니다.")

    payload = await file.read()
    uploaded = analysis_service.save_upload(file.filename, file.content_type or "application/pdf", payload)
    result = analysis_service.analyze_pdf(uploaded)
    return {"ok": True, "data": result}


@app.post("/api/storyboard/refresh-prompts")
async def refresh_prompts(storyboard_json: str = Form(...)) -> dict[str, Any]:
    storyboard = json.loads(storyboard_json)
    for frame in storyboard.get("frames", []):
        frame["visualPrompt"] = analysis_service.refresh_visual_prompt(
            frame.get("section", "일반"),
            frame.get("script", ""),
            frame.get("selectedAsset"),
        )
    storyboard["totalDurationSec"] = sum(int(f.get("durationSec", 0)) for f in storyboard.get("frames", []))
    return {"ok": True, "data": storyboard}


@app.post("/api/video/export")
async def export_video(storyboard_json: str = Form(...)) -> dict[str, Any]:
    storyboard = json.loads(storyboard_json)
    for frame in storyboard.get("frames", []):
        if int(frame.get("durationSec", 0)) > 10:
            raise HTTPException(status_code=400, detail="각 프레임은 10초를 초과할 수 없습니다.")
    total = sum(int(frame.get("durationSec", 0)) for frame in storyboard.get("frames", []))
    if total > 180:
        raise HTTPException(status_code=400, detail="총 러닝타임은 180초를 초과할 수 없습니다.")

    export = video_service.render_storyboard_video(storyboard)
    return {"ok": True, "data": export}
