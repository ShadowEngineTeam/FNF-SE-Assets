import os
from pathlib import Path

import numpy as np
from PIL import Image

from texture_quality import (BLOB_LIMIT, FLAT_BLOB_LIMIT, block_costs, convert_folder, mix_blocks, patch_errors,
                             quality_score, run_encoder)

TOOL = Path(__file__).resolve().with_name("astcenc.exe" if os.name == "nt" else "astcenc")
BLOCKS = [(4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (8, 5), (8, 6),
          (8, 8), (10, 5), (10, 6), (10, 8), (10, 10), (12, 10), (12, 12)]


# Extra tries for the few blocks that still show: each leans the error towards another channel.
REPAIRS = [["-verythorough", "-cw", "1", "4", "1", "1"], ["-verythorough", "-cw", "4", "1", "1", "1"],
           ["-verythorough", "-cw", "1", "1", "4", "1"], ["-verythorough", "-perceptual"],
           ["-exhaustive", "-cw", "1", "1", "1", "3"]]


def repair(original, decoded, path, block, encode, folder):
    """Re-encode only the blocks with a visible patch and keep the versions that look better."""
    h, w = original.shape[:2]
    x, y = block
    columns = (w + x - 1) // x
    found = []
    for top in range(0, h, 64):
        a, b = original[top:top + 67], decoded[top:top + 67]
        pad = ((0, max(4 - len(a), 0)), (0, max(4 - w, 0)), (0, 0))
        ys, xs = np.nonzero(patch_errors(np.pad(a, pad, "edge"), np.pad(b, pad, "edge")) > FLAT_BLOB_LIMIT * 0.9)
        # A patch can touch up to four blocks.
        for dy in (0, 3):
            for dx in (0, 3):
                found.append((np.minimum(top + ys + dy, h - 1) // y) * columns + np.minimum(xs + dx, w - 1) // x)
    ids = np.unique(np.concatenate(found))
    if not ids.size:
        return decoded
    rows = (ids // columns)[:, None, None] * y + np.arange(y)[:, None]
    cols = (ids % columns)[:, None, None] * x + np.arange(x)
    valid = (rows < h) & (cols < w)
    rows, cols = np.minimum(rows, h - 1), np.minimum(cols, w - 1)
    before = original[rows, cols]
    best_pixels = decoded[rows, cols]
    best = block_costs(before, best_pixels)
    data = np.frombuffer(path.read_bytes(), np.uint8, offset=16).reshape(-1, 16).copy()
    across = min(64, len(ids))
    packed = np.pad(before, ((0, -len(ids) % across), (0, 0), (0, 0), (0, 0)), "edge")
    packed = packed.reshape(-1, across, y, x, 4).transpose(0, 2, 1, 3, 4).reshape(-1, across * x, 4)
    Image.fromarray(packed).save(folder / "packed.png")
    for number, options in enumerate(REPAIRS):
        output = folder / f"repair{number}.astc"
        pixels = encode(output, f"{x}x{y}", options, folder / "packed.png")
        pixels = pixels.reshape(-1, y, across, x, 4).transpose(0, 2, 1, 3, 4).reshape(-1, y, x, 4)[:len(ids)]
        cost = block_costs(before, pixels)
        take = cost < best
        if take.any():
            data[ids[take]] = np.frombuffer(output.read_bytes(), np.uint8, offset=16).reshape(-1, 16)[:len(ids)][take]
            best[take] = cost[take]
            best_pixels[take] = pixels[take]
    decoded = decoded.copy()
    decoded[np.broadcast_to(rows, valid.shape)[valid], np.broadcast_to(cols, valid.shape)[valid]] = best_pixels[valid]
    path.write_bytes(path.read_bytes()[:16] + data.tobytes())
    return decoded


def compress(original, sheet, folder, minimum_blocks=0):
    """The largest block size that passes, each block taken from the preset that encodes it best.

    minimum_blocks skips block sizes already known to be too large for this texture.
    """
    height, width = original.shape[:2]
    source = folder / "source.png"
    Image.fromarray(original).save(source)
    soft_alpha = np.any((original[..., 3] > 0) & (original[..., 3] < 255))
    # astcenc has no single best preset: each of these wins on some blocks.
    extras = [["-exhaustive"]]
    if soft_alpha:
        extras.append(["-verythorough", "-cw", "1", "1", "1", "2"])

    def encode(output, label, options, png=source):
        decoded = folder / "decoded.png"
        run_encoder([TOOL, "-cl", png, output, label, *options, "-silent"])
        run_encoder([TOOL, "-dl", output, decoded, "-silent"])
        with Image.open(decoded) as image:
            return np.array(image.convert("RGBA"))

    def block_count(block):
        x, y = block
        return ((width + x - 1) // x) * ((height + y - 1) // y)

    best_path = folder / "best.astc"
    best_score = float("inf")
    for x, y in sorted(BLOCKS, key=block_count):
        if block_count((x, y)) < minimum_blocks and (x, y) != (4, 4):
            continue
        label = f"{x}x{y}"
        path = folder / "base.astc"
        decoded = encode(path, label, ["-verythorough"])
        score = quality_score(original, decoded, sheet)
        # The extra presets gain about 10%, so don't try them on hopeless block sizes.
        if score <= 2.5 or (x, y) == (4, 4):
            trials = [(path, decoded)]
            for number, options in enumerate(extras):
                extra = folder / f"extra{number}.astc"
                trials.append((extra, encode(extra, label, options)))
            mixed = folder / "mixed.astc"
            image = mix_blocks(original, trials, (x, y), 16, mixed)
            mixed_score = quality_score(original, image, sheet)
            if mixed_score <= max(score, 1):
                path, score, decoded = mixed, mixed_score, image
            # Worth repairing only when a few blobs are all that's left.
            if 1 < score <= 2.5:
                image = repair(original, decoded, path, (x, y), encode, folder)
                score = quality_score(original, image, sheet)
        if score < best_score:
            path.replace(best_path)
            best_label, best_score = label, score
        if score <= 1:
            break
    return best_path, best_label, best_score


if __name__ == "__main__":
    convert_folder("Compress PNGs to ASTC with premultiplied alpha.", ".astc", compress)
