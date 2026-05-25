"""EDL Engine — validates EDL JSON and compiles FFmpeg filter graphs.

Supports cuts, speed ramps, zoom pulses, xfade transitions, text overlays,
caption burn-in (SRT), audio ducking, and loudness normalization.
"""

from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger("viralflow.edl_engine")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TIKTOK_WIDTH = 1080
TIKTOK_HEIGHT = 1920
SAFE_ZONE_VERTICAL = 0.15
SAFE_ZONE_HORIZONTAL = 0.10

VALID_ACTIONS = frozenset(
    {
        "cut",
        "keep",
        "zoom_pulse",
        "speed_1.5x",
        "speed_2x",
        "speed_0.5x",
        "xfade",
    }
)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def validate_edl(edl: dict) -> tuple[bool, list[str]]:
    """Validate an EDL document.

    Args:
        edl: The EDL dictionary.

    Returns:
        ``(is_valid, list_of_errors)``.
    """
    errors: list[str] = []

    if not isinstance(edl, dict):
        return False, ["EDL must be a dict"]

    if "edl" not in edl:
        errors.append("Missing top-level 'edl' key")
    else:
        timeline = edl["edl"]
        if not isinstance(timeline, list):
            errors.append("'edl' must be a list")
        else:
            for i, entry in enumerate(timeline):
                if not isinstance(entry, dict):
                    errors.append(f"EDL entry {i} is not a dict")
                    continue
                for key in ("start", "end"):
                    if key not in entry:
                        errors.append(f"EDL entry {i} missing '{key}'")
                    elif not isinstance(entry[key], (int, float)):
                        errors.append(f"EDL entry {i} '{key}' must be numeric")
                if "action" not in entry:
                    errors.append(f"EDL entry {i} missing 'action'")
                elif entry["action"] not in VALID_ACTIONS:
                    errors.append(
                        f"EDL entry {i} invalid action '{entry['action']}'"
                    )
                if entry.get("start", 0) > entry.get("end", 0):
                    errors.append(f"EDL entry {i} start > end")

    if "text_overlays" in edl:
        for i, overlay in enumerate(edl["text_overlays"]):
            for key in ("text", "x", "y", "start", "end"):
                if key not in overlay:
                    errors.append(f"Text overlay {i} missing '{key}'")

    if "captions" in edl and not isinstance(edl["captions"], dict):
        errors.append("'captions' must be a dict")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# SRT helpers
# ---------------------------------------------------------------------------


