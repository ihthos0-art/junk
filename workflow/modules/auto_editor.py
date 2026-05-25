"""Auto-Editor — AI-driven video editing for viral TikTok clips.

Orchestrates footage analysis (Whisper + librosa + Qwen3-VL),
EDL generation, safe-zone validation, and FFmpeg rendering.
"""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

import yaml

from workflow.modules.edl_engine import (
    SAFE_ZONE_HORIZONTAL,
    SAFE_ZONE_VERTICAL,
    TIKTOK_HEIGHT,
    TIKTOK_WIDTH,
    edl_to_ffmpeg_filter,
    render_with_ffmpeg,
    validate_edl,
)

logger = logging.getLogger("viralflow.auto_editor")


class AutoEditor:
    """End-to-end auto-editor for TikTok viral clips.

    Usage::

        editor = AutoEditor(output_dir=Path("output"))
        ready = editor.edit(
            video_path=Path("raw.mp4"),
            sound_path=Path("trend.mp3"),
            template_name="fit-check",
        )
    """

    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = output_dir or Path("output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger("viralflow.auto_editor")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def edit(self, video_path: Path, sound_path: Path, template_name: str) -> Path:
        """Run the full editing pipeline.

        Args:
            video_path: Path to raw footage.
            sound_path: Path to trending sound / BGM.
            template_name: Name of the template file (without ``.yaml``).

        Returns:
            Path to the rendered ``ready_video.mp4``.
        """
        template = self._load_template(template_name)
        analysis = self._analyze_footage(video_path, sound_path)
        edl = self._generate_edl(analysis, template)
        if not self._validate_edl(edl):
            raise ValueError("EDL validation failed; see logs for details")
        warnings = self._safe_zone_check(edl)
        for w in warnings:
            self.logger.warning("Safe-zone warning: %s", w)
        return self._render(edl, video_path, sound_path, template)

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------

    def _analyze_footage(self, video_path: Path, sound_path: Path) -> dict[str, Any]:
        """Analyze video and audio to extract hooks, beats, transcription, etc."""
        analysis: dict[str, Any] = {
            "transcription": [],
            "beat_drops": [],
            "bpm": 120.0,
            "onsets": [],
            "visual_events": [],
            "hooks": [],
            "reveal_frames": [],
            "dead_air": [],
            "duration": 0.0,
        }

        # --- Video metadata ---
        try:
            import cv2
            cap = cv2.VideoCapture(str(video_path))
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0.0
            analysis["duration"] = duration
            cap.release()
        except Exception as e:
            self.logger.warning("Could not read video metadata: %s", e)

        # --- Whisper transcription ---
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("base", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(str(video_path), word_timestamps=True)
            words = []
            for seg in segments:
                for word in seg.words:
                    words.append({
                        "word": word.word,
                        "start": word.start,
                        "end": word.end,
                        "probability": word.probability,
                    })
            analysis["transcription"] = words
        except Exception as e:
            self.logger.warning("Whisper transcription failed: %s", e)

        # --- Librosa beat detection ---
        try:
            import librosa
            y, sr = librosa.load(str(sound_path), sr=None)
            tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
            onset_env = librosa.onset.onset_strength(y=y, sr=sr)
            onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr)
            analysis["bpm"] = float(tempo)
            analysis["beat_drops"] = [
                float(librosa.frames_to_time(f, sr=sr)) for f in onsets[:8]
            ]
            analysis["onsets"] = [
                float(librosa.frames_to_time(f, sr=sr)) for f in onsets
            ]
        except Exception as e:
            self.logger.warning("Librosa beat detection failed: %s", e)

        # --- Visual analysis (OpenCV scene detection + optional Qwen3-VL) ---
        try:
            self._visual_analysis(video_path, analysis)
        except Exception as e:
            self.logger.warning("Visual analysis failed: %s", e)

        # --- Qwen3 VL (optional, via Ollama) ---
        try:
            qwen_result = self._qwen3vl_analyze(video_path)
            if qwen_result:
                analysis["qwen3vl"] = qwen_result
                if "hook_time" in qwen_result:
                    analysis["hooks"].append(qwen_result["hook_time"])
                if "reveal_time" in qwen_result:
                    analysis["reveal_frames"].append(qwen_result["reveal_time"])
                if "dead_air_segments" in qwen_result:
                    analysis["dead_air"].extend(qwen_result["dead_air_segments"])
        except Exception as e:
            self.logger.warning("Qwen3-VL analysis failed: %s", e)

        return analysis

    def _visual_analysis(self, video_path: Path, analysis: dict[str, Any]) -> None:
        """Scene-change detection with OpenCV."""
        import cv2
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        prev_hist = None
        scene_changes = []
        step = max(1, int(fps))
        for frame_num in range(0, total_frames, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
            if prev_hist is not None:
                diff = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CHI_SQUARE)
                if diff > 15.0:
                    scene_changes.append(frame_num / fps)
            prev_hist = hist

        cap.release()

        analysis["visual_events"] = scene_changes
        if scene_changes:
            analysis["hooks"].append(scene_changes[0])
            if len(scene_changes) > 1:
                analysis["reveal_frames"].append(scene_changes[1])

        if not analysis.get("transcription"):
            analysis["dead_air"].append(
                {"start": 0.0, "end": min(0.5, analysis.get("duration", 0.5))}
            )

    def _qwen3vl_analyze(self, video_path: Path) -> dict[str, Any]:
        """Send sampled frames to Qwen3-VL via Ollama."""
        import ollama
        import cv2

        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        frames_b64 = []
        timestamps = [0, 1, 3, 5]
        for t in timestamps:
            frame_num = int(t * fps)
            if frame_num >= total_frames:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if ret:
                _, buf = cv2.imencode(".jpg", frame)
                frames_b64.append(base64.b64encode(buf).decode("utf-8"))
        cap.release()

        if not frames_b64:
            return {}

        prompt = (
            "Analyze these video frames for a TikTok viral clip. "
            "Identify in JSON: hook_time (seconds), reveal_time (seconds), "
            "dead_air_segments (list of {start,end}), text_placement (string). "
            "Return ONLY valid JSON."
        )

        response = ollama.chat(
            model="qwen3-vl",
            messages=[{"role": "user", "content": prompt, "images": frames_b64}],
        )
        text = response["message"]["content"]
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        return json.loads(text.strip())

    # ------------------------------------------------------------------
    # EDL generation
    # ------------------------------------------------------------------

    def _generate_edl(
        self, analysis: dict[str, Any], template: dict[str, Any]
    ) -> dict[str, Any]:
        """Merge analysis data with template rules to produce an EDL document."""
        duration = float(analysis.get("duration", 0.0))
        if duration <= 0:
            duration = 15.0

        # --- Cuts ---
        edl_entries: list[dict[str, Any]] = []
        cuts = template.get("cuts", [])

        for cut in cuts:
            if cut.get("type") == "silence_remove":
                self._apply_silence_cuts(analysis, edl_entries)
            elif cut.get("type") == "trim_start":
                self._apply_trim_start(analysis, edl_entries, cut)

        keep_segments = self._build_keep_segments(duration, edl_entries)

        # --- Effects ---
        effects = template.get("effects", [])
        keep_segments = self._apply_effects(keep_segments, effects, analysis)

        # --- Text overlays ---
        text_overlays = []
        for overlay in template.get("overlays", []):
            if overlay.get("type") == "hook_text":
                text = overlay.get("text", "{{hook_text}}")
                if text == "{{hook_text}}":
                    hooks = analysis.get("hooks", [])
                    text = hooks[0] if hooks else "wait for the drop..."
                pos = overlay.get("position", ["center", "upper_third"])
                text_overlays.append({
                    "text": str(text),
                    "x": pos[0],
                    "y": pos[1],
                    "start": self._parse_time(overlay.get("appear_at", "0.0s")),
                    "end": self._parse_time(overlay.get("appear_at", "0.0s"))
                    + self._parse_time(overlay.get("duration", "3.0s")),
                    "font": overlay.get("font", "MontserratBold"),
                    "size": overlay.get("size", 40),
                    "color": overlay.get("color", "#FFFFFF"),
                    "stroke": overlay.get("stroke", "#000000"),
                })

        # --- Transitions ---
        transitions = template.get("transitions", [])
        transition_cfg = transitions[0] if transitions else {}

        # --- Assemble EDL ---
        edl_doc: dict[str, Any] = {
            "edl": keep_segments,
            "text_overlays": text_overlays,
            "captions": template.get("captions", {}),
            "audio": template.get("audio", {}),
            "transitions": transition_cfg,
            "transcription": analysis.get("transcription", []),
        }

        return edl_doc

    def _apply_silence_cuts(
        self, analysis: dict[str, Any], edl_entries: list[dict]
    ) -> None:
        """Add cut entries for long silent gaps in transcription."""
        words = analysis.get("transcription", [])
        if not words:
            return
        min_silence = 0.3
        prev_end = float(words[0]["end"])
        for word in words[1:]:
            gap = float(word["start"]) - prev_end
            if gap > min_silence:
                edl_entries.append({
                    "start": prev_end,
                    "end": float(word["start"]),
                    "action": "cut",
                    "reason": "silence",
                })
            prev_end = float(word["end"])

    def _apply_trim_start(
        self,
        analysis: dict[str, Any],
        edl_entries: list[dict],
        cut: dict,
    ) -> None:
        """Trim initial dead air."""
        max_dead_air = self._parse_time(cut.get("max_dead_air", "0.5s"))
        for dead in analysis.get("dead_air", []):
            dead_dur = float(dead["end"]) - float(dead["start"])
            if dead_dur <= max_dead_air:
                edl_entries.append({
                    "start": float(dead["start"]),
                    "end": float(dead["end"]),
                    "action": "cut",
                    "reason": "dead air",
                })

    def _build_keep_segments(
        self, duration: float, cuts: list[dict]
    ) -> list[dict[str, Any]]:
        """Build keep segments from duration and sorted cut list."""
        if not cuts:
            return [{"start": 0.0, "end": duration, "action": "keep", "reason": "full"}]

        cuts = sorted(cuts, key=lambda x: x["start"])
        segments: list[dict[str, Any]] = []
        current = 0.0

        for cut in cuts:
            if cut["start"] > current:
                segments.append({
                    "start": current,
                    "end": cut["start"],
                    "action": "keep",
                    "reason": "content",
                })
            current = max(current, cut["end"])

        if current < duration:
            segments.append({
                "start": current,
                "end": duration,
                "action": "keep",
                "reason": "content",
            })

        return segments

    def _apply_effects(
        self,
        segments: list[dict[str, Any]],
        effects: list[dict],
        analysis: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Inject effect segments (zoom, speed) into keep timeline."""
        result: list[dict[str, Any]] = []
        beat_drops = analysis.get("beat_drops", [])

        for seg in segments:
            seg_start = float(seg["start"])
            seg_end = float(seg["end"])

            drops_in_seg = [t for t in beat_drops if seg_start <= t < seg_end]
            if not drops_in_seg or not effects:
                result.append(seg)
                continue

            cursor = seg_start
            for drop in drops_in_seg:
                for effect in effects:
                    if effect.get("type") == "beat_drop_zoom":
                        mag = float(effect.get("magnitude", 1.15))
                        dur = self._parse_time(effect.get("duration", "0.3s"))
                        if cursor < drop:
                            result.append({
                                "start": cursor,
                                "end": drop,
                                "action": "keep",
                                "reason": "content",
                            })
                        result.append({
                            "start": drop,
                            "end": min(drop + dur, seg_end),
                            "action": "zoom_pulse",
                            "magnitude": mag,
                            "reason": "beat drop",
                        })
                        cursor = drop + dur

            if cursor < seg_end:
                result.append({
                    "start": cursor,
                    "end": seg_end,
                    "action": "keep",
                    "reason": "content",
                })

        return result

    @staticmethod
    def _parse_time(val: Any) -> float:
        """Parse template time values like ``0.5s`` or ``3``."""
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            return float(val.replace("s", "").strip())
        return 0.0

    # ------------------------------------------------------------------
    # Validation & safe zones
    # ------------------------------------------------------------------

    def _validate_edl(self, edl: dict[str, Any]) -> bool:
        """Validate EDL using the engine."""
        valid, errors = validate_edl(edl)
        if not valid:
            for e in errors:
                self.logger.error("EDL validation: %s", e)
        return valid

    def _safe_zone_check(self, edl: dict[str, Any]) -> list[str]:
        """Check that text overlays land inside TikTok safe zones."""
        warnings: list[str] = []
        for i, overlay in enumerate(edl.get("text_overlays", [])):
            y_raw = overlay.get("y", "upper_third")
            if y_raw == "upper_third":
                y_val = TIKTOK_HEIGHT * 0.15
            elif y_raw == "lower_safe_zone":
                y_val = TIKTOK_HEIGHT * 0.82
            elif y_raw == "center":
                y_val = TIKTOK_HEIGHT * 0.5
            else:
                try:
                    y_val = float(y_raw)
                except (ValueError, TypeError):
                    y_val = 0.0

            safe_top = TIKTOK_HEIGHT * SAFE_ZONE_VERTICAL
            safe_bottom = TIKTOK_HEIGHT * (1.0 - SAFE_ZONE_VERTICAL)

            text_preview = str(overlay.get("text", ""))[:20]
            if y_val < safe_top:
                warnings.append(
                    f"Overlay {i} '{text_preview}...' is in the top unsafe zone"
                )
            if y_val > safe_bottom:
                warnings.append(
                    f"Overlay {i} '{text_preview}...' is in the bottom unsafe zone"
                )

        return warnings

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _render(
        self,
        edl: dict[str, Any],
        video_path: Path,
        sound_path: Path,
        template: dict[str, Any],
    ) -> Path:
        """Generate FFmpeg filter graph and render."""
        filter_graph = edl_to_ffmpeg_filter(edl, video_path, sound_path)
        output_path = self.output_dir / "ready_video.mp4"
        return render_with_ffmpeg(video_path, sound_path, filter_graph, output_path, template)

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def _load_template(self, name: str) -> dict[str, Any]:
        """Load a YAML template from ``workflow/templates``."""
        template_dir = Path(__file__).parent.parent / "templates"
        path = template_dir / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Template not found: {path}")
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)
