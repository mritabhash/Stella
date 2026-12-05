"""Record every image under public/ with its hash, size, origin and embedded content credentials.

    .venv/Scripts/python.exe scripts/artwork_register.py --write   # rewrite docs/development/ARTWORK_REGISTER.json
    .venv/Scripts/python.exe scripts/artwork_register.py --check   # before a release: fail on unregistered or changed images

public/ is not in Git, so CI cannot run the check; run it where the release is built. Content credentials
(C2PA) are read, not verified: the signature and certificate chain are not checked cryptographically.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs/development/ARTWORK_REGISTER.json"
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif", ".ico"}
CHIBI_MANIFEST = ROOT / "docs/ai/CHARACTER_ASSET_MANIFEST.json"


def png_chunks(data):
    """(type, body) for each chunk of a PNG file."""
    i = 8
    while i + 8 <= len(data):
        length, = struct.unpack(">I", data[i:i + 4])
        yield data[i + 4:i + 8].decode("latin1"), data[i + 8:i + 8 + length]
        i += 12 + length


def cbor_text(blob, key, start=0):
    """The CBOR text value that follows the text key `key` at or after `start`, and the position after it."""
    encoded = key.encode()
    head = bytes([0x60 + len(encoded)]) if len(encoded) < 24 else bytes([0x78, len(encoded)])
    at = blob.find(head + encoded, start)
    if at < 0:
        return None, -1
    i = at + len(head) + len(encoded)
    if i < len(blob) and blob[i] == 0xC0:  # tag 0: a date-time string follows
        i += 1
    first = blob[i] if i < len(blob) else 0
    if 0x60 <= first < 0x78:
        size, i = first - 0x60, i + 1
    elif first == 0x78:
        size, i = blob[i + 1], i + 2
    elif first == 0x79:
        size, i = int.from_bytes(blob[i + 1:i + 3], "big"), i + 3
    else:
        return None, i
    return blob[i:i + size].decode("utf-8", "replace"), i + size


def content_credentials(manifest):
    """What a C2PA manifest store says about how the image was made. Only the fields named here are read."""
    created_at = manifest.find(b"c2pa.created")
    created = cbor_text(manifest, "when", created_at)[0] if created_at >= 0 else None
    agent_at = manifest.find(b"softwareAgent")
    agent, after = cbor_text(manifest, "name", agent_at) if agent_at >= 0 else (None, -1)
    version = cbor_text(manifest, "version", after)[0] if agent else None
    generator_at = manifest.find(b"claim_generator_info")
    generator = cbor_text(manifest, "name", generator_at)[0] if generator_at >= 0 else None
    # Organisation names (X.509 attribute 2.5.4.10) in the signing certificate chain, in order of appearance.
    organisations = []
    for match in re.finditer(rb"\x55\x04\x0a[\x0c\x13]([\x00-\x7f])", manifest):
        name = manifest[match.end():match.end() + match.group(1)[0]].decode("utf-8", "replace")
        if name not in organisations:
            organisations.append(name)
    return dict(created=created, software_agent=" ".join(x for x in (agent, version) if x) or None,
                digital_source_type=cbor_text(manifest, "digitalSourceType")[0], claim_generator=generator,
                certificate_organisations=organisations)


def describe(path, data):
    entry = dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), width=None, height=None,
                 format=path.suffix.lower().lstrip("."), content_credentials=None)
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        for kind, body in png_chunks(data):
            if kind == "IHDR":
                entry["width"], entry["height"] = struct.unpack(">II", body[:8])
            elif kind == "caBX":
                entry["content_credentials"] = content_credentials(body)
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            entry["width"] = int.from_bytes(data[24:27], "little") + 1
            entry["height"] = int.from_bytes(data[27:30], "little") + 1
        elif kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            entry["width"], entry["height"] = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        elif kind == b"VP8 ":
            entry["width"] = int.from_bytes(data[26:28], "little") & 0x3FFF
            entry["height"] = int.from_bytes(data[28:30], "little") & 0x3FFF
        if b"C2PA" in data:
            entry["content_credentials"] = content_credentials(data)
    return entry


def origin(relative, entry, chibi):
    credentials = entry["content_credentials"]
    if credentials and credentials["claim_generator"]:
        return (f"Generated: the content credentials name {credentials['software_agent'] or 'no software agent'}, "
                f"signed by {credentials['claim_generator']}, created {credentials['created']}")
    if relative in chibi:
        return ("Cut by scripts/extract_chibi.py from the user-supplied approved chibi expression sheet "
                f"(docs/ai/CHARACTER_ASSET_MANIFEST.json, source SHA-256 {chibi[relative]}). The sheet's own origin is not recorded")
    return "Not recorded"


def scan(public, root):
    chibi = {}
    if CHIBI_MANIFEST.exists():
        manifest = json.loads(CHIBI_MANIFEST.read_text(encoding="utf-8"))
        chibi = {state["url"].lstrip("/"): manifest["source_sha256"] for state in manifest["states"].values()}
    sources = [p for p in (root / "src").rglob("*") if p.suffix in {".js", ".jsx", ".css"}]
    sources += list(root.glob("*.html")) + list(public.glob("*.html"))
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in sources if p.is_file()}
    # Template paths such as `/art/rhea/tarot-${card.image}.png`, as patterns over file paths.
    templates = {p: [re.compile(re.escape(t.split("${")[0]) + r"[\w-]+" + re.escape(t.rsplit("}", 1)[1]) + "$")
                     for t in re.findall(r"art/[\w/.-]*\$\{[^}]+\}[\w.-]*", text)] for p, text in texts.items()}
    files = []
    for path in sorted(p for p in public.rglob("*") if p.suffix.lower() in IMAGES):
        relative = path.relative_to(public).as_posix()
        entry = describe(path, path.read_bytes())
        entry["origin"] = origin(relative, entry, chibi)
        # Where the path is written out, matches a template path, or is joined from 'art/...' and a quoted name.
        stem, name = f"'{path.stem}'", f"'{path.name}'"
        used = {p.relative_to(root).as_posix() for p, text in texts.items()
                if relative in text or any(t.search(relative) for t in templates[p])
                or ((stem in text or name in text) and "art/" in text)}
        if relative in chibi:
            used.add("docs/ai/CHARACTER_ASSET_MANIFEST.json")
        entry["used_in"] = sorted(used)
        files.append(dict(path=relative, **entry))
    return files


def check(files, registered):
    known = {item["path"]: item["sha256"] for item in registered}
    problems = [f"not registered: {item['path']}" for item in files if item["path"] not in known]
    problems += [f"changed since registered: {item['path']}" for item in files
                 if item["path"] in known and known[item["path"]] != item["sha256"]]
    return problems, sorted(set(known) - {item["path"] for item in files})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--public", type=Path, default=ROOT / "public")
    parser.add_argument("--register", type=Path, default=REGISTER)
    args = parser.parse_args(argv)
    files = scan(args.public, ROOT)
    if args.write:
        args.register.write_text(json.dumps(dict(
            note="Generated by scripts/artwork_register.py. Rights and terms are in ARTWORK_REGISTER.md. Content credentials are read, not verified.",
            files=files), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(files)} images registered")
        return 0
    problems, absent = check(files, json.loads(args.register.read_text(encoding="utf-8"))["files"])
    for line in problems:
        print(line)
    if absent:
        print(f"{len(absent)} registered images are not in {args.public} (expected on a checkout without public/)")
    print("artwork register: " + ("FAILED" if problems else f"{len(files)} images match"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
