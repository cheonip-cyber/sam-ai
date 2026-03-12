from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import fitz

MAX_FRAME_SEC = 10
MAX_TOTAL_SEC = 180
MIN_FRAMES = 10


@dataclass
class UploadedDoc:
    doc_id: str
    filename: str
    content_type: str
    path: Path


class AnalysisService:
    def __init__(self, base_data_dir: Path):
        self.base_data_dir = base_data_dir
        self.upload_dir = base_data_dir / "uploads"
        self.asset_dir = base_data_dir / "assets"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.asset_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, filename: str, content_type: str, payload: bytes) -> UploadedDoc:
        ext = Path(filename).suffix.lower() or ".pdf"
        doc_id = uuid.uuid4().hex
        out_path = self.upload_dir / f"{doc_id}{ext}"
        out_path.write_bytes(payload)
        return UploadedDoc(doc_id=doc_id, filename=filename, content_type=content_type, path=out_path)

    def analyze_pdf(self, uploaded: UploadedDoc) -> dict[str, Any]:
        doc = fitz.open(uploaded.path)
        page_texts: list[str] = []
        extracted_images: list[dict[str, Any]] = []

        doc_asset_dir = self.asset_dir / uploaded.doc_id
        doc_asset_dir.mkdir(parents=True, exist_ok=True)

        for page_idx, page in enumerate(doc):
            page_texts.append(page.get_text("text"))
            images = page.get_images(full=True)
            for image_idx, image in enumerate(images):
                xref = image[0]
                pix = fitz.Pixmap(doc, xref)
                if pix.n - pix.alpha >= 4:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                out_path = doc_asset_dir / f"page-{page_idx + 1}-img-{image_idx + 1}.png"
                pix.save(out_path)
                extracted_images.append(
                    {
                        "assetId": hashlib.md5(str(out_path).encode(), usedforsecurity=False).hexdigest(),
                        "page": page_idx + 1,
                        "path": f"/assets/{uploaded.doc_id}/{out_path.name}",
                        "description": f"PDF {page_idx + 1}페이지 추출 이미지 {image_idx + 1}",
                    }
                )

        full_text = "\n".join(page_texts)
        scenario = self._build_scenario(full_text)
        storyboard = self._build_storyboard(scenario, extracted_images)

        return {
            "docId": uploaded.doc_id,
            "filename": uploaded.filename,
            "meta": {
                "pages": len(doc),
                "extractedImageCount": len(extracted_images),
                "pdfRatio": 1.0,
            },
            "scenario": scenario,
            "storyboard": storyboard,
            "extractedAssets": extracted_images,
            "warnings": [],
        }

    def _summarize(self, text: str, fallback: str) -> str:
        cleaned = re.sub(r"\s+", " ", text).strip()
        return cleaned[:180] if cleaned else fallback

    def _build_scenario(self, text: str) -> dict[str, str]:
        parts = [chunk.strip() for chunk in re.split(r"[\.\n]", text) if chunk.strip()]
        fallback_lines = [
            "기관의 주요 시스템에서 이상 징후가 감지된 사례입니다.",
            "접근통제 미흡과 점검 누락이 복합적으로 작용했습니다.",
            "운영 중단과 데이터 노출 우려가 발생해 긴급 대응했습니다.",
            "정기 점검, 모의훈련, 대응체계 고도화가 핵심 교훈입니다.",
        ]
        selected = (parts + fallback_lines)[:8]
        return {
            "incidentOverview": self._summarize(" ".join(selected[:2]), fallback_lines[0]),
            "causeOrVulnerability": self._summarize(" ".join(selected[2:4]), fallback_lines[1]),
            "resultAndActions": self._summarize(" ".join(selected[4:6]), fallback_lines[2]),
            "insight": self._summarize(" ".join(selected[6:8]), fallback_lines[3]),
        }

    def _build_storyboard(self, scenario: dict[str, str], assets: list[dict[str, Any]]) -> dict[str, Any]:
        seed_texts = [
            ("사건개요", scenario["incidentOverview"]),
            ("사건개요", "사건 발생 시점과 초기 상황을 이해합니다."),
            ("원인/취약점", scenario["causeOrVulnerability"]),
            ("원인/취약점", "취약 구간과 실패한 통제지점을 점검합니다."),
            ("원인/취약점", "공격·오류가 확산된 경로를 분해합니다."),
            ("결과/조치", scenario["resultAndActions"]),
            ("결과/조치", "탐지, 차단, 복구까지 대응 타임라인을 정리합니다."),
            ("결과/조치", "유관 부서와 대외 커뮤니케이션을 병행합니다."),
            ("인사이트", scenario["insight"]),
            ("인사이트", "재발방지를 위한 훈련·점검 항목을 확정합니다."),
        ]

        frames: list[dict[str, Any]] = []
        total_sec = 0
        for idx, (section, text) in enumerate(seed_texts, start=1):
            duration = 8 if idx < len(seed_texts) else 7
            if total_sec + duration > MAX_TOTAL_SEC:
                duration = max(1, MAX_TOTAL_SEC - total_sec)
            total_sec += duration
            use_asset = assets[(idx - 1) % len(assets)]["path"] if assets else None
            script = self._trim_script(text)
            frames.append(
                {
                    "frameNumber": idx,
                    "section": section,
                    "durationSec": min(duration, MAX_FRAME_SEC),
                    "script": script,
                    "subtitle": script,
                    "visualPrompt": self._visual_prompt(section, text, use_asset),
                    "selectedAsset": use_asset,
                }
            )

        return {
            "totalDurationSec": sum(frame["durationSec"] for frame in frames),
            "frameCount": len(frames),
            "frames": frames,
        }

    def refresh_visual_prompt(self, section: str, script: str, selected_asset: str | None) -> str:
        return self._visual_prompt(section, script, selected_asset)

    def _trim_script(self, text: str) -> str:
        compact = re.sub(r"\s+", " ", text).strip()
        if len(compact) <= 40:
            return compact
        return compact[:37] + "..."

    def _visual_prompt(self, section: str, text: str, asset_path: str | None) -> str:
        base = (
            f"{section} 장면. 푸른 계열 교육용 인포그래픽 스타일, 고가독성 한글 타이포. "
            f"핵심 문장: '{self._trim_script(text)}'. "
            "레이아웃은 제목 상단, 핵심 포인트 3개 중앙 카드, 하단 진행바 구성."
        )
        if asset_path:
            return (
                base
                + f" 참조 이미지({asset_path})의 객체 배치와 색상 대비를 유지하고, "
                "도표 축/범례 위치를 유사하게 복원하세요."
            )
        return base + " 관련 현장 사진/도표를 균형 있게 배치하세요."
