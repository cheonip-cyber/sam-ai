from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import imageio.v3 as iio
import numpy as np
from PIL import Image, ImageDraw


class VideoService:
    def __init__(self, base_data_dir: Path):
        self.video_dir = base_data_dir / "videos"
        self.video_dir.mkdir(parents=True, exist_ok=True)

    def render_storyboard_video(self, storyboard: dict[str, Any]) -> dict[str, str]:
        width, height = 1280, 720
        fps = 24
        video_id = uuid.uuid4().hex
        out_path = self.video_dir / f"{video_id}.mp4"

        with iio.imopen(out_path, "w", plugin="ffmpeg", fps=fps) as writer:
            for frame in storyboard["frames"]:
                sec = int(frame.get("durationSec", 6))
                image = self._build_slide(width, height, frame)
                arr = np.array(image)
                for _ in range(max(1, sec * fps)):
                    writer.write_frame(arr)

        return {
            "videoId": video_id,
            "downloadUrl": f"/videos/{video_id}.mp4",
        }

    def _build_slide(self, width: int, height: int, frame: dict[str, Any]) -> Image.Image:
        image = Image.new("RGB", (width, height), color=(10, 33, 66))
        draw = ImageDraw.Draw(image)

        draw.rectangle([(40, 40), (1240, 130)], fill=(20, 58, 110))
        draw.text((60, 70), f"{frame['frameNumber']}. {frame['section']}", fill=(255, 255, 255))

        draw.rectangle([(60, 180), (1220, 520)], fill=(240, 245, 255))
        draw.text((90, 220), frame.get("subtitle", ""), fill=(20, 20, 30))

        vp = frame.get("visualPrompt", "")[:160]
        draw.rectangle([(60, 560), (1220, 680)], fill=(225, 235, 250))
        draw.text((90, 595), vp, fill=(25, 45, 90))

        return image
