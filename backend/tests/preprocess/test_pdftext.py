import pytest

from friday.preprocess.pdftext import WatermarkError, clean_page, decode_hex_glyphs, grade, strip_watermark

FAKE_WM = (
    "Free Standard provided by BIS via BSB Edge Private Limited to Test User - \n"
    "Testville(test.user@example.com) 10.0.0.1."
)


def test_decode_hex_glyphs():
    text, n = decode_hex_glyphs("/G43/G65/G6D/G65/G6E/G74 OPC 53")
    assert text == "Cement OPC 53"
    assert n == 6


def test_strip_watermark_removes_name_email_and_ip():
    text, n = strip_watermark(f"Table 3 Fineness 225\n{FAKE_WM}\nNext line")
    assert n == 1
    assert "example.com" not in text and "10.0.0.1" not in text and "Test User" not in text
    assert "Fineness 225" in text and "Next line" in text


def test_strip_watermark_fallback_without_ip():
    text, n = strip_watermark("abc\nFree Standard provided by someone\n(x@example.com)\ndef")
    assert n == 1
    assert "example.com" not in text


def test_strip_watermark_fails_loudly_on_residue():
    with pytest.raises(WatermarkError):
        strip_watermark("downloaded via BSB Edge by someone")


def test_hex_encoded_watermark_is_stripped():
    encoded = "".join(f"/G{ord(c):02X}" for c in FAKE_WM)
    page = clean_page("Clause 7 Physical requirements apply here\n" + encoded, 1)
    assert page.watermarks_removed == 1
    assert "example.com" not in page.text


def test_grade():
    words = "The fineness of the cement shall be at least 225 square metres per kilogram. " * 2
    assert grade("", 0) == "empty"
    assert grade(words, 0) == "ok"
    assert grade(words, 5) == "decoded"
    assert grade("~#@ %^& *(! ~#@ %^& *(! ~#@ %^& *(! ~#@ %^& *(! ~#@ %^& *(! ~#@ %^& *(! ", 0) == "noisy"


def test_hindi_counts_as_words():
    assert grade("भारतीय मानक ब्यूरो द्वारा प्रकाशित भारत का राजपत्र असाधारण भाग खंड " * 2, 0) == "ok"
