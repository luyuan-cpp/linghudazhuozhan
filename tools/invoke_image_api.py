#!/usr/bin/env python3
"""Local ChatGPT image channel only. No API key fallback."""

from __future__ import annotations

import argparse
import re
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "gpt-image-2.6-sunburst"
QUALITY = "max"
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def is_valid_png(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 64:
        return False
    with path.open("rb") as f:
        return f.read(8) == PNG_SIG


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_codex_exe() -> str | None:
    found = shutil.which("codex")
    if found:
        return found
    if os.name == "nt":
        ps = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction SilentlyContinue | Select-Object -First 1).InstallLocation",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        loc = ps.stdout.strip()
        if loc:
            cand = Path(loc) / "app" / "resources" / "codex.exe"
            if cand.is_file():
                return str(cand)
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            bin_dir = Path(local_app) / "OpenAI" / "Codex" / "bin"
            if bin_dir.is_dir():
                exes = sorted(bin_dir.rglob("codex.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
                if exes:
                    return str(exes[0])
    found = shutil.which("codex")
    return found


def require_clip(path, size, background):
    """Inspect a fresh PNG without normalizing or rewriting any pixel."""
    from PIL import Image
    if path.is_symlink() or not path.is_file() or not is_valid_png(path):
        raise ValueError("missing or invalid PNG")
    with Image.open(path) as im:
        if im.format != "PNG" or size != f"{im.width}x{im.height}" or im.is_animated:
            raise ValueError("unexpected image size or format")
        im.verify()
    with Image.open(path) as im:
        im.load()
        if background == "transparent":
            if "A" not in im.getbands():
                raise ValueError("missing alpha channel")
            alpha = im.getchannel("A")
            if alpha.getextrema()[1] == 0 or any(
                alpha.getpixel((x,y)) for x in (0,im.width-1) for y in (0,im.height-1)
            ):
                raise ValueError("expected visible content and four transparent corners")
        elif background == "opaque" and im.convert("RGBA").getchannel("A").getextrema()[0] != 255:
            raise ValueError("background is not opaque")


def confirmed_event(stream):
    # A requested value echoed in agent text is not tool metadata.
    calls = []
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event,dict) or event.get("type") != "item.completed":
            continue
        item = event.get("item")
        if isinstance(item,dict) and item.get("type") in ("image_generation","image_generation_call"):
            calls.append(item)
    if len(calls) != 1:
        return False
    item = calls[0]
    return (item.get("status") == "completed" and item.get("model") == MODEL
            and item.get("quality") == QUALITY)


def generate(args, prompt):
    output = Path(args.output).resolve()
    references = [Path(p).resolve() for p in args.reference]
    receipt = Path(str(output) + ".generation.json")
    if output.suffix.lower() != ".png" or output.exists() or receipt.exists():
        raise ValueError("choose a new .png candidate filename")
    if not output.is_relative_to(ROOT) or any(not p.is_relative_to(ROOT) or not p.is_file() for p in references):
        raise ValueError("use repository files only")
    if not re.fullmatch("[1-9][0-9]{1,4}x[1-9][0-9]{1,4}", args.size):
        raise ValueError("expected WIDTHxHEIGHT")
    cli = resolve_codex_exe()
    if not cli:
        raise ValueError("missing local Codex CLI")
    env = {k:v for k,v in os.environ.items() if k.upper() not in {"OPENAI_API_KEY","CODEX_API_KEY"}}
    login = subprocess.run([cli, "login", "status"], capture_output=True, text=True, timeout=20, env=env)
    if login.returncode or "logged in using chatgpt" not in (login.stdout+" "+login.stderr).lower():
        raise ValueError("local ChatGPT session not confirmed")
    with tempfile.TemporaryDirectory(prefix="linghu-image-") as scratch:
        directory = Path(scratch)
        candidate = directory / "candidate.png"
        cmd = [cli, "exec", "--ephemeral", "--json", "--skip-git-repo-check", "--enable",
               "image_generation", "-s", "workspace-write", "-C", scratch]
        for i, ref in enumerate(references):
            copy = directory / f"reference-{i}{ref.suffix}"
            shutil.copyfile(ref, copy)
            cmd.extend(["-i", str(copy)])
        request = (f"Use image_generation once. Require {MODEL}, quality {QUALITY}, native size "
                   f"{args.size}, background {args.background}. Stop if unavailable. Save only "
                   "candidate.png in this temporary directory. No source edits, resizing, "
                   "other generators, or credential access.\n" + prompt)
        result = subprocess.run(cmd + ["-"], cwd=scratch, env=env, input=request, text=True,
                                capture_output=True, encoding="utf-8", errors="replace",timeout=args.timeout)
        if result.returncode or not confirmed_event(result.stdout):
            raise ValueError("no confirmed image tool event for requested model and quality")
        require_clip(candidate,args.size,args.background)
        meta = dict(ok=True, route="local_codex_cli", model=MODEL, quality=QUALITY,
                    size=args.size, background=args.background, used_openai_api_key=False,
                    references=[p.relative_to(ROOT).as_posix() for p in references],
                    output_path=output.relative_to(ROOT).as_posix(), sha256=sha256_file(candidate),
                    bytes=candidate.stat().st_size, created_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open("xb") as dest:
            try:
                with candidate.open("rb") as source:
                    shutil.copyfileobj(source,dest)
                with receipt.open("x", encoding="utf-8",newline="\n") as file:
                    file.write(json.dumps(meta, ensure_ascii=False,indent=2)+"\n")
            except Exception:
                dest.close()
                output.unlink(missing_ok=True)
                raise
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="")
    ap.add_argument("--prompt-file", default="")
    ap.add_argument("--output", required=True)
    ap.add_argument("--reference", action="append", default=[])
    ap.add_argument("--size", default="1536x1024")
    ap.add_argument("--background", default="transparent", choices=["auto","transparent","opaque"])
    ap.add_argument("--model", default=MODEL, choices=[MODEL])
    ap.add_argument("--quality", default=QUALITY, choices=[QUALITY])
    ap.add_argument("--force-codex", action="store_true", required=True)
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()
    try:
        prompt = args.prompt
        if not prompt and args.prompt_file:
            prompt = Path(args.prompt_file).read_text(encoding="utf-8-sig")
        if not prompt.strip():
            raise ValueError("missing prompt")
        meta = generate(args, prompt)
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        reason = str(exc) if isinstance(exc,ValueError) else type(exc).__name__
        print(json.dumps(dict(ok=False, fallback="manual_codex", reason=reason,
                             requested_model=MODEL, requested_quality=QUALITY), ensure_ascii=False))
        return 2
    print(json.dumps(meta,ensure_ascii=False,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
