#!/usr/bin/env python3
"""Cross-platform 2-tier AI image generator for 《灵葫大作战》 (AGENTS.md §2.6).

Tier 1: OpenAI Images API via $OPENAI_API_KEY (or DPAPI vault on Windows when invoked via Invoke-ImageApi.ps1).
Tier 2: Locally logged-in Codex CLI (`codex exec --enable image_generation`, gpt-image-2.6-sunburst / max).
Never silently downgrades model or quality; always writes `<output>.generation.json`.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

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


def try_openai_api(
    prompt: str,
    output: Path,
    refs: list[Path],
    size: str,
    background: str,
    model: str,
    quality: str,
) -> tuple[dict | None, list[dict]]:
    attempts: list[dict] = []
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None, attempts

    masked = f"{api_key[:8]}...{api_key[-4:]}" if len(api_key) > 12 else "***"
    try:
        if refs:
            uri = "https://api.openai.com/v1/images/edits"
            boundary = f"----LinghuBoundary{os.urandom(8).hex()}"
            parts: list[bytes] = []
            for k, v in [
                ("model", model),
                ("prompt", prompt),
                ("size", size),
                ("quality", quality),
                ("background", background),
                ("output_format", "png"),
            ]:
                parts.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
                )
            for ref in refs:
                mime = "image/png"
                if ref.suffix.lower() in (".jpg", ".jpeg"):
                    mime = "image/jpeg"
                elif ref.suffix.lower() == ".webp":
                    mime = "image/webp"
                parts.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; name=\"image[]\"; filename=\"{ref.name}\"\r\nContent-Type: {mime}\r\n\r\n".encode(
                        "utf-8"
                    )
                    + ref.read_bytes()
                    + b"\r\n"
                )
            parts.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(parts)
            content_type = f"multipart/form-data; boundary={boundary}"
        else:
            uri = "https://api.openai.com/v1/images/generations"
            body = json.dumps(
                {
                    "model": model,
                    "prompt": prompt,
                    "size": size,
                    "quality": quality,
                    "background": background,
                    "output_format": "png",
                }
            ).encode("utf-8")
            content_type = "application/json"

        req = urllib.request.Request(
            uri,
            data=body,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": content_type},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=240) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
        b64 = parsed["data"][0]["b64_json"]
        raw = base64.b64decode(b64)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(raw)
        meta = {
            "ok": True,
            "used_openai_api_key": True,
            "used_local_codex": False,
            "route": "openai_images_api",
            "endpoint": uri,
            "model_requested": model,
            "quality_requested": quality,
            "size_requested": size,
            "background_requested": background,
            "key_source": "env_OPENAI_API_KEY",
            "key_masked": masked,
            "references": [str(r) for r in refs],
            "output_path": str(output),
            "sha256": sha256_file(output),
            "bytes": len(raw),
            "created_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "usage": parsed.get("usage"),
        }
        Path(str(output) + ".generation.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return meta, attempts
    except urllib.error.HTTPError as e:
        snippet = e.read().decode("utf-8", "replace")[:300]
        attempts.append({"source": "env_OPENAI_API_KEY", "masked": masked, "http_status": e.code, "error": snippet})
    except Exception as e:
        attempts.append({"source": "env_OPENAI_API_KEY", "masked": masked, "http_status": 0, "error": str(e)})
    return None, attempts


def try_local_codex(
    prompt: str,
    output: Path,
    refs: list[Path],
    size: str,
    background: str,
    model: str,
    quality: str,
    timeout_sec: int,
    api_attempts: list[dict],
) -> tuple[dict | None, dict]:
    codex_exe = resolve_codex_exe()
    if not codex_exe:
        return None, {"ok": False, "reason": "codex_cli_not_installed"}

    st = subprocess.run([codex_exe, "login", "status"], capture_output=True, text=True, timeout=20)
    login_out = (st.stdout + "\n" + st.stderr).strip()
    if st.returncode != 0 or "Logged in" not in login_out:
        return None, {"ok": False, "reason": "codex_not_logged_in", "detail": login_out}

    output.parent.mkdir(parents=True, exist_ok=True)
    pre_mtime = output.stat().st_mtime if output.exists() else -1.0
    fd, last_msg_str = tempfile.mkstemp(prefix="codex-img-", suffix=".txt")
    os.close(fd)
    last_msg_path = Path(last_msg_str)
    try:
        ref_section = ""
        if refs:
            ref_section = (
                "Reference images have been attached to this prompt (and are also located at: "
                + ", ".join(str(r) for r in refs)
                + "). Preserve their Daoist Q-version hand-painted palette, linework, and IP characters faithfully."
            )
        codex_prompt = f"""You are running as an automated image-generation backend ONLY. Do NOT edit code, do NOT run git commands, and do NOT modify any file other than the target PNG output.
