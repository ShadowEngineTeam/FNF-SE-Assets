import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image

import bc1
from texture_quality import convert_folder, mix_blocks, pixel_errors, quality_score, refine_blocks, run_encoder

TOOL = Path(__file__).resolve().parent / "compressonatorcli" / ("compressonatorcli.exe" if os.name == "nt" else "compressonatorcli")


def refit_bc1(original, decoded, path, scratch):
    """Redo the visibly wrong BC1 blocks with the slower encoder and keep whichever is closer."""
    h, w = original.shape[:2]
    padded = np.pad(original, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge")
    blocks = padded.reshape(len(padded) // 4, 4, -1, 4, 4).transpose(0, 2, 1, 3, 4)
    rows, columns = blocks.shape[:2]
    blocks = blocks.reshape(-1, 4, 4, 4)
    data = bytearray(path.read_bytes())
    header = len(data) - len(blocks) * 8
    old = np.frombuffer(data, np.uint8, offset=header).reshape(-1, 8).copy()
    shown = np.pad(decoded, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge")
    wrong = np.concatenate([pixel_errors(padded[top:top + 64], shown[top:top + 64]) for top in range(0, len(padded), 64)])
    ids = np.nonzero(wrong.reshape(rows, 4, columns, 4).max((1, 3)).ravel() > 8**2)[0]
    if not ids.size:
        return decoded
    new = old.copy()
    new[ids] = bc1.encode(blocks[ids])
    scratch.write_bytes(bytes(data[:header]) + new.tobytes())
    with Image.open(scratch) as image:
        refit = np.array(image.convert("RGBA"))
    return mix_blocks(original, [(path, decoded), (scratch, refit)], (4, 4), header, path)


def encode(png, codec, *options, size=None):
    """Compressonator, returning the DDS and what it decodes to. size restores an unpadded (height, width)."""
    path = png.with_suffix(".dds")
    threads = ["-NumThreads", str(min(os.cpu_count() or 1, 128))] if codec == "BC7" else []
    run_encoder([TOOL, "-fd", codec, "-miplevels", "1", "-silent", *threads, *options, png, path])
    with path.open("r+b") as dds:
        if codec == "BC7" and dds.read(88)[84:] != b"DX10":
            raise ValueError("Expected a BC7 DDS with a DX10 header")
        if size:
            dds.seek(12)
            dds.write(struct.pack("<II", *size))
    with Image.open(path) as image:
        return path, np.array(image.convert("RGBA"))


def write_source(original, folder):
    # Compressonator breaks incomplete blocks, so pad now and restore the size in the DDS header.
    height, width = original.shape[:2]
    source = folder / "source.png"
    Image.fromarray(np.pad(original, ((0, -height % 4), (0, -width % 4), (0, 0)), "edge")).save(source)
    return source


def compress_bc1(original, sheet, folder, source):
    """BC1 is half the size of BC7. Returns None unless it keeps the alpha and passes."""
    alpha = original[..., 3]
    if np.any((alpha > 0) & (alpha < 255)):
        return None
    path, decoded = encode(source, "BC1", "-AlphaThreshold", "128", "-RefineSteps", "1", size=original.shape[:2])
    if np.array_equal(alpha, decoded[..., 3]):
        score = quality_score(original, decoded, sheet)
        # Try the slower encoder when it's close to passing, or passes with little to spare.
        if 0.7 < score < 1.6:
            decoded = refit_bc1(original, decoded, path, folder / "refit.dds")
            score = quality_score(original, decoded, sheet)
        if score <= 1:
            return path, "BC1", score
    path.unlink()
    return None


def improve_bc7(original, decoded, path, sheet, score, folder):
    """Re-encode only the damaged blocks: BC7 at higher quality is far too slow for whole textures."""
    def retry(*options):
        def run(pixels):
            png = folder / "retry.png"
            Image.fromarray(pixels).save(png)
            return encode(png, "BC7", *options)
        return run

    # Modes 4 and 5 can interpolate color and alpha independently.
    for limit, options in ((0.5, ("-Quality", "0.2", "-ModeMask", "48")), (0.8, ("-Quality", "0.4"))):
        if score > limit:
            score = refine_blocks(original, decoded, path, (4, 4), 148, retry(*options), sheet, score)
    return score


def compress(original, sheet, folder, format="BC7"):
    source = write_source(original, folder)
    # BC1 is only for the S3TC compatibility set, never in place of BC7.
    small = compress_bc1(original, sheet, folder, source) if format == "BC3" else None
    if small:
        return small

    size = original.shape[:2]
    if format == "BC3":
        path, decoded = encode(source, "BC3", "-CompressionSpeed", "0", size=size)
        return path, format, quality_score(original, decoded, sheet)
    path, decoded = encode(source, "BC7", "-Quality", "0.2", size=size)
    score = quality_score(original, decoded, sheet)
    return path, "BC7", improve_bc7(original, decoded, path, sheet, score, folder)


if __name__ == "__main__":
    convert_folder("Compress PNGs to BC7 with premultiplied alpha.", ".dds", compress)
