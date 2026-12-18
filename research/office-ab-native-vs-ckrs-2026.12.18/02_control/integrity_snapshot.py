from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = Path(r"<WORKSPACE>")
PRODUCT = WORKSPACE / "product" / "CKRS-c01"
DATA_ROOT = Path(
    r"<AUTHORIZED_CORPUS_ROOT>"
)
USER_CODEX = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".codex"
CKRS_CACHES = [
    USER_CODEX / "plugins" / "cache" / "created-by-me-remote" / "ckrs" / "0.3.0",
    USER_CODEX / "plugins" / "cache" / "ckrs-local" / "ckrs" / "0.3.0",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_manifest(base: Path, exclude_parts: set[str] | None = None) -> dict:
    exclude_parts = exclude_parts or set()
    files = []
    if not base.exists():
        return {"path": str(base), "exists": False, "file_count": 0, "tree_sha256": None, "files": []}
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if any(part in rel.split("/") for part in exclude_parts):
            continue
        files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)})
    digest = hashlib.sha256(
        "\n".join(f"{x['sha256']}  {x['path']}" for x in files).encode("utf-8")
    ).hexdigest()
    return {"path": str(base), "exists": True, "file_count": len(files), "tree_sha256": digest, "files": files}


def git_info(repo: Path) -> dict:
    if not (repo / ".git").exists():
        return {"exists": False}
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return {
        "exists": True,
        "head": head.stdout.strip(),
        "head_exit": head.returncode,
        "status_exit": status.returncode,
        "status_porcelain": status.stdout,
        "clean": status.returncode == 0 and status.stdout.strip() == "",
    }


def snapshot() -> dict:
    corpus = tree_manifest(DATA_ROOT)
    # Protocol/control hashes are captured separately in FREEZE.json; snapshot key CKRS artifacts.
    protocol = tree_manifest(ROOT / "00_protocol")
    caches = [tree_manifest(p, exclude_parts={"__pycache__"}) for p in CKRS_CACHES]
    return {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": corpus,
        "protocol": protocol,
        "product_git": git_info(PRODUCT),
        "product_plugin_dist": tree_manifest(PRODUCT / "plugin-dist" / "ckrs", exclude_parts={"__pycache__"}),
        "ckrs_caches": caches,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, choices=["before", "after"])
    args = ap.parse_args()
    dst = ROOT / "02_control" / f"integrity_{args.label}.json"
    snap = snapshot()
    dst.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(dst),
                "corpus_files": snap["corpus"]["file_count"],
                "corpus_tree_sha256": snap["corpus"]["tree_sha256"],
                "product_head": snap["product_git"].get("head"),
                "product_clean": snap["product_git"].get("clean"),
                "plugin_dist_tree_sha256": snap["product_plugin_dist"]["tree_sha256"],
                "cache_digests": [c["tree_sha256"] for c in snap["ckrs_caches"]],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