Task:
1. Call your built-in image generation tool (`image_generation`) using model `{model}` at highest quality (`quality: "{quality}"`), size `{size}`, background `{background}`, output format PNG.
2. Prompt to generate:
{prompt}
3. {ref_section}
4. Save or copy the final generated PNG image directly to this exact file path:
{output}
(Current working directory is {output.parent}, target filename is {output.name}.)
5. Verify the file exists at {output} as a valid non-empty PNG, then reply in one short line confirming the saved path and model/quality used.
"""
        cmd = [
            codex_exe,
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--enable",
            "image_generation",
            "-s",
            "workspace-write",
            "-C",
            str(output.parent),
            "-c",
            'approval_policy="never"',
            "-c",
            'model_reasoning_effort="low"',
            "-o",
            str(last_msg_path),
        ]
        added_dirs: set[str] = set()
        for ref in refs:
            cmd.extend(["-i", str(ref)])
            rdir = str(ref.parent)
            if rdir.lower() not in added_dirs:
                added_dirs.add(rdir.lower())
                cmd.extend(["--add-dir", rdir])
        cmd.append("-")

        res = subprocess.run(
            cmd,
            input=codex_prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        last_msg = last_msg_path.read_text(encoding="utf-8", errors="replace").strip() if last_msg_path.exists() else ""
        fresh = is_valid_png(output) and output.stat().st_mtime > pre_mtime
        if res.returncode == 0 and fresh:
            meta = {
                "ok": True,
                "used_openai_api_key": False,
                "used_local_codex": True,
                "route": "local_codex_cli",
                "codex_exe": codex_exe,
                "codex_login": login_out,
                "model_requested": model,
                "quality_requested": quality,
                "size_requested": size,
                "background_requested": background,
                "references": [str(r) for r in refs],
                "output_path": str(output),
                "sha256": sha256_file(output),
                "bytes": output.stat().st_size,
                "created_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "api_attempts": api_attempts,
                "codex_summary": last_msg[:400],
            }
            Path(str(output) + ".generation.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            return meta, {}
        detail = last_msg if last_msg else (res.stdout + "\n" + res.stderr)
        return None, {
            "ok": False,
            "codex_exe": codex_exe,
            "codex_login": login_out,
            "exit_code": res.returncode,
            "output_valid_png": fresh,
            "detail": detail[-800:],
        }
    finally:
        if last_msg_path.exists():
            last_msg_path.unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="")
    ap.add_argument("--prompt-file", default="")
    ap.add_argument("--output", required=True)
    ap.add_argument("--reference", action="append", default=[])
    ap.add_argument("--size", default="1536x1024")
    ap.add_argument("--background", default="transparent", choices=["auto", "transparent", "opaque"])
    ap.add_argument("--model", default="gpt-image-2.6-sunburst")
    ap.add_argument("--quality", default="max", choices=["max", "high", "medium", "low", "auto"])
    ap.add_argument("--force-codex", action="store_true")
    ap.add_argument("--timeout", type=int, default=360)
    args = ap.parse_args()

    prompt = args.prompt
    if not prompt and args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if not prompt:
        raise SystemExit("Either --prompt or --prompt-file is required")

    output = Path(args.output).resolve()
    refs = [Path(r).resolve() for r in args.reference]
    for r in refs:
        if not r.is_file():
            raise SystemExit(f"Reference image not found: {r}")

    api_attempts: list[dict] = []
    if not args.force_codex:
        meta, api_attempts = try_openai_api(prompt, output, refs, args.size, args.background, args.model, args.quality)
        if meta is not None:
            print(json.dumps(meta, ensure_ascii=False, indent=2))
            return 0

    meta, codex_err = try_local_codex(
        prompt, output, refs, args.size, args.background, args.model, args.quality, args.timeout, api_attempts
    )
    if meta is not None:
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 0

    print(
        json.dumps(
            {
                "ok": False,
                "used_openai_api_key": False,
                "used_local_codex": False,
                "fallback": "CODEX",
                "model": args.model,
                "quality": args.quality,
                "attempts": api_attempts,
                "codex_attempt": codex_err,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
