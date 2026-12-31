#!/usr/bin/env python3
"""voice_bed.py — per-shot dialogue audio beds from pre-recorded character line files.

Component of the production-studio toolkit (separate from head blocking, ARK, QM).
See skills/production-studio/references/voice-audio-beds.md for the contract.

Pipeline (one master audio per character, with silences between lines, + a timecoded
transcript; one shot list with dialogue lines + shot lengths):

  1. slice   cut the master at transcript timecodes -> per-line clips + clips.json
  2. match   pair each shot's dialogue line with a clip (fuzzy >= 0.80) -> audio_plan.json
  3. render  build one shot-length WAV per shot, clip placed at its offset (silence computed)

Never bakes silence into clips; pacing changes are edits to the plan + one re-render.
Requires ffmpeg on PATH. Stdlib only otherwise.
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = shutil.which("ffmpeg")
SR = 48000


def die(msg):
    print("voice_bed: " + msg, file=sys.stderr)
    sys.exit(2)


def t2s(t):
    """Parse 00:04.120 / 00:04,120 / 4.12 / 01:02:03.4 into seconds (float)."""
    t = t.strip().replace(",", ".")
    parts = t.split(":")
    try:
        parts = [float(p) for p in parts]
    except ValueError:
        raise ValueError("bad timecode: %r" % t)
    s = 0.0
    for p in parts:
        s = s * 60 + p
    return s


# ---------------------------------------------------------------- transcripts
SRT_RE = re.compile(
    r"(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}|\d{1,2}:\d{2}[,.]\d{1,3}|\d+[.,]\d{1,3})\s*-->\s*"
    r"(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}|\d{1,2}:\d{2}[,.]\d{1,3}|\d+[.,]\d{1,3})"
)
BRACKET_RE = re.compile(
    r"^\[\s*([0-9:.]+)\s*(?:-->|→|->|-|to)\s*([0-9:.]+)\s*\]\s*(.*)$", re.I
)
CSV_RE = re.compile(r"^\s*([0-9:.]+)\s*[,\t;]\s*([0-9:.]+)\s*[,\t;]\s*(.+)$")


def parse_transcript(text):
    """Return [{start, end, text}] from SRT, [start -> end] "text", or csv-ish lines."""
    lines = []
    raw = text.splitlines()
    i = 0
    while i < len(raw):
        ln = raw[i].strip()
        if not ln:
            i += 1
            continue
        m = SRT_RE.search(ln)
        if m:  # SRT block: timecodes, then one or more text lines until blank
            st, en = t2s(m.group(1)), t2s(m.group(2))
            i += 1
            buf = []
            while i < len(raw) and raw[i].strip():
                buf.append(raw[i].strip())
                i += 1
            txt = " ".join(buf).strip()
            if txt:
                lines.append({"start": st, "end": en, "text": txt})
            continue
        m = BRACKET_RE.match(ln)
        if m:
            try:
                st, en = t2s(m.group(1)), t2s(m.group(2))
            except ValueError:
                i += 1
                continue
            txt = m.group(3).strip().strip('"').strip()
            lines.append({"start": st, "end": en, "text": txt})
            i += 1
            continue
        m = CSV_RE.match(ln)
        if m:
            try:
                st, en = t2s(m.group(1)), t2s(m.group(2))
            except ValueError:
                i += 1
                continue
            txt = m.group(3).strip().strip('"').strip()
            lines.append({"start": st, "end": en, "text": txt})
            i += 1
            continue
        i += 1
    if not lines:
        die("no timecoded lines found in transcript")
    return lines


def cmd_slice(a):
    if not FFMPEG:
        die("ffmpeg not found on PATH")
    audio = Path(a.audio)
    if not audio.is_file():
        die(f"audio not found: {audio}")
    lines = parse_transcript(Path(a.transcript).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clips = []
    for n, ln in enumerate(lines, 1):
        cid = f"c{n:03d}"
        f = out / f"{cid}.wav"
        st, en = ln["start"], ln["end"]
        if en <= st:
            die(f"non-positive line {cid} timecode")
        # cut on exact timecodes; tiny 15 ms fades to avoid clicks; no silence baked
        af = (
            f"atrim=start={st}:end={en},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.015,afade=t=out:st={max(en - st - 0.015, 0):.3f}:d=0.015"
        )
        r = subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", str(audio), "-af", af,
             "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(f)],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            die(f"ffmpeg slice failed for {cid}: {r.stderr.strip()[:300]}")
        clips.append({"id": cid, "file": str(f), "start_s": st, "end_s": en,
                      "dur_s": round(en - st, 3), "text": ln["text"]})
        print(f"{cid}  {st:7.3f}-{en:7.3f}  ({en-st:4.2f}s)  {ln['text']}")
    meta = {"audio": str(audio), "clips": clips}
    (out / "clips.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {len(clips)} clips + {out/'clips.json'}")


# -------------------------------------------------------------------- matching
def norm(s):
    s = re.sub(r"[^a-z0-9 ]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def best_match(line, clips, thresh):
    n = norm(line)
    scored = []
    for c in clips:
        scored.append((difflib.SequenceMatcher(None, n, norm(c["text"])).ratio(), c))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return None, 0.0
    r, c = scored[0]
    return (c, r) if r >= thresh else (None, r)


def resolve_ref(ref, clips, audio_path):
    """ref: 'chr-mother@00:04.120' or 'voice_chr-mother.wav@00:04.120' or a bare '00:04.120'.
    Exact lookup: clip with the same start time (±50 ms); if a file is named, its name must match."""
    filepart, _, timepart = ref.rpartition("@")
    try:
        t = t2s(timepart if filepart else ref)
    except ValueError:
        return None, "bad timecode in audio_ref %r" % ref
    for c in clips:
        if abs(c["start_s"] - t) <= 0.05:
            if filepart and filepart.lower() not in Path(audio_path or "").name.lower() \
                    and filepart.lower() not in str(c.get("file", "")).lower():
                # the ref's file doesn't match the master this clips.json came from
                return None, "audio_ref file %r does not match master %r" % (filepart, audio_path)
            return c, None
    return None, "no clip at %s (clips.json has %d clips)" % (timepart or ref, len(clips))


def _match_one(line, ref, offset_ms, clips, audio_path, thresh, used):
    """Resolve one dialogue line -> (entry, question-or-None)."""
    line = (line or "").strip()
    ref = (ref or "").strip()
    entry = {"offset_ms": int(offset_ms or 0)}
    if not line and not ref:
        entry.update({"line_id": None, "line": None, "clip": None})
        return entry, None
    if ref:  # exact: file + timecode wins over text matching
        c, err = resolve_ref(ref, clips, audio_path)
        if c is None:
            entry.update({"line_id": None, "line": line or None, "clip": None})
            return entry, f"audio_ref {ref!r} — {err}"
        used.add(c["id"])
        entry.update({"line_id": c["id"], "line": line or c.get("text"), "clip": c.get("file"),
                      "clip_dur_ms": int(round(c["dur_s"] * 1000)), "match": 1.0, "audio_ref": ref})
        return entry, None
    c, ratio = best_match(line, clips, thresh)
    if c is None:
        entry.update({"line_id": None, "line": line, "clip": None, "match": round(ratio, 2)})
        return entry, f"line {line!r} — NO clip (best {ratio:.2f})"
    used.add(c["id"])
    entry.update({"line_id": c["id"], "line": line, "clip": c.get("file"),
                  "clip_dur_ms": int(round(c["dur_s"] * 1000)), "match": round(ratio, 2)})
    return entry, None


def cmd_match(a):
    clips_meta = json.loads(Path(a.clips).read_text(encoding="utf-8"))
    clips = clips_meta["clips"] if isinstance(clips_meta, dict) else clips_meta
    audio_path = clips_meta.get("audio") if isinstance(clips_meta, dict) else None
    shots = json.loads(Path(a.shots).read_text(encoding="utf-8"))
    if isinstance(shots, dict):
        shots = shots.get("shots", [])
    plan, used, questions = [], set(), []
    for s in shots:
        base = {"shot": s["shot"],
                "shot_len_ms": int(s.get("shot_len_ms", s.get("len_ms", 0))),
                "offset_ms": int(s.get("offset_ms", 0) or 0)}
        sub = s.get("lines")
        if sub:  # multi-line shot: one plan entry carrying several clips at their own offsets
            entries = []
            for ln in sub:
                e, q = _match_one(ln.get("line") or "", ln.get("audio_ref") or ln.get("line_ref") or "",
                                  ln.get("offset_ms", 0), clips, audio_path, a.thresh, used)
                entries.append(e)
                if q:
                    questions.append(f"shot {s['shot']}: {q}")
            base["clips"] = entries
            first = entries[0] if entries else {}
            for k in ("line_id", "line", "clip", "clip_dur_ms", "match", "audio_ref"):
                if k in first:
                    base[k] = first[k]
            plan.append(base)
            continue
        line = (s.get("line") or "").strip()
        ref = (s.get("audio_ref") or s.get("line_ref") or "").strip()
        e, q = _match_one(line, ref, base["offset_ms"], clips, audio_path, a.thresh, used)
        base.update(e)
        if q:
            questions.append(f"shot {s['shot']}: {q}")
        plan.append(base)
    for c in clips:
        if c["id"] not in used:
            questions.append(f"clip {c['id']} ({c['text']!r}) — not used by any shot")
    out = {"shots": plan, "questions": questions}
    Path(a.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for p in plan:
        if p.get("clips"):
            print(f"{p['shot']:6}  len {p['shot_len_ms']:5}ms  " +
                  " + ".join(f"{e.get('line_id') or '-'}@{e.get('offset_ms', 0)}ms" for e in p["clips"]))
        else:
            print(f"{p['shot']:6}  len {p['shot_len_ms']:5}ms  off {p['offset_ms']:4}ms  "
                  f"{p.get('line_id') or '-':4}  {p.get('line') or '(no dialogue)'}")
    for q in questions:
        print("QUESTION:", q)
    print(f"\nwrote {a.out}")


# ---------------------------------------------------------------------- render
def cmd_render(a):
    if not FFMPEG:
        die("ffmpeg not found on PATH")
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in plan["shots"]:
        shot = p["shot"]
        total = int(p.get("shot_len_ms") or 0)
        if total <= 0:
            print(f"{shot}: skipped (shot_len_ms missing)")
            continue
        f = out / f"{shot}_bed.wav"
        entries = p.get("clips") or ([p] if p.get("clip") else [])
        entries = [e for e in entries if e.get("clip") and Path(e["clip"]).is_file()]
        if entries:
            cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-t", f"{total/1000.0:.3f}",
                   "-i", f"anullsrc=r={SR}:cl=stereo"]
            fc = [f"[0:a]aresample={SR},aformat=channel_layouts=stereo[s0]"]
            labels = ["[s0]"]
            for k, e in enumerate(entries, 1):
                cmd += ["-i", str(e["clip"])]
                off = max(int(e.get("offset_ms") or 0), 0)
                fc.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=stereo,"
                          f"adelay={off}|{off}[a{k}]")
                labels.append(f"[a{k}]")
            fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0[out]")
            cmd += ["-filter_complex", ";".join(fc), "-map", "[out]", "-t", f"{total/1000.0:.3f}",
                    "-c:a", "pcm_s16le", str(f)]
        else:
            cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi",
                   "-t", f"{total/1000.0:.3f}", "-i", f"anullsrc=r={SR}:cl=stereo",
                   "-c:a", "pcm_s16le", str(f)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            die(f"render failed for {shot}: {r.stderr.strip()[:300]}")
        ids = [e.get("line_id") or "none" for e in entries] or ["none"]
        print(f"{shot}: {f}  ({total/1000:.2f}s, line {','.join(ids)}, "
              f"offs {','.join(str(e.get('offset_ms', 0)) for e in entries) or '0'}ms)")


def cmd_parse_shots(a):
    """Jane-style text shot list -> shots_audio.json.

    One line per shot: '<timecode> action text [audioref FILE TIME] [offset 0.3]'
      e.g. '0:04 CU she snears, [audioref judy.wav 0:23] leaning forward.'
    Shot id: a.shot_prefix + 4-digit index unless the line starts with an id like 'sh0102'.
    Shot length = next line's timecode - this line's timecode (last line: a.default_len_ms).
    """
    tcv = r"(\d{1,2}:\d{2}(?:[.,]\d{1,3})?|\d+[.,]\d+)"
    head = re.compile(r"^\s*(?:(sh\d+)\s+)?(?:" + tcv + r")\s+(.*)$")
    refre = re.compile(r"\[\s*(?:audioref|aref)\s+([^\]@]+?)\s*@?\s*" + tcv + r"\s*\]", re.I)
    offre = re.compile(r"\[\s*offset\s+([0-9.]+)\s*\]", re.I)
    stillre = re.compile(r"\[\s*(?:refstill|still)\s+([^\]@]+?)\s*\]", re.I)
    quotere = re.compile(r'["\u201c]([^"\u201d]*)["\u201d]')
    items = []
    for raw in Path(a.shotlist).read_text(encoding="utf-8").splitlines():
        m = head.match(raw)
        if not m:
            continue
        sid, t, rest = m.group(1), t2s(m.group(2)), m.group(3)
        ref = offset = still = dialogue = None
        rm = refre.search(rest)
        if rm:
            ref = f"{rm.group(1).strip()}@{rm.group(2)}"
        om = offre.search(rest)
        if om:
            offset = int(round(float(om.group(1)) * 1000))
        sm = stillre.search(rest)
        if sm:
            still = sm.group(1).strip()
        qm = quotere.search(rest)
        if qm:
            dialogue = refre.sub("", qm.group(1)).strip() or None
            rest = rest[:qm.start()] + rest[qm.end():]
        action = offre.sub("", stillre.sub("", refre.sub("", rest))).strip()
        action = re.sub(r"\s{2,}", " ", action).strip()
        items.append({"shot": sid, "t": t, "rest": action, "audio_ref": ref,
                      "offset": offset, "still": still, "line": dialogue})
    out = []
    for i, it in enumerate(items):
        nxt = items[i + 1]["t"] if i + 1 < len(items) else None
        dur_ms = int(round((nxt - it["t"]) * 1000)) if nxt is not None else int(a.default_len_ms)
        shot = it["shot"] or f"{a.shot_prefix}{i + 1:04d}"
        e = {"shot": shot, "shot_len_ms": dur_ms, "action": it["rest"]}
        if it["audio_ref"]:
            e["audio_ref"] = it["audio_ref"]
        if it["offset"] is not None:
            e["offset_ms"] = it["offset"]
        if it["still"]:
            e["refstill"] = it["still"]
        if it["line"]:
            e["line"] = it["line"]
        out.append(e)
    Path(a.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for e in out:
        print(f"{e['shot']}  {e['shot_len_ms']:5}ms  "
              f"{e.get('audio_ref') or '-':22}  {e['action']}")
    print(f"\nwrote {a.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("slice", help="slice a master line file at transcript timecodes")
    p.add_argument("--audio", required=True)
    p.add_argument("--transcript", required=True,
                   help="SRT, '[mm:ss.mmm -> mm:ss.mmm] \"text\"' lines, or csv start,end,text")
    p.add_argument("--out", required=True, help="output dir for c001.wav… + clips.json")
    p.set_defaults(fn=cmd_slice)

    p = sub.add_parser("match", help="match shot dialogue lines to clips -> audio_plan.json")
    p.add_argument("--clips", required=True, help="clips.json from slice")
    p.add_argument("--shots", required=True,
                   help='JSON: [{"shot":"sh0101","shot_len_ms":4000,"line":"...","offset_ms":0}]')
    p.add_argument("--out", required=True, help="audio_plan.json path")
    p.add_argument("--thresh", type=float, default=0.80)
    p.set_defaults(fn=cmd_match)

    p = sub.add_parser("render", help="render one shot-length bed WAV per shot from the plan")
    p.add_argument("--plan", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("parse_shots", help="text shot list (timecode + action + [audioref file time]) -> shots_audio.json")
    p.add_argument("--shotlist", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--shot-prefix", default="sh")
    p.add_argument("--default-len-ms", type=int, default=4000, help="length for the last line (no next timecode)")
    p.set_defaults(fn=cmd_parse_shots)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
