"""Compress the PNGs that changed since their textures were made. Run from the repository root.

plan                      print the shard matrix for the workflow
convert bc|astc N COUNT   compress shard N of COUNT into $OUT
collect                   record what arrived in the tree and drop textures of deleted PNGs
"""
import hashlib
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

HASHES = Path(".github/textures/hashes.json")
FORMATS = {"bc": ".dds", "astc": ".astc"}
SHARDS = {"bc": 4, "astc": 16}


def sources():
    for path in Path(".").rglob("*.png"):
        name = path.as_posix()
        if "images-png/" in name or "mobile-images/png/" in name:
            yield name


def target(name, kind):
    name = name.replace("images-png/", f"images-{kind}/").replace("mobile-images/png/", f"mobile-images/{kind}/")
    return Path(name).with_suffix(FORMATS[kind])


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def load_hashes():
    return json.loads(HASHES.read_text()) if HASHES.is_file() else {kind: {} for kind in FORMATS}


def changed(kind, everything=False):
    done = load_hashes()[kind]
    return [n for n in sources() if everything or not target(n, kind).is_file() or done.get(n) != sha(n)]


def pixels(name):
    with open(name, "rb") as png:
        width, height = struct.unpack(">II", png.read(24)[16:])
    return width * height


def split(names, count):
    """Shards of about equal pixel count: biggest first, each to the lightest shard."""
    shards, load = [[] for _ in range(count)], [0] * count
    for name in sorted(names, key=lambda n: (-pixels(n), n)):
        i = load.index(min(load))
        shards[i].append(name)
        load[i] += pixels(name)
    return shards


def everything():
    return os.environ.get("ALL") == "true"


def plan():
    for kind in FORMATS:
        count = min(SHARDS[kind], len(changed(kind, everything())))
        print(f"{kind}={json.dumps(list(range(count)))}")
        print(f"{kind}_count={count}")


def convert(kind, shard, count):
    import numpy as np
    from PIL import Image

    import convertastc
    import convertbptc
    from texture_quality import is_sheet

    compress = {"bc": convertbptc.compress, "astc": convertastc.compress}[kind]
    failed = False
    for name in split(changed(kind, everything()), count)[shard]:
        output = Path(os.environ["OUT"]) / target(name, kind)
        output.parent.mkdir(parents=True, exist_ok=True)
        try:
            with Image.open(name) as image:
                original = np.asarray(image.convert("RGBA").convert("RGBa"))
            with tempfile.TemporaryDirectory() as folder:
                best, label, score = compress(original, is_sheet(Path(name)), Path(folder))
                # The temporary folder can be on another disk, so copy instead of rename.
                output.write_bytes(best.read_bytes())
            print(f"{name}: {label}, {output.stat().st_size} bytes, score {score:.2f}", flush=True)
            if score > 1:
                print(f"::warning file={name}::{kind} is over the quality limit ({score:.2f})", flush=True)
        except Exception as error:
            failed = True
            output.unlink(missing_ok=True)
            print(f"::error file={name}::{kind}: {error}", flush=True)
    sys.exit(failed)


def collect():
    """Only PNGs whose texture arrived are recorded, so a failed one is retried next run."""
    hashes, names = load_hashes(), set(sources())
    arrived = Path(os.environ["OUT"])
    for kind in FORMATS:
        for name in list(hashes[kind]):
            if name not in names:
                target(name, kind).unlink(missing_ok=True)
                del hashes[kind][name]
        for name in names:
            new = arrived / target(name, kind)
            if new.is_file():
                target(name, kind).parent.mkdir(parents=True, exist_ok=True)
                target(name, kind).write_bytes(new.read_bytes())
                hashes[kind][name] = sha(name)
    HASHES.write_text(json.dumps(hashes, indent="\t", sort_keys=True) + "\n")


if __name__ == "__main__":
    command, *arguments = sys.argv[1:]
    if command == "convert":
        convert(arguments[0], int(arguments[1]), int(arguments[2]))
    else:
        {"plan": plan, "collect": collect}[command]()
