"""Snapshot the atomic lobby state, or recover it with the lobby stopped."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time


def validate(data):
    state = json.loads(data)
    if not isinstance(state, dict):
        raise ValueError("invalid state root")
    for key in ("users", "processed_receipts", "settled_rooms"):
        if key not in state or (state[key] is not None and not isinstance(state[key], list)):
            raise ValueError("missing or invalid " + key)
    users = [user["user_id"] for user in state["users"] or []]
    if not all(isinstance(uid, str) and uid for uid in users) or len(users) != len(set(users)):
        raise ValueError("invalid user IDs")


def atomic_write(dest, data):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            temp.replace(dest)
        finally:
            f.close()
            temp.unlink(missing_ok=True)


def snapshot(state, folder):
    data = state.read_bytes()
    validate(data)
    digest = hashlib.sha256(data).hexdigest()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"{stamp}.{digest}.json.gz"
    atomic_write(path, gzip.compress(data, mtime=0))
    return path


def restore(source, state, folder):
    data = gzip.decompress(source.read_bytes())
    if not source.name.endswith("." + hashlib.sha256(data).hexdigest() + ".json.gz"):
        raise ValueError("snapshot digest mismatch")
    validate(data)
    if state.exists():
        # Keep even a corrupted current file for later investigation.
        atomic_write(folder / f"before-restore-{time.time_ns()}.saved", state.read_bytes())
    atomic_write(state, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("state", type=Path)
    parser.add_argument("folder", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--restore", type=Path)
    action.add_argument("--interval", type=int)
    args = parser.parse_args()
    if args.restore:
        restore(args.restore, args.state, args.folder)
        print("RESTORE_OK")
    elif args.interval is not None:
        if args.interval < 60:
            parser.error("interval must be at least 60 seconds")
        while True:
            if args.state.exists():
                print(snapshot(args.state, args.folder).name, flush=True)
            time.sleep(args.interval)
    else:
        print(snapshot(args.state, args.folder))
