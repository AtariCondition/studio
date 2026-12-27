#!/usr/bin/env python3
"""Build the worked example project for Studio Production Method v1.

Usage: python3 build_example.py [--out <dir>] [--force]
Default output: <this script's dir>/example-project
Safety: refuses to replace an existing directory unless it carries the .spms-generated marker;
        --force overrides.

Honesty contract: every media file is produced locally by ffmpeg, the provenance says so
(provider "local-ffmpeg", mode "fixture"), and each derived stage genuinely consumes the pinned
input it claims:
  look (1080x1920 png) → first-frame (720x1280 png, scaled from look)
  voice (48 kHz 440 Hz tone wav, 2.0 s)
  motion (first-frame looped at 24 fps for 7.0 s + voice audio padded with apad) = 720x1280 H.264+AAC
  edit/master = REAL conform of motion: trim 0.5 s head + scale to 1080x1920 (144 f, 6.0 s)
  timeline = OTIO Timeline.1 with a Clip.1 on edit/master (range 0–144 f), external reference to it
  delivery master = byte-identical copy of edit/master, pinned via source[]; README has the
  folder-only checksum procedure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

MARKER = ".spms-generated"
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd)}\n{r.stderr[-800:]}")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wj(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n")


def mk_png(path: Path, w: int, h: int, color: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={color}:s={w}x{h}",
         "-frames:v", "1", "-update", "1", str(path)])


def mk_png_derived(src: Path, dst: Path, w: int, h: int, hue: int = 18, sat: float = 1.08) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src), "-vf",
         f"scale={w}:{h}:flags=lanczos,setsar=1,hue=h={hue}:s={sat}", "-frames:v", "1", "-update", "1", str(dst)])


def mk_tone_wav(path: Path, seconds: float, rate: int, freq: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"sine=frequency={freq}:duration={seconds}:sample_rate={rate}",
         "-ac", "1", "-c:a", "pcm_s16le", str(path)])


def mk_motion_from_still_and_audio(still: Path, wav: Path, dst: Path, w: int, h: int, fps: int, seconds: float) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    base = [FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(fps), "-i", str(still),
            "-i", str(wav),
            "-filter_complex",
            f"[0:v]scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[v];[1:a]apad[a]",
            "-map", "[v]", "-map", "[a]", "-t", str(seconds), "-r", str(fps),
            "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart"]
    run(base + ["-c:v", "libx264", str(dst)])


def mk_conform(src: Path, dst: Path, ss: float, seconds: float, w: int, h: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-y", "-loglevel", "error", "-ss", str(ss), "-i", str(src), "-t", str(seconds),
         "-vf", f"scale={w}:{h}:flags=lanczos,setsar=1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(dst)])


def probe(path: Path) -> dict:
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames,display_aspect_ratio,sample_aspect_ratio:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    info = json.loads(r.stdout) if r.returncode == 0 else {}
    st = (info.get("streams") or [{}])[0]
    dur = (info.get("format") or {}).get("duration")
    return {"width": int(st.get("width", 0)), "height": int(st.get("height", 0)),
            "r_frame_rate": st.get("r_frame_rate", ""), "nb_frames": int(st.get("nb_frames", 0) or 0),
            "dar": st.get("display_aspect_ratio", ""), "sar": st.get("sample_aspect_ratio", ""),
            "duration": float(dur) if dur else 0.0}


def build(root: Path, force: bool = False) -> None:
    if not FFMPEG or not FFPROBE:
        raise SystemExit("ffmpeg/ffprobe required")
    enc = subprocess.run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    if "libx264" not in enc:
        raise SystemExit("ffmpeg with the libx264 encoder is required for this fixture (H.264 only; no fallback)")
    if root.exists():
        if not (root / MARKER).is_file() and not force:
            raise SystemExit(f"refusing to replace {root}: no {MARKER} marker (not a generated example)")
        shutil.rmtree(root)
    root.mkdir(parents=True)
    (root / MARKER).write_text("generated by build_example.py — safe to delete/regenerate\n")

    verdicts: dict = {}

    def register(payload_sha: str, relpath: str, name: str, note: str = "") -> None:
        verdicts[payload_sha] = {"verdict": "approved", "path": relpath, "name": name, "note": note,
                                 "by": "director", "at": "2026-12-27T03:00:00Z", "keeper": relpath}

    # ---------------- project documents -----------------------------------
    wj(root / "project.json", {
        "schema_version": "1.0", "project_id": "example-project",
        "title": "Example Project — worked example for Studio Production Method v1",
        "format": {"frame_rate": "24/1", "master_width": 1080, "master_height": 1920,
                   "audio_sample_rate": 48000, "aspect": "9:16 portrait", "color_space": "sRGB"},
        "products": {"design": ["look-90s-skater"], "voice": ["dialogue-ava"], "visual": ["first-frame"],
                     "motion": ["picture"], "sound": ["dialogue-padded"], "edit": ["master"]},
        "model_families": {"fixture": ["libx264-aac-fixture", "fixture-tone"],
                           "minimax-h3": ["minimax-h3-fasth3-ia2v-turbo"]},
        "script_revision": "v001",
        "entries": {"breakdown": "breakdown.json", "editorial": "editorial/timeline.otio"},
        "created": "2026-12-27T03:00:00Z", "updated": "2026-12-27T03:00:00Z",
    })
    (root / "project.md").write_text(
        "# Example Project\n\nLogline: a skater girl on the hood of a 1997 coupe at sunset.\n"
        "Look: golden hour, 2000s mall-goth, product-commercial framing.\n"
        "Format: 9:16 portrait (square pixels), 24 fps, 48 kHz audio; master raster 1080x1920.\n\n"
        "NOTE: structural fixture. Every media file is synthetic ffmpeg output derived from its pinned\n"
        "inputs (look → first-frame → motion → master); no generative model was used and the provenance\n"
        "records provider local-ffmpeg / mode fixture accordingly.\n")

    sp = root / "writing/script/v001/script.md"
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text("# Script v001\n\n## S02 — On the hood\n\nAVA: Be careful of some fast speed.\n")

    # ---------------- asset + refs ------------------------------------------
    wj(root / "assets/chr-ava/asset.json", {
        "schema_version": "1.0", "asset_id": "chr-ava", "type": "chr", "display_name": "Ava",
        "description": "Blonde lead; the 90s-skater redesign is the current approved look.",
        "sheet": "asset.md", "labels": ["lead", "skater"], "rights": {"status": "owned"},
        "created": "2026-12-27T03:00:00Z",
    })
    (root / "assets/chr-ava/asset.md").write_text(
        "# Ava (chr-ava)\n\n90s skater redesign: pink anime crop tee, spiked belt, JNCO jeans, "
        "black patch hoodie, beanie. Voice binding: registries/cast.json.\n")

    look_ref = {"scope": "asset", "asset_id": "chr-ava", "step": "design", "product": "look-90s-skater", "version": "v001"}
    voice_ref = {"scope": "asset", "asset_id": "chr-ava", "step": "voice", "product": "dialogue-ava", "version": "v001"}
    ff_ref = {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "visual", "product": "first-frame", "version": "v001"}
    mot_ref = {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "motion", "product": "picture", "version": "v001"}
    edit_ref = {"scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "edit", "product": "master", "version": "v001"}

    # ---- look publish (1080x1920) --------------------------------------------
    look_run = root / "assets/chr-ava/work/design/r-a1b2c3d4"
    look_cand = look_run / "chr-ava_design_look-90s-skater_r-a1b2c3d4.png"
    mk_png(look_cand, 1080, 1920, "0xC9A07A")
    look_pub = root / "assets/chr-ava/publish/design/look-90s-skater/v001"
    look_pub.mkdir(parents=True, exist_ok=True)
    look_file = look_pub / "chr-ava_design_look-90s-skater_v001.png"
    shutil.copyfile(look_cand, look_file)
    look_sha = sha(look_file)
    register(look_sha, "assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001.png",
             look_file.name, "look approved (synthetic solid-colour fixture still)")
    look_timing = {"frame_rate": "24/1", "frames": 1, "rounding": "n/a (still)"}
    look_params = {"width": 1080, "height": 1920, "color": "0xC9A07A"}
    look_prompt = "fixture: solid-colour 1080x1920 look still (ffmpeg lavfi colour source, no model)"
    wj(look_run / "run.json", {
        "schema_version": "1.0", "run_id": "r-a1b2c3d4", "created": "2026-12-27T03:00:00Z",
        "scope": "asset", "asset_id": "chr-ava", "step": "design", "product": "look-90s-skater",
        "status": "completed", "provider": "local-ffmpeg", "model": "libx264-aac-fixture", "mode": "fixture",
        "recipe": {"id": "fixture-still", "version": "1"}, "prompt": look_prompt,
        "params": look_params, "timing": look_timing,
        "inputs": [],
        "outputs": [{"path": look_cand.name, "sha256": sha(look_cand), "bytes": look_cand.stat().st_size, "kind": "image"}],
        "cost_reported": 0.0, "notes": "synthetic fixture media",
    })
    wj(look_pub / "manifest.json", {
        "schema_version": "1.0", "project_id": "example-project", "scope": "asset", "asset_id": "chr-ava",
        "step": "design", "product": "look-90s-skater", "version": "v001",
        "created": "2026-12-27T03:05:00Z", "created_by": "hermes",
        "payloads": [{"path": look_file.name, "role": "primary", "sha256": look_sha,
                      "bytes": look_file.stat().st_size, "mime": "image/png",
                      "media": {"kind": "image", "width": 1080, "height": 1920}}],
        "dependencies": [],
        "provenance": {"script_revision": "v001", "run_id": "r-a1b2c3d4", "recipe": {"id": "fixture-still", "version": "1"},
                       "prompt": look_prompt, "params": look_params, "provider": "local-ffmpeg",
                       "model": "libx264-aac-fixture", "mode": "fixture", "timing": look_timing, "inputs": []},
        "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": look_sha,
                     "by": "director", "at": "2026-12-27T03:05:00Z"},
    })

    # ---- voice publish (2.0 s 440 Hz tone) ------------------------------------
    voice_run = root / "assets/chr-ava/work/voice/r-b2c3d4e5"
    voice_cand = voice_run / "chr-ava_voice_dialogue-ava_r-b2c3d4e5.wav"
    mk_tone_wav(voice_cand, 2.0, 48000, 440)
    voice_pub = root / "assets/chr-ava/publish/voice/dialogue-ava/v001"
    voice_pub.mkdir(parents=True, exist_ok=True)
    voice_file = voice_pub / "chr-ava_voice_dialogue-ava_v001.wav"
    shutil.copyfile(voice_cand, voice_file)
    voice_sha = sha(voice_file)
    register(voice_sha, "assets/chr-ava/publish/voice/dialogue-ava/v001/chr-ava_voice_dialogue-ava_v001.wav",
             voice_file.name, "voice take approved (synthetic 440 Hz tone — not TTS)")
    voice_timing = {"sample_rate": 48000, "duration_sec": 2.0, "rounding": "sample-exact (ffmpeg sine 2.0 s)"}
    voice_params = {"frequency_hz": 440, "duration_s": 2.0, "sample_rate": 48000}
    voice_prompt = "fixture: synthetic 440 Hz tone, 2.0 s, 48 kHz mono (stands in for the TTS line; no TTS was run)"
    wj(voice_run / "run.json", {
        "schema_version": "1.0", "run_id": "r-b2c3d4e5", "created": "2026-12-27T03:00:00Z",
        "scope": "asset", "asset_id": "chr-ava", "step": "voice", "product": "dialogue-ava",
        "status": "completed", "provider": "local-ffmpeg", "model": "fixture-tone", "mode": "fixture",
        "recipe": {"id": "fixture-tone", "version": "1"}, "prompt": voice_prompt,
        "params": voice_params, "timing": voice_timing,
        "inputs": [],
        "outputs": [{"path": voice_cand.name, "sha256": sha(voice_cand), "bytes": voice_cand.stat().st_size, "kind": "audio"}],
        "cost_reported": 0.0, "notes": "synthetic fixture tone, not TTS output",
    })
    wj(voice_pub / "manifest.json", {
        "schema_version": "1.0", "project_id": "example-project", "scope": "asset", "asset_id": "chr-ava",
        "step": "voice", "product": "dialogue-ava", "version": "v001",
        "created": "2026-12-27T03:05:00Z", "created_by": "hermes",
        "payloads": [{"path": voice_file.name, "role": "primary", "sha256": voice_sha,
                      "bytes": voice_file.stat().st_size, "mime": "audio/wav",
                      "media": {"kind": "audio", "sample_rate": 48000, "channels": 1, "duration_sec": 2.0}}],
        "dependencies": [],
        "provenance": {"script_revision": "v001", "run_id": "r-b2c3d4e5", "recipe": {"id": "fixture-tone", "version": "1"},
                       "prompt": voice_prompt, "params": voice_params,
                       "provider": "local-ffmpeg", "model": "fixture-tone", "mode": "fixture",
                       "timing": voice_timing, "inputs": []},
        "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": voice_sha,
                     "by": "director", "at": "2026-12-27T03:05:00Z"},
    })

    # ---- shot sh0020 -----------------------------------------------------------
    shot_dir = root / "sequences/sq010/shots/sh0020"

    # first-frame publish: DERIVED from the look png (720x1280, hue-shifted)
    ff_run = shot_dir / "work/visual/r-c3d4e5f6"
    ff_cand = ff_run / "sq010_sh0020_visual_first-frame_r-c3d4e5f6.png"
    mk_png_derived(look_file, ff_cand, 720, 1280, hue=18, sat=1.08)
    ff_pub = shot_dir / "publish/visual/first-frame/v001"
    ff_pub.mkdir(parents=True, exist_ok=True)
    ff_file = ff_pub / "sq010_sh0020_visual_first-frame_v001.png"
    shutil.copyfile(ff_cand, ff_file)
    ff_sha = sha(ff_file)
    register(ff_sha, "sequences/sq010/shots/sh0020/publish/visual/first-frame/v001/sq010_sh0020_visual_first-frame_v001.png",
             ff_file.name, "first frame approved (derived by ffmpeg from the approved look still)")
    ff_timing = {"frame_rate": "24/1", "frames": 1, "rounding": "n/a (still)"}
    ff_params = {"width": 720, "height": 1280, "hue": 18, "sat": 1.08, "consumes": "look v001 png"}
    ff_prompt = "fixture: 720x1280 first-frame still scaled+hue-shifted from the pinned look still (no model)"
    ff_inputs = [{"role": "look", "ref": look_ref, "payload_role": "primary", "slot_index": -1, "sha256": look_sha}]
    wj(ff_run / "run.json", {
        "schema_version": "1.0", "run_id": "r-c3d4e5f6", "created": "2026-12-27T03:10:00Z",
        "scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "visual", "product": "first-frame",
        "status": "completed", "provider": "local-ffmpeg", "model": "libx264-aac-fixture", "mode": "fixture",
        "recipe": {"id": "fixture-still", "version": "1"}, "prompt": ff_prompt,
        "params": ff_params,
        "timing": ff_timing, "inputs": ff_inputs,
        "outputs": [{"path": ff_cand.name, "sha256": sha(ff_cand), "bytes": ff_cand.stat().st_size, "kind": "image"}],
        "cost_reported": 0.0, "notes": "ffmpeg-derived from chr-ava/design/look-90s-skater v001",
    })
    wj(ff_pub / "manifest.json", {
        "schema_version": "1.0", "project_id": "example-project", "scope": "shot", "sequence_id": "sq010",
        "shot_id": "sh0020", "step": "visual", "product": "first-frame", "version": "v001",
        "created": "2026-12-27T03:12:00Z", "created_by": "hermes",
        "payloads": [{"path": ff_file.name, "role": "primary", "sha256": ff_sha, "bytes": ff_file.stat().st_size,
                      "mime": "image/png", "media": {"kind": "image", "width": 720, "height": 1280}}],
        "dependencies": [{"ref": look_ref, "payload_role": "primary", "sha256": look_sha}],
        "provenance": {"script_revision": "v001", "run_id": "r-c3d4e5f6", "recipe": {"id": "fixture-still", "version": "1"},
                       "prompt": ff_prompt, "params": ff_params,
                       "provider": "local-ffmpeg", "model": "libx264-aac-fixture", "mode": "fixture",
                       "timing": ff_timing, "inputs": ff_inputs},
        "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": ff_sha,
                     "by": "director", "at": "2026-12-27T03:12:00Z"},
    })

    # motion publish: first-frame png looped at 24 fps for 7.0 s + voice wav padded to 7.0 s
    mot_run = shot_dir / "work/motion/r-d4e5f6a7"
    mot_cand = mot_run / "sq010_sh0020_motion_picture_r-d4e5f6a7.mp4"
    mk_motion_from_still_and_audio(ff_file, voice_file, mot_cand, 720, 1280, 24, 7.0)
    pr = probe(mot_cand)
    mot_pub = shot_dir / "publish/motion/picture/v001"
    mot_pub.mkdir(parents=True, exist_ok=True)
    mot_file = mot_pub / "sq010_sh0020_motion_picture_v001.mp4"
    shutil.copyfile(mot_cand, mot_file)
    mot_sha = sha(mot_file)
    register(mot_sha, "sequences/sq010/shots/sh0020/publish/motion/picture/v001/sq010_sh0020_motion_picture_v001.mp4",
             mot_file.name, "draft clip approved (ffmpeg fixture: still loop + padded tone)")
    mot_prompt = ("fixture: 7.0 s 720x1280 24 fps H.264 clip = pinned first-frame still looped at 24 fps "
                  "+ pinned voice tone padded to 7 s with apad (no model render)")
    mot_params = {"width": 720, "height": 1280, "fps": 24, "duration_s": 7.0,
                  "video": "loop first_frame png", "audio": "voice wav + apad to 7.0 s"}
    mot_timing = {"frame_rate": "24/1", "frames": pr["nb_frames"], "duration_sec": round(pr["duration"], 3),
                  "audio_offset_sec": 0.0, "sample_rate": 48000,
                  "rounding": "ffmpeg -t 7.0 -r 24 → frames = round(7.0*24); audio padded to clip length"}
    mot_inputs = [
        {"role": "first_frame", "ref": ff_ref, "payload_role": "primary", "slot_index": -1, "sha256": ff_sha},
        {"role": "dialogue_audio", "ref": voice_ref, "payload_role": "primary", "slot_index": -1, "sha256": voice_sha},
    ]
    wj(mot_run / "run.json", {
        "schema_version": "1.0", "run_id": "r-d4e5f6a7", "created": "2026-12-27T03:20:00Z",
        "scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "motion", "product": "picture",
        "status": "completed", "provider": "local-ffmpeg", "model": "libx264-aac-fixture", "mode": "fixture",
        "recipe": {"id": "fixture-clip", "version": "1"}, "prompt": mot_prompt,
        "params": mot_params, "seed": None, "timing": mot_timing, "inputs": mot_inputs,
        "outputs": [{"path": mot_cand.name, "sha256": sha(mot_cand), "bytes": mot_cand.stat().st_size, "kind": "video"}],
        "cost_reported": 0.0,
        "notes": "ffmpeg-derived from first-frame v001 + voice v001; no generative model, no provider job",
    })
    draft_pair = {"still_sha256": ff_sha, "audio_sha256": voice_sha, "model": "libx264-aac-fixture", "family": "fixture"}
    wj(mot_pub / "manifest.json", {
        "schema_version": "1.0", "project_id": "example-project", "scope": "shot", "sequence_id": "sq010",
        "shot_id": "sh0020", "step": "motion", "product": "picture", "version": "v001",
        "created": "2026-12-27T03:22:00Z", "created_by": "hermes",
        "payloads": [{"path": mot_file.name, "role": "primary", "sha256": mot_sha, "bytes": mot_file.stat().st_size,
                      "mime": "video/mp4", "media": {"kind": "video", "width": pr["width"], "height": pr["height"],
                                                     "frames": pr["nb_frames"], "fps": "24/1",
                                                     "duration_sec": round(pr["duration"], 3)}}],
        "dependencies": [{"ref": ff_ref, "payload_role": "primary", "sha256": ff_sha},
                         {"ref": voice_ref, "payload_role": "primary", "sha256": voice_sha}],
        "provenance": {"script_revision": "v001", "run_id": "r-d4e5f6a7", "recipe": {"id": "fixture-clip", "version": "1"},
                       "prompt": mot_prompt, "params": mot_params, "provider": "local-ffmpeg",
                       "model": "libx264-aac-fixture", "mode": "fixture", "timing": mot_timing,
                       "inputs": mot_inputs, "draft_pair": draft_pair},
        "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": mot_sha,
                     "by": "director", "at": "2026-12-27T03:22:00Z"},
    })

    # edit/master publish: REAL conform transform of motion v001, recorded as a fixture run
    edit_run = shot_dir / "work/edit/r-e5f6a7b8"
    edit_cand = edit_run / "sq010_sh0020_edit_master_r-e5f6a7b8.mp4"
    mk_conform(mot_file, edit_cand, ss=0.5, seconds=6.0, w=1080, h=1920)
    epr = probe(edit_cand)
    edit_pub = shot_dir / "publish/edit/master/v001"
    edit_pub.mkdir(parents=True, exist_ok=True)
    edit_file = edit_pub / "sq010_sh0020_edit_master_v001.mp4"
    shutil.copyfile(edit_cand, edit_file)
    edit_sha = sha(edit_file)
    register(edit_sha, "sequences/sq010/shots/sh0020/publish/edit/master/v001/sq010_sh0020_edit_master_v001.mp4",
             edit_file.name, "cut master approved (conform of motion v001: trim 0.5 s, scale to 1080x1920)")
    edit_op = "ffmpeg -ss 0.5 -t 6.0 -vf scale=1080:1920:flags=lanczos,setsar=1 (trim 0.5 s head, scale 720x1280→1080x1920)"
    edit_params = {"ss": 0.5, "seconds": 6.0, "width": 1080, "height": 1920, "scale_from": "720x1280",
                   "filter": "scale=1080:1920:flags=lanczos,setsar=1", "codec_v": "libx264", "codec_a": "aac"}
    edit_prompt = "fixture conform: trim 0.5 s head + scale 720x1280→1080x1920 square pixels (ffmpeg)"
    edit_timing = {"frame_rate": "24/1", "frames": epr["nb_frames"], "duration_sec": round(epr["duration"], 3),
                   "audio_offset_sec": 0.0, "sample_rate": 48000,
                   "rounding": "-ss 0.5 -t 6.0 at 24 fps → round(6.0*24) frames"}
    edit_inputs = [{"role": "clip", "ref": mot_ref, "payload_role": "primary", "slot_index": -1, "sha256": mot_sha}]
    wj(edit_run / "run.json", {
        "schema_version": "1.0", "run_id": "r-e5f6a7b8", "created": "2026-12-27T03:30:00Z",
        "scope": "shot", "sequence_id": "sq010", "shot_id": "sh0020", "step": "edit", "product": "master",
        "status": "completed", "provider": "local-ffmpeg", "model": "libx264-aac-fixture", "mode": "fixture",
        "recipe": {"id": "fixture-conform", "version": "1"}, "prompt": edit_prompt,
        "params": edit_params, "timing": edit_timing, "inputs": edit_inputs,
        "outputs": [{"path": edit_cand.name, "sha256": sha(edit_cand), "bytes": edit_cand.stat().st_size, "kind": "video"}],
        "cost_reported": 0.0, "notes": "ffmpeg conform of motion v001: " + edit_op,
    })
    wj(edit_pub / "manifest.json", {
        "schema_version": "1.0", "project_id": "example-project", "scope": "shot", "sequence_id": "sq010",
        "shot_id": "sh0020", "step": "edit", "product": "master", "version": "v001",
        "created": "2026-12-27T03:30:00Z", "created_by": "hermes",
        "payloads": [{"path": edit_file.name, "role": "primary", "sha256": edit_sha, "bytes": edit_file.stat().st_size,
                      "mime": "video/mp4", "media": {"kind": "video", "width": epr["width"], "height": epr["height"],
                                                     "frames": epr["nb_frames"], "fps": "24/1",
                                                     "duration_sec": round(epr["duration"], 3)}}],
        "dependencies": [{"ref": mot_ref, "payload_role": "primary", "sha256": mot_sha}],
        "provenance": {"script_revision": "v001", "run_id": "r-e5f6a7b8", "recipe": {"id": "fixture-conform", "version": "1"},
                       "prompt": edit_prompt, "params": edit_params, "provider": "local-ffmpeg",
                       "model": "libx264-aac-fixture", "mode": "fixture", "timing": edit_timing,
                       "inputs": edit_inputs},
        "approval": {"status": "approved", "registry": "registries/verdicts.json", "primary_sha256": edit_sha,
                     "by": "director", "at": "2026-12-27T03:30:00Z"},
    })

    wj(shot_dir / "shot.json", {
        "schema_version": "1.0", "shot_id": "sh0020", "sequence_id": "sq010",
        "title": "Ava on the coupe hood — drag, exhale, hood slap, line, wink",
        "scene_refs": ["sc010"], "beats": [{"scene_id": "sc010", "beat_id": "bt011"}], "editorial_order": 10,
        "brief": "Evening product-commercial look: skater girl on the hood of a dark grey 1997 coupe; low camera, horizon mid-frame, slow push-in; drag on cigarette, exhale, palm slap on the hood, the line, a wink before the cut. (Fixture content: synthetic ffmpeg-derived media.)",
        "planned_length_frames": 168,
        "inputs": [
            {"role": "first_frame", "ref": ff_ref, "payload_role": "primary", "sha256": ff_sha},
            {"role": "look", "ref": look_ref, "payload_role": "primary", "sha256": look_sha},
            {"role": "dialogue_audio", "ref": voice_ref, "payload_role": "primary", "sha256": voice_sha},
        ],
        "tasks": [{"step": "visual", "status": "approved"}, {"step": "motion", "status": "approved"},
                  {"step": "edit", "status": "approved"}],
        "acceptance_checks": ["lip sync stops with the line", "hood slap lands on the hood (not a clap)",
                              "wink on the last beat", "no post-line mouth movement"],
        "created": "2026-12-27T03:10:00Z",
    })

    # ---------------- timeline: the cut of record = the delivered edit/master ----
    edit_rel = "sequences/sq010/shots/sh0020/publish/edit/master/v001/sq010_sh0020_edit_master_v001.mp4"
    otio = {
        "OTIO_SCHEMA": "Timeline.1", "name": "example-project cut v001",
        "metadata": {"spms": {"project_id": "example-project"}},
        "tracks": {"OTIO_SCHEMA": "Stack.1", "children": [
            {"OTIO_SCHEMA": "Track.1", "kind": "Video", "name": "V1", "children": [
                {"OTIO_SCHEMA": "Clip.1", "name": "sq010_sh0020_edit_master_v001",
                 "metadata": {"spms": {"ref": edit_ref, "payload_role": "primary", "sha256": edit_sha}},
                 "media_reference": {"OTIO_SCHEMA": "ExternalReference.1", "target_url": edit_rel,
                                     "available_range": {"OTIO_SCHEMA": "TimeRange.1",
                                                         "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": 24, "value": 0},
                                                         "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": 24, "value": epr["nb_frames"]}}},
                 "source_range": {"OTIO_SCHEMA": "TimeRange.1",
                                  "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": 24, "value": 0},
                                  "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": 24, "value": epr["nb_frames"]}}}
            ]}
        ]},
    }
    wj(root / "editorial/timeline.otio", otio)

    # ---------------- breakdown ---------------------------------------------
    wj(root / "breakdown.json", {
        "schema_version": "1.0", "project_id": "example-project", "script_revision": "v001",
        "scenes": [{
            "scene_id": "sc010", "title": "S02 — On the hood", "order": 1,
            "synopsis": "Ava sits on the hood of her coupe at sunset, takes a drag, slaps the hood and delivers her line.",
            "cues": [{"cue_id": "cu001", "speaker": "chr-ava", "text": "Be careful of some fast speed.",
                      "beat_id": "bt011", "script_ref": "S02.L5"}],
            "requirements": {"cast": ["chr-ava"], "props": [], "locations": [],
                             "departments": [{"step": "visual", "note": "first-frame still"},
                                             {"step": "motion", "note": "lip-sync clip 7 s"},
                                             {"step": "sound", "note": "padded dialogue bed"}]},
            "beats": [{"beat_id": "bt010", "note": "drag + exhale"}, {"beat_id": "bt011", "note": "the line"},
                      {"beat_id": "bt012", "note": "wink"}],
            "shots": [{"sequence_id": "sq010", "shot_id": "sh0020"}],
        }],
    })

    # ---------------- registries ----------------------------------------------
    wj(root / "registries/verdicts.json", {"schema_version": "1.0", "entries": verdicts})
    wj(root / "registries/cast.json", {
        "schema_version": "1.0",
        "characters": {
            "chr-ava": {
                "display_name": "Ava", "description": "Ava — 90s skater look",
                "stills": [{"ref": look_ref, "payload_role": "primary", "sha256": look_sha}],
                "voice": {"provider": "local-ffmpeg", "voice_id": "fixture-tone",
                          "note": "fixture uses a synthetic 440 Hz tone in place of TTS"},
                "audio": [{"ref": voice_ref, "payload_role": "primary", "sha256": voice_sha}],
            }
        },
    })
    pair_key = f"{ff_sha}:{voice_sha}"
    wj(root / "registries/drafts.json", {
        "schema_version": "1.0",
        "entries": {
            pair_key: {"still_sha256": ff_sha, "audio_sha256": voice_sha,
                       "model": "libx264-aac-fixture", "family": "fixture", "quality": "draft",
                       "ref": {"ref": mot_ref, "payload_role": "primary", "sha256": mot_sha},
                       "recorded_at": "2026-12-27T03:21:00Z"}
        },
    })

    # ---------------- delivery package -----------------------------------------
    deliv = root / "deliverables/pilot/v001"
    deliv.mkdir(parents=True, exist_ok=True)
    master = deliv / "example-project_pilot_master_v001.mp4"
    shutil.copyfile(edit_file, master)
    master_sha = sha(master)
    assert master_sha == edit_sha  # byte-for-byte copy of edit/master v001
    readme = deliv / "README.md"
    readme.write_text(
        "# Pilot delivery — example-project v001\n\n"
        "Frozen from sq010/sh0020 edit/master v001 (1080x1920 square pixels, 24 fps, "
        f"{epr['nb_frames']} frames, {epr['duration']:.3f} s). The master is a byte-identical copy.\n"
        "NOTE: structural fixture — all media is synthetic ffmpeg output derived from pinned inputs;\n"
        "no generative model was used.\n\n"
        "## Folder-only verification (needs ONLY this folder)\n\n"
        "    python3 - <<'EOF'\n"
        "    import json, hashlib, pathlib\n"
        "    d = json.load(open('delivery.json'))\n"
        "    for c in d['contents']:\n"
        "        p = pathlib.Path(c['path'])\n"
        "        h = hashlib.sha256(p.read_bytes()).hexdigest()\n"
        "        print('OK  ' if h == c['sha256'] and p.stat().st_size == c['bytes'] else 'FAIL', c['path'])\n"
        "    EOF\n\n"
        "The studio's own recipient checker (verify_delivery.py, not shipped in this package) does the\n"
        "same plus an inventory check; the studio validator (`validate.py <project> --level L2`) does\n"
        "the full source/conform verification against the project.\n")
    readme_sha = sha(readme)
    wj(deliv / "delivery.json", {
        "schema_version": "1.0", "package_id": "pilot", "version": "v001", "project_id": "example-project",
        "frozen_at": "2026-12-27T03:40:00Z", "contract_ref": "EXAMPLE-001",
        "contents": [
            {"path": master.name, "role": "master", "sha256": master_sha, "bytes": master.stat().st_size,
             "mime": "video/mp4",
             "description": "delivered cut: byte-identical copy of sq010/sh0020 edit/master v001",
             "source": [{"ref": edit_ref, "payload_role": "primary", "sha256": edit_sha, "operation": "copy"}]},
            {"path": "README.md", "role": "readme", "sha256": readme_sha, "bytes": readme.stat().st_size,
             "mime": "text/markdown"},
        ],
        "source_refs": [{"ref": edit_ref, "payload_role": "primary", "sha256": edit_sha},
                        {"ref": mot_ref, "payload_role": "primary", "sha256": mot_sha}],
        "excludes": ["internal prompts (kept in manifests, not delivered)", "rejected media", "operator paths"],
    })
    print(f"example built at {root} (master {epr['width']}x{epr['height']} dar={epr['dar']} "
          f"{epr['nb_frames']}f {epr['duration']:.3f}s; motion {pr['width']}x{pr['height']} dar={pr['dar']} "
          f"{pr['nb_frames']}f {pr['duration']:.3f}s)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "example-project"))
    ap.add_argument("--force", action="store_true", help="allow replacing a directory without the generated marker")
    args = ap.parse_args()
    build(Path(args.out).resolve(), force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
