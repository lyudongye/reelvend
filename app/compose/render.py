"""分镜编排 → 成片（FFmpeg 合成，对应文档 02）。

口播为主时间轴：每镜头时长由 TTS 音频时长决定（无 key 时按词速估算）。
画面：有图生视频 key 用真实片段为底，否则用品牌底色占位卡片。两者都叠字幕/水印/AI标识。
按 key 自动切换（providers/registry），无 key 全程可跑，编排逻辑不变。
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import textwrap

from app.providers.registry import get_tts_or_none, get_video_or_none

RATIOS = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}
NAVY = "0x0B3D6B"
ACCENT = "0x1F6FEB"

_FONT_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
]


def _font() -> str:
    for f in _FONT_CANDS:
        if os.path.exists(f):
            return f
    return _FONT_CANDS[0]


def est_duration(voiceover: str) -> float:
    words = max(1, len(voiceover.split()))
    return max(2.5, round(words / 2.6 + 0.6, 1))


def _txtfile(workdir: str, name: str, content: str) -> str:
    p = os.path.join(workdir, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    return p


def _draw(fontfile, textfile, size, color, x, y, extra=""):
    base = ("drawtext=fontfile=" + fontfile + ":textfile=" + textfile
            + ":fontsize=" + str(size) + ":fontcolor=" + color
            + ":x=" + x + ":y=" + y + ":line_spacing=10")
    return base + (":" + extra if extra else "")


def _overlay_filters(shot, h, workdir, idx, watermark):
    font = _font()
    big = shot.get("on_screen_text") or shot.get("voiceover", "")
    big = "\n".join(textwrap.wrap(big, 18)) or big
    cap = "\n".join(textwrap.wrap(shot.get("voiceover", ""), 34))
    tag = shot.get("section", "").upper()
    f_big = _txtfile(workdir, "big%d.txt" % idx, big)
    f_cap = _txtfile(workdir, "cap%d.txt" % idx, cap)
    f_tag = _txtfile(workdir, "tag%d.txt" % idx, tag)
    fs = [
        _draw(font, f_tag, int(h * 0.022), "white", "70", "70",
              "box=1:boxcolor=" + ACCENT + ":boxborderw=18"),
        _draw(font, f_big, int(h * 0.055), "white",
              "(w-text_w)/2", "(h-text_h)/2-" + str(int(h * 0.04))),
        _draw(font, f_cap, int(h * 0.026), "white@0.92", "(w-text_w)/2", "h*0.80"),
    ]
    if watermark:
        f_wm = _txtfile(workdir, "wm%d.txt" % idx, "Reelvend")
        f_ai = _txtfile(workdir, "ai%d.txt" % idx, "AI generated")
        fs.append(_draw(font, f_wm, int(h * 0.024), ACCENT, "w-text_w-50", "h-text_h-50"))
        fs.append(_draw(font, f_ai, int(h * 0.018), "white@0.65", "w-text_w-50", "60"))
    return fs


def _make_shot_clip(shot, w, h, workdir, idx, watermark, lang, images, tts, video) -> str:
    voiceover = shot.get("voiceover", "")

    # 音频：真实 TTS 或静音占位
    audio_path = None
    if tts is not None:
        a = tts.synthesize(voiceover, lang, os.environ.get("ELEVENLABS_VOICE_ID", ""))
        audio_path, dur = a.object_key, a.duration
    else:
        dur = est_duration(voiceover)

    overlay = ",".join(_overlay_filters(shot, h, workdir, idx, watermark))
    out = os.path.join(workdir, "clip%d.mp4" % idx)

    # 画面底：真实图生视频片段，或品牌底色占位
    bg_clip = None
    img_key = (images or {}).get(shot.get("image_index"))
    if video is not None and img_key:
        bg_clip = video.image_to_video(img_key, shot.get("motion_hint", ""), dur).object_key

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    if bg_clip:
        cmd += ["-stream_loop", "-1", "-i", bg_clip]
        vchain = ("scale=%d:%d:force_original_aspect_ratio=increase,"
                  "crop=%d:%d," % (w, h, w, h)) + overlay
    else:
        cmd += ["-f", "lavfi", "-i",
                "color=c=" + NAVY + ":s=" + str(w) + "x" + str(h) + ":d=" + str(dur) + ":r=30"]
        vchain = overlay
    if audio_path:
        cmd += ["-i", audio_path]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-t", str(dur), "-filter_complex", "[0:v]" + vchain + "[v]",
            "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out]
    subprocess.run(cmd, check=True)
    return out


def render(script: dict, out_path: str, ratio: str = "9:16",
           watermark: bool = True, images: dict | None = None) -> dict:
    """合成一条成片，返回元数据 dict。images: {image_index: 图URL}（真实图生视频用）。"""
    w, h = RATIOS[ratio]
    lang = script.get("language", "en")
    tts = get_tts_or_none()
    video = get_video_or_none()

    out_parent = os.path.dirname(out_path)
    if out_parent:
        os.makedirs(out_parent, exist_ok=True)
    workdir = tempfile.mkdtemp(prefix="reelvend_")

    clips, total = [], 0.0
    for i, shot in enumerate(script.get("shots", [])):
        clips.append(_make_shot_clip(shot, w, h, workdir, i, watermark, lang, images, tts, video))
        total += est_duration(shot.get("voiceover", ""))

    listfile = os.path.join(workdir, "list.txt")
    with open(listfile, "w") as f:
        for c in clips:
            f.write("file '" + c + "'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat",
                    "-safe", "0", "-i", listfile, "-c", "copy", out_path], check=True)

    return {"path": out_path, "ratio": ratio, "resolution": str(w) + "x" + str(h),
            "duration": round(total, 1), "shots": len(clips), "watermarked": watermark,
            "real_media": bool(tts or video)}