def _format_srt_time(seconds: float) -> str:
    """Convert seconds to SRT ``HH:MM:SS,mmm``."""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def generate_srt_captions(transcription: list[dict], output_path: Path) -> Path:
    """Write word-level transcription to an SRT file.

    Args:
        transcription: List of word dicts with keys ``word``, ``start``, ``end``.
        output_path: Destination ``.srt`` file.

    Returns:
        The ``output_path`` for convenience.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for i, word in enumerate(transcription):
            start = float(word["start"])
            end = float(word["end"])
            f.write(f"{i + 1}\n")
            f.write(f"{_format_srt_time(start)} --> {_format_srt_time(end)}\n")
            f.write(f"{word['word'].strip()}\n\n")
    return output_path


# ---------------------------------------------------------------------------
# Filter-graph generation
# ---------------------------------------------------------------------------


def _segment_duration(seg: dict) -> float:
    """Compute real duration of a segment (accounts for speed ramps)."""
    dur = float(seg["end"]) - float(seg["start"])
    action = seg.get("action", "keep")
    if action.startswith("speed_"):
        speed_str = action.replace("speed_", "").replace("x", "")
        try:
            speed = float(speed_str)
        except ValueError:
            speed = 1.0
        dur /= speed
    return max(0.0, dur)


def _build_segment_filter(seg: dict, input_label: str, output_label: str) -> tuple[str, str]:
    """Build FFmpeg filter chains for a single video segment.

    Returns:
        ``(video_chain, audio_chain)``.
    """
    start = float(seg["start"])
    end = float(seg["end"])
    action = seg.get("action", "keep")

    v_filters: list[str] = [
        f"trim=start={start}:end={end}",
        "setpts=PTS-STARTPTS",
    ]
    a_filters: list[str] = [
        f"atrim=start={start}:end={end}",
        "asetpts=PTS-STARTPTS",
    ]

    if action == "zoom_pulse":
        mag = float(seg.get("magnitude", 1.15))
        zoom_expr = f"min({mag},1+0.15*on)"
        v_filters.append(
            f"zoompan=z='{zoom_expr}':d=1:s={TIKTOK_WIDTH}x{TIKTOK_HEIGHT}"
        )
    elif action.startswith("speed_"):
        speed_str = action.replace("speed_", "").replace("x", "")
        try:
            speed = float(speed_str)
        except ValueError:
            speed = 1.0
        v_filters.append(f"setpts={1.0 / speed}*PTS")
        a_filters.append(f"atempo={speed}")

    a_input = input_label.replace("v", "a", 1)
    v_chain = f"[{input_label}]{','.join(v_filters)}[{output_label}]"
    a_chain = f"[{a_input}]{','.join(a_filters)}[a{output_label.lstrip('v')}]"
    return v_chain, a_chain


def _build_video_chain(
    segments: list[dict], transition_cfg: dict | None
) -> tuple[str, str, str]:
    """Build video and audio segment chains.

    Returns:
        ``(graph_snippet, final_v_label, final_a_label)``.
    """
    segment_chains: list[str] = []
    v_labels: list[str] = []
    a_labels: list[str] = []

    for i, seg in enumerate(segments):
        v_label = f"vseg{i}"
        a_label = f"aseg{i}"
        v_chain, a_chain = _build_segment_filter(seg, "0:v", v_label)
        segment_chains.append(v_chain)
        segment_chains.append(a_chain)
        v_labels.append(v_label)
        a_labels.append(a_label)

    use_xfade = (
        transition_cfg is not None and transition_cfg.get("type") == "xfade"
    )

    if len(segments) == 1:
        return ";".join(segment_chains), v_labels[0], a_labels[0]

    if use_xfade:
        xfade_name = transition_cfg.get("name", "smoothleft")
        xfade_dur = float(transition_cfg.get("duration", 0.3))
        durations = [_segment_duration(s) for s in segments]

        xfade_chains: list[str] = []
        current_label = v_labels[0]
        offset = durations[0] - xfade_dur

        for i in range(1, len(v_labels)):
            next_label = v_labels[i]
            out_label = f"vx{i}"
            xfade_chains.append(
                f"[{current_label}][{next_label}]"
                f"xfade=transition={xfade_name}:duration={xfade_dur}:offset={max(0.0, offset)}"
                f"[{out_label}]"
            )
            current_label = out_label
            offset += durations[i] - xfade_dur

        all_chains = segment_chains + xfade_chains
        final_v_label = current_label
    else:
        v_concat = "".join(f"[{l}]" for l in v_labels)
        v_concat += f"concat=n={len(v_labels)}:v=1:a=0[vconcat]"
        all_chains = segment_chains + [v_concat]
        final_v_label = "vconcat"

    # Audio concat (no crossfade)
    a_concat = "".join(f"[{l}]" for l in a_labels)
    a_concat += f"concat=n={len(a_labels)}:v=0:a=1[aconcat]"
    all_chains.append(a_concat)

    return ";".join(all_chains), final_v_label, "aconcat"


def _build_text_overlay_chain(
    base_label: str, overlays: list[dict]
) -> tuple[str, str]:
    """Chain drawtext filters on top of a video stream.

    Returns:
        ``(graph_snippet, final_label)``.
    """
    chains: list[str] = []
    cur_label = base_label

    for i, overlay in enumerate(overlays):
        text = str(overlay.get("text", "")).replace("'", r"\'").replace(":", r"\:")
        x_pos = overlay.get("x", "center")
        y_pos = overlay.get("y", "upper_third")
        start_t = float(overlay.get("start", 0))
        end_t = float(overlay.get("end", 0))
        size = int(overlay.get("size", 40))
        color = overlay.get("color", "#FFFFFF")
        stroke = overlay.get("stroke", "#000000")
        font = overlay.get("font", "MontserratBold")

        if x_pos == "center":
            x_expr = "(w-text_w)/2"
        elif x_pos == "left":
            x_expr = "10"
        elif x_pos == "right":
            x_expr = "w-text_w-10"
        else:
            x_expr = str(x_pos)

        if y_pos == "center":
            y_expr = "(h-text_h)/2"
        elif y_pos == "upper_third":
            y_expr = "h*0.15"
        elif y_pos == "lower_safe_zone":
            y_expr = "h*0.82"
        else:
            y_expr = str(y_pos)

        next_label = f"vtext{i}"
        chain = (
            f"[{cur_label}]drawtext=text='{text}':x={x_expr}:y={y_expr}:"
            f"font={font}:fontsize={size}:fontcolor={color}:borderw=3:bordercolor={stroke}:"
            f"enable='between(t,{start_t},{end_t})'[{next_label}]"
        )
        chains.append(chain)
        cur_label = next_label

    return ";".join(chains), cur_label


def edl_to_ffmpeg_filter(edl: dict, video_path: Path, sound_path: Path) -> str:
    """Convert an EDL document into an FFmpeg ``-filter_complex`` string.

    The generated graph expects:
    - ``[0:v]`` / ``[0:a]`` — raw footage
    - ``[1:a]`` — trending sound / BGM

    Final output labels are ``[vout]`` and ``[aout]``.

    Args:
        edl: EDL document.
        video_path: Raw footage path (used for metadata checks only).
        sound_path: Sound file path (used for metadata checks only).

    Returns:
        A ``;``-separated filter graph.
    """
    timeline = [e for e in edl.get("edl", []) if e.get("action") != "cut"]
    transition_cfg = edl.get("transitions")

    # Handle empty timeline
    if not timeline:
        return (
            f"color=c=black:s={TIKTOK_WIDTH}x{TIKTOK_HEIGHT}:d=1[blackv];"
            f"[blackv]fps=30[vout];"
            f"aevalsrc=0:d=1[aout]"
        )

    # ------------------------------------------------------------------
    # Video + audio segments
    # ------------------------------------------------------------------
    chains, final_v_label, final_a_label = _build_video_chain(timeline, transition_cfg)

    # ------------------------------------------------------------------
    # Text overlays
    # ------------------------------------------------------------------
    if edl.get("text_overlays"):
        overlay_chains, final_v_label = _build_text_overlay_chain(
            final_v_label, edl["text_overlays"]
        )
        if overlay_chains:
            chains = chains + ";" + overlay_chains if chains else overlay_chains

    # ------------------------------------------------------------------
    # Captions burn-in
    # ------------------------------------------------------------------
    captions_cfg = edl.get("captions", {})
    if captions_cfg.get("burn_in") and "transcription" in edl:
        srt_path = Path(tempfile.gettempdir()) / "viralflow_captions.srt"
        generate_srt_captions(edl["transcription"], srt_path)

        font = captions_cfg.get("font", "MontserratBold")
        color = captions_cfg.get("color", "#FFFFFF")
        stroke = captions_cfg.get("stroke", "#000000")
        next_v = "vcap"
        cap_chain = (
            f"[{final_v_label}]subtitles={srt_path}:force_style='FontName={font},"
            f"FontSize=40,Outline=3,OutlineColour={stroke},PrimaryColour={color}'[{next_v}]"
        )
        chains = chains + ";" + cap_chain if chains else cap_chain
        final_v_label = next_v

    # ------------------------------------------------------------------
    # Scale / pad to exact TikTok resolution
    # ------------------------------------------------------------------
    scaled_v = "vscaled"
    scale_chain = (
        f"[{final_v_label}]scale={TIKTOK_WIDTH}:{TIKTOK_HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={TIKTOK_WIDTH}:{TIKTOK_HEIGHT}:(ow-iw)/2:(oh-ih)/2[{scaled_v}]"
    )
    chains = chains + ";" + scale_chain if chains else scale_chain
    final_v_label = scaled_v

    # ------------------------------------------------------------------
    # Audio: duck BGM with sidechaincompress if configured
    # ------------------------------------------------------------------
    audio_cfg = edl.get("audio", {})
    if audio_cfg.get("duck_during_speech") and sound_path.exists():
        total_dur = sum(_segment_duration(s) for s in timeline)
        bgm_label = "abgm"
        bgm_chain = f"[1:a]atrim=0:{total_dur},asetpts=PTS-STARTPTS[{bgm_label}]"

        ducked_label = "abgm_ducked"
        duck_chain = (
            f"[{bgm_label}][{final_a_label}]"
            f"sidechaincompress=threshold=0.01:ratio=4:attack=50:release=200[{ducked_label}]"
        )

        mixed_label = "amixed"
        mix_chain = (
            f"[{final_a_label}][{ducked_label}]"
            f"amix=inputs=2:duration=longest:normalize=0[{mixed_label}]"
        )

        final_a_label = mixed_label
        chains = chains + ";" + bgm_chain if chains else bgm_chain
        chains += ";" + duck_chain
        chains += ";" + mix_chain
    elif sound_path.exists():
        total_dur = sum(_segment_duration(s) for s in timeline)
        bgm_label = "abgm"
        bgm_chain = f"[1:a]atrim=0:{total_dur},asetpts=PTS-STARTPTS[{bgm_label}]"

        mixed_label = "amixed"
        mix_chain = (
            f"[{final_a_label}][{bgm_label}]"
            f"amix=inputs=2:duration=longest:normalize=0[{mixed_label}]"
        )
        final_a_label = mixed_label
        chains = chains + ";" + bgm_chain if chains else bgm_chain
        chains += ";" + mix_chain

    # ------------------------------------------------------------------
    # Loudness normalization
    # ------------------------------------------------------------------
    norm_label = "anorm"
    norm_chain = (
        f"[{final_a_label}]loudnorm=I=-14:TP=-1.5:LRA=11[{norm_label}]"
    )
    chains = chains + ";" + norm_chain if chains else norm_chain
    final_a_label = norm_label

    # ------------------------------------------------------------------
    # Final relabel to [vout] / [aout]
    # ------------------------------------------------------------------
    if final_v_label != "vout":
        chains += f";[{final_v_label}]copy[vout]"
    if final_a_label != "aout":
        chains += f";[{final_a_label}]acopy[aout]"

    return chains


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_with_ffmpeg(
    video_path: Path,
    sound_path: Path,
    filter_graph: str,
    output_path: Path,
    template: dict | None = None,
) -> Path:
    """Execute FFmpeg with the given filter graph and write ``output_path``.

    Args:
        video_path: Raw footage file.
        sound_path: Sound / BGM file.
        filter_graph: ``-filter_complex`` string (must end with ``[vout]`` and ``[aout]``).
        output_path: Destination ``.mp4``.
        template: Optional template dict with ``output`` encoding settings.

    Returns:
        The ``output_path`` on success.

    Raises:
        RuntimeError: If FFmpeg exits with a non-zero code.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cfg = template.get("output", {}) if template else {}
    crf = cfg.get("crf", 23)
    maxrate = cfg.get("maxrate", "4M")
    fps = cfg.get("fps", 30)

    cmd: list[str] = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-i",
        str(sound_path),
        "-filter_complex",
        filter_graph,
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        str(crf),
        "-maxrate",
        str(maxrate),
        "-bufsize",
        "8M",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-pix_fmt",
        "yuv420p",
        str(output_path),
    ]

    logger.info("Running FFmpeg: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        logger.error("FFmpeg stderr:\n%s", result.stderr)
        raise RuntimeError(
            f"FFmpeg failed (exit {result.returncode}). "
            f"Stderr tail: {result.stderr[-800:]}"
        )

    logger.info("Rendered %s", output_path)
    return output_path
