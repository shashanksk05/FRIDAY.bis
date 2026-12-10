import csv

from pypdf import PdfWriter

from friday.preprocess.intake import intake, match_uploads, read_seed, sha256

SEED = """upload_name,clean_name,category,doc_id,kind,amends,status,note
1417.pdf,IS-1417-2016.pdf,gold,std:IS-1417-2016,standard,,use,
aaaaaaaa-1786.pdf,IS-1786-2008.pdf,steel,std:IS-1786-2008,standard,,use,
bbbbbbbb-1786.pdf,,steel,,standard,,skip,older copy
"""


def _pdf(path, pages=1):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=100, height=100)
    with path.open("wb") as f:
        w.write(f)


def _setup(tmp_path):
    up = tmp_path / "uploads"
    up.mkdir()
    _pdf(up / "07da3219-1417.pdf", pages=2)
    _pdf(up / "aaaaaaaa-1786.pdf")
    _pdf(up / "bbbbbbbb-1786.pdf")
    _pdf(up / "cccccccc-stray.pdf")
    seed = tmp_path / "seed.csv"
    seed.write_text(SEED)
    return up, seed


def test_match_prefers_exact_then_prefix_stripped(tmp_path):
    up, seed = _setup(tmp_path)
    matches, missing, unknown = match_uploads(read_seed(seed), up)
    assert matches["1417.pdf"].name == "07da3219-1417.pdf"
    assert matches["aaaaaaaa-1786.pdf"].name == "aaaaaaaa-1786.pdf"
    assert missing == []
    assert unknown == ["cccccccc-stray.pdf"]


def test_intake_copies_and_writes_manifest(tmp_path):
    up, seed = _setup(tmp_path)
    raw = tmp_path / "raw"
    r = intake(up, raw_dir=raw, seed_csv=seed)
    assert (r.copied, r.unchanged, r.skipped) == (2, 0, ["bbbbbbbb-1786.pdf"])
    rows = list(csv.DictReader((raw / "manifest.csv").open()))
    assert [x["file"] for x in rows] == ["gold/IS-1417-2016.pdf", "steel/IS-1786-2008.pdf"]
    assert rows[0]["pages"] == "2"
    assert rows[0]["sha256"] == sha256(up / "07da3219-1417.pdf")

    again = intake(up, raw_dir=raw, seed_csv=seed)
    assert (again.copied, again.unchanged) == (0, 2)
