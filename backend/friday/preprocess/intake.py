"""Dataset steps 1–2: copy uploads into data/raw with clean names, then extract per-page text.

The mapping from upload to record lives in data/sources.seed.csv (tracked). Intake writes
data/raw/manifest.csv (tracked); the PDFs and extracted text stay git-ignored.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from friday.config.settings import REPO_ROOT
from friday.preprocess.pdftext import Page, read_pdf

SEED_CSV = REPO_ROOT / "data" / "sources.seed.csv"
RAW_DIR = REPO_ROOT / "data" / "raw"
MANIFEST_CSV = RAW_DIR / "manifest.csv"
EXTRACTED_DIR = REPO_ROOT / "data" / "extracted"

MANIFEST_FIELDS = (
    "file",
    "category",
    "doc_id",
    "kind",
    "amends",
    "status",
    "pages",
    "bytes",
    "sha256",
    "upload_name",
    "note",
)
_UPLOAD_PREFIX = re.compile(r"^[0-9a-f]{8}-")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_seed(path: Path = SEED_CSV) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def match_uploads(seed: list[dict[str, str]], upload_dir: Path) -> tuple[dict[str, Path], list[str], list[str]]:
    """Map each seed upload_name to a file. An exact name wins; otherwise the name without the
    8-hex upload prefix. Returns (matches, seed names with no file, files with no seed row)."""
    files = sorted(p for p in upload_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    exact = {p.name: p for p in files}
    stripped: dict[str, list[Path]] = {}
    for p in files:
        stripped.setdefault(_UPLOAD_PREFIX.sub("", p.name), []).append(p)

    matches: dict[str, Path] = {}
    for row in seed:
        name = row["upload_name"]
        if name in exact:
            matches[name] = exact[name]
        elif len(stripped.get(name, [])) == 1:
            matches[name] = stripped[name][0]
    missing = [r["upload_name"] for r in seed if r["upload_name"] not in matches]
    used = set(matches.values())
    unknown = [p.name for p in files if p not in used]
    return matches, missing, unknown


@dataclass
class IntakeReport:
    copied: int = 0
    unchanged: int = 0
    skipped: list[str] = field(default_factory=list)  # seed rows with no clean name (duplicates)
    missing: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)


def intake(upload_dir: Path, raw_dir: Path = RAW_DIR, seed_csv: Path = SEED_CSV) -> IntakeReport:
    from pypdf import PdfReader

    seed = read_seed(seed_csv)
    matches, missing, unknown = match_uploads(seed, upload_dir)
    report = IntakeReport(missing=missing, unknown=unknown)
    rows = []
    for row in seed:
        src = matches.get(row["upload_name"])
        if src is None:
            continue
        if not row["clean_name"]:
            report.skipped.append(row["upload_name"])
            continue
        dest = raw_dir / row["category"] / row["clean_name"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        digest = sha256(src)
        if dest.exists() and sha256(dest) == digest:
            report.unchanged += 1
        else:
            shutil.copy2(src, dest)
            report.copied += 1
        rows.append(
            {
                "file": dest.relative_to(raw_dir).as_posix(),
                "category": row["category"],
                "doc_id": row["doc_id"],
                "kind": row["kind"],
                "amends": row["amends"],
                "status": row["status"],
                "pages": len(PdfReader(dest).pages),
                "bytes": dest.stat().st_size,
                "sha256": digest,
                "upload_name": row["upload_name"],
                "note": row["note"],
            }
        )
    rows.sort(key=lambda r: r["file"])
    with (raw_dir / "manifest.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return report


def read_manifest(path: Path = MANIFEST_CSV) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def extract(
    raw_dir: Path = RAW_DIR, out_dir: Path = EXTRACTED_DIR, include_skipped: bool = False, only: str | None = None
) -> list[dict]:
    """Write <clean name>.jsonl (one page per line) and coverage.csv. Returns the coverage rows."""
    out_dir.mkdir(parents=True, exist_ok=True)
    coverage = []
    for row in read_manifest(raw_dir / "manifest.csv"):
        if row["status"] != "use" and not include_skipped:
            continue
        if only and only not in (row["doc_id"], row["file"]):
            continue
        pages: list[Page] = read_pdf(raw_dir / row["file"])
        out = out_dir / (Path(row["file"]).stem + ".jsonl")
        with out.open("w") as f:
            for p in pages:
                f.write(json.dumps({"doc_id": row["doc_id"], "file": row["file"], **p.to_dict()}, ensure_ascii=False))
                f.write("\n")
        q = Counter(p.quality for p in pages)
        coverage.append(
            {
                "file": row["file"],
                "doc_id": row["doc_id"],
                "pages": len(pages),
                "ok": q["ok"],
                "decoded": q["decoded"],
                "noisy": q["noisy"],
                "empty": q["empty"],
                "chars": sum(p.chars for p in pages),
                "watermarks_removed": sum(p.watermarks_removed for p in pages),
                "noisy_pages": " ".join(str(p.page) for p in pages if p.quality == "noisy"),
                "empty_pages": " ".join(str(p.page) for p in pages if p.quality == "empty"),
            }
        )
    if coverage and not only:
        with (out_dir / "coverage.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(coverage[0]))
            w.writeheader()
            w.writerows(coverage)
    return coverage
