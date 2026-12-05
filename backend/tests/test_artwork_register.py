"""The artwork register script, on synthetic images. No artwork from public/ is read here."""
import importlib.util
import struct
import zlib
from pathlib import Path

spec = importlib.util.spec_from_file_location("artwork_register", Path(__file__).resolve().parents[2] / "scripts/artwork_register.py")
register = importlib.util.module_from_spec(spec)
spec.loader.exec_module(register)


def text(value):
    data = value.encode()
    return (bytes([0x60 + len(data)]) if len(data) < 24 else bytes([0x78, len(data)])) + data


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def png(width=3, height=2, credentials=b""):
    parts = [chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))]
    if credentials:
        parts.append(chunk(b"caBX", credentials))
    return b"\x89PNG\r\n\x1a\n" + b"".join(parts) + chunk(b"IEND", b"")


# A synthetic manifest with the fields the script reads, CBOR-encoded as C2PA writes them.
MANIFEST = (b"jumb" + text("action") + text("c2pa.created") + text("when") + b"\xc0" + text("2026-01-02T03:04:05Z")
            + text("softwareAgent") + b"\xa2" + text("name") + text("Example Painter") + text("version") + text("2")
            + text("digitalSourceType") + text("http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia")
            + text("claim_generator_info") + b"\xa1" + text("name") + text("Example Media Service")
            + b"\x55\x04\x0a\x0c\x0bExample CA1" + b"\x55\x04\x0a\x13\x0cExample Corp")


def test_content_credentials_are_read_from_a_png():
    entry = register.describe(Path("a.png"), png(credentials=MANIFEST))
    assert (entry["width"], entry["height"]) == (3, 2)
    assert entry["content_credentials"] == dict(
        created="2026-01-02T03:04:05Z", software_agent="Example Painter 2",
        digital_source_type="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia",
        claim_generator="Example Media Service", certificate_organisations=["Example CA1", "Example Corp"])
    assert register.origin("art/a.png", entry, {}).startswith("Generated: the content credentials name Example Painter 2")


def test_an_image_without_credentials_has_no_recorded_origin():
    entry = register.describe(Path("b.png"), png())
    assert entry["content_credentials"] is None
    assert register.origin("art/b.png", entry, {}) == "Not recorded"
    assert "user-supplied" in register.origin("art/chibi/idle.webp", entry, {"art/chibi/idle.webp": "ab" * 32})


def test_webp_size_is_read():
    vp8x = b"RIFF" + struct.pack("<I", 22) + b"WEBP" + b"VP8X" + struct.pack("<I", 10) + b"\x00" * 4 + (173).to_bytes(3, "little") + (123).to_bytes(3, "little")
    entry = register.describe(Path("c.webp"), vp8x)
    assert (entry["width"], entry["height"], entry["format"]) == (174, 124, "webp")


def test_the_check_finds_new_and_changed_images(tmp_path):
    public, root = tmp_path / "public", tmp_path
    (public / "art").mkdir(parents=True)
    (root / "src").mkdir()
    (public / "art" / "kept.png").write_bytes(png())
    (public / "art" / "changed.png").write_bytes(png(4, 4))
    (public / "art" / "unused").mkdir()
    (public / "art" / "unused" / "spare.png").write_bytes(png(6, 6))
    (root / "src" / "page.jsx").write_text("<img src={`/art/${name}.png`}/>", encoding="utf-8")
    (root / "src" / "other.css").write_text(".a{background:url('/art/kept.png')}", encoding="utf-8")
    files = register.scan(public, root)
    assert [f["path"] for f in files] == ["art/changed.png", "art/kept.png", "art/unused/spare.png"]
    assert [f["used_in"] for f in files] == [["src/page.jsx"], ["src/other.css", "src/page.jsx"], []]
    files = files[:2]
    registered = [dict(path="art/kept.png", sha256=files[1]["sha256"]), dict(path="art/changed.png", sha256="0" * 64),
                  dict(path="art/gone.png", sha256="1" * 64)]
    (public / "art" / "unused" / "spare.png").unlink()
    (public / "art" / "new.png").write_bytes(png(5, 5))
    problems, absent = register.check(register.scan(public, root), registered)
    assert problems == ["not registered: art/new.png", "changed since registered: art/changed.png"]
    assert absent == ["art/gone.png"]
