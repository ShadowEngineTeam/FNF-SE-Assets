import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def run_encoder(command):
    with subprocess.Popen(command) as process:
        if sys.platform == "win32":
            import ctypes

            # Windows HighQoS: explicitly disable execution-speed throttling for this child only.
            state = (ctypes.c_uint32 * 3)(1, 1, 0)  # Version, ControlMask, StateMask
            set_info = getattr(ctypes.windll.kernel32, "SetProcessInformation", None)
            handle = getattr(process, "_handle", None)
            if not handle or not set_info or not set_info(ctypes.c_void_p(int(handle)), 4, ctypes.byref(state), ctypes.sizeof(state)):
                if process.poll() is None:
                    warnings.warn("Windows HighQoS unavailable. Using default encoder scheduling.")
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, command)


def is_sheet(path):
    base = str(path.with_suffix(""))
    return any(Path(name + ext).is_file()
               for name in (base, base.replace("images-png", "images"))
               for ext in (".xml", ".json", ".txt"))


def pixel_errors(original, decoded):
    """Squared error on black, white and alpha for premultiplied RGBA."""
    r, g, b, a = np.moveaxis(np.subtract(original, decoded, dtype=np.float32), -1, 0)
    black = (r*r + g*g + b*b) / 3
    white = black + a*a - (2/3)*a*(r + g + b)
    return np.maximum(np.maximum(black, white), a*a)


# The mean colour error of a 4x4 patch that starts to show as a blob. Flat areas hide less.
BLOB_LIMIT, FLAT_BLOB_LIMIT = 12, 10


def patch_errors(original, decoded):
    """Wrong colour over 4x4 patches of (..., height, width, RGBA) images, on black, white and alpha.

    The signed error is averaged first: ringing along an edge cancels out, a solid blob doesn't.
    Returns one value for each patch position.
    """
    delta = np.subtract(original, decoded, dtype=np.float32)
    rows, columns = delta.ndim - 3, delta.ndim - 2
    zero = [(0, 0)] * delta.ndim
    zero[rows] = zero[columns] = (1, 0)
    total = np.pad(delta, zero).cumsum(rows, dtype=np.float32).cumsum(columns, dtype=np.float32)
    total = np.moveaxis(total, (rows, columns), (0, 1))
    mean = (total[4:, 4:] - total[:-4, 4:] - total[4:, :-4] + total[:-4, :-4]) / 16
    mean = np.moveaxis(mean, (0, 1), (rows, columns))
    alpha = mean[..., 3]
    black = (mean[..., :3] ** 2).mean(-1)
    white = ((mean[..., :3] - alpha[..., None]) ** 2).mean(-1)
    return np.sqrt(np.maximum(np.maximum(black, white), alpha ** 2))


def blob_score(original, decoded):
    """1 or less means no patch is far enough off to be seen."""
    height, width = original.shape[:2]
    worst = 0.0
    # Strips keep the running sums small and exact. They overlap so no patch is skipped.
    for top in range(0, max(height - 3, 1), 64):
        before, after = original[top:top + 67], decoded[top:top + 67]
        pad = ((0, max(4 - len(before), 0)), (0, max(4 - width, 0)), (0, 0))
        before, after = np.pad(before, pad, "edge"), np.pad(after, pad, "edge")
        for left in range(0, max(width - 3, 1), 512):
            a, b = before[:, left:left + 515], after[:, left:left + 515]
            error = patch_errors(a, b)
            worst = max(worst, error.max() / BLOB_LIMIT)
            # Only patches that could still raise the result need the flatness check, worst first.
            ys, xs = np.nonzero(error > worst * FLAT_BLOB_LIMIT)
            order = np.argsort(error[ys, xs])[::-1]
            for y, x in zip(ys[order], xs[order]):
                if error[y, x] <= worst * FLAT_BLOB_LIMIT:
                    break
                around = a[max(y - 6, 0):y + 10, max(x - 6, 0):x + 10]
                if around.reshape(-1, 4).std(0).max() < 12:
                    worst = error[y, x] / FLAT_BLOB_LIMIT
    return float(worst)


def block_costs(original, decoded):
    """How bad each of (count, height, width, RGBA) blocks looks: mean error plus its worst patch."""
    error = pixel_errors(original, decoded).mean((1, 2))
    return error + 0.5 * patch_errors(original, decoded).max((1, 2)) ** 2


def quality_score(original, decoded, sheet):
    """1 or less passes. Check both broad banding and small clusters of bad pixels."""
    if original.shape != decoded.shape:
        raise ValueError("Decoded dimensions differ from the PNG")
    errors, gradients = [], []
    peak = patch = 0
    height, width = original.shape[:2]
    # Work in strips so the scratch arrays stay small on large atlases.
    for y in range(0, height, 64):
        def tiles(image):
            strip = image[y:y + 64]
            strip = np.pad(strip, ((0, -len(strip) % 16), (0, -width % 16), (0, 0)), "edge")
            return strip.reshape(len(strip) // 16, 16, -1, 16, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 256, 4)

        before, after = tiles(original), tiles(decoded)
        used = (before[..., 3].max(1) > 0) | (after.max((1, 2)) > 0)
        if not used.any():
            continue
        before = before[used].astype(np.float32)
        squared = pixel_errors(before, after[used])
        peak = max(peak, squared.max())
        patch = max(patch, squared.reshape(-1, 4, 4, 4, 4).mean((2, 4)).max())
        error = np.sqrt(squared.mean(1))
        errors.append(error)
        gradients.append(error[before.std(1).max(1) < 12])

    def tail(parts):
        values = np.concatenate(parts) if parts else None
        if values is None or not values.size:
            return 0
        return max(float(np.percentile(values, 99)), float(values.max()) / 2)

    # local (4x4 patch) and pixel limit small blobs. overall and smooth (16x16 tiles) stop big ones and banding.
    overall, smooth, local, pixel = (15, 2.4, 58, 175) if sheet else (7, 1.5, 30, 115)
    return max(tail(errors) / overall, tail(gradients) / smooth,
               float(np.sqrt(patch)) / local, float(np.sqrt(peak)) / pixel, blob_score(original, decoded))


def mix_blocks(original, trials, block, header, output):
    """Take each block from the trial that decodes it best.

    trials: (path, decoded) pairs of the same format and block size. Blocks are independent, so the
    mixed file decodes to exactly the mixed image. Returns that image.
    """
    h, w = original.shape[:2]
    x, y = block
    columns, rows = (w + x - 1) // x, (h + y - 1) // y
    costs = np.empty((len(trials), rows, columns), np.float32)
    strip = y * 16
    for i, (_, decoded) in enumerate(trials):
        for top in range(0, h, strip):
            def blocks_of(image):
                part = image[top:top + strip]
                part = np.pad(part, ((0, -len(part) % y), (0, -w % x), (0, 0)), "edge")
                return part.reshape(len(part) // y, y, columns, x, 4).transpose(0, 2, 1, 3, 4).reshape(-1, y, x, 4)

            cost = block_costs(blocks_of(original), blocks_of(decoded)).reshape(-1, columns)
            row = top // y
            costs[i, row:row + len(cost)] = cost
    choice = costs.argmin(0)
    data = [path.read_bytes() for path, _ in trials]
    size = (len(data[0]) - header) // choice.size
    blocks = np.stack([np.frombuffer(d, np.uint8, offset=header).reshape(-1, size) for d in data])
    mixed = blocks[choice.ravel(), np.arange(choice.size)]
    image = trials[0][1].copy()
    for i, (_, decoded) in enumerate(trials[1:], 1):
        for top in range(0, h, strip):
            picked = choice[top // y:(top + strip) // y] == i
            picked = np.repeat(np.repeat(picked, y, 0), x, 1)[:h - top, :w]
            image[top:top + strip][picked] = decoded[top:top + strip][picked]
    output.write_bytes(data[0][:header] + mixed.tobytes())
    return image


def refine_blocks(original, decoded, path, block, header, encode, sheet, score):
    """Re-encode just the damaged ASTC or BC7 blocks. Both use independent 16-byte blocks."""
    h, w = original.shape[:2]
    x, y = block
    columns = (w + x - 1) // x
    selected = []
    for top in range(0, h, 64):
        strip = slice(top, top + 64)
        rows, cols = np.nonzero(pixel_errors(original[strip], decoded[strip]) > 24**2)
        selected.append(((top + rows) // y) * columns + cols // x)
    ids = np.unique(np.concatenate(selected))
    if not ids.size:
        return score
    data = np.frombuffer(path.read_bytes(), np.uint8, offset=header).reshape(-1, 16).copy()
    improved = False
    for start in range(0, len(ids), 8192):
        indices = ids[start:start + 8192]
        # Repeat edge pixels in incomplete blocks, just like the original encode.
        rows = (indices // columns)[:, None, None] * y + np.arange(y)[:, None]
        cols = (indices % columns)[:, None, None] * x + np.arange(x)
        valid = (rows < h) & (cols < w)
        rows, cols = np.minimum(rows, h - 1), np.minimum(cols, w - 1)
        before = original[rows, cols]
        old = pixel_errors(before, decoded[rows, cols])
        count = len(indices)
        across = min(128, count)
        packed = np.pad(before, ((0, -count % across), (0, 0), (0, 0), (0, 0)), "edge")
        packed = packed.reshape(-1, across, y, x, 4).transpose(0, 2, 1, 3, 4).reshape(-1, across*x, 4)
        candidate, pixels = encode(packed)
        pixels = pixels.reshape(-1, y, across, x, 4).transpose(0, 2, 1, 3, 4).reshape(-1, y, x, 4)[:count]
        new = pixel_errors(before, pixels)
        new[~valid] = old[~valid] = 0
        take = (new.mean((1, 2)) < old.mean((1, 2))) & (new.max((1, 2)) <= old.max((1, 2)))
        if take.any():
            blocks = np.frombuffer(candidate.read_bytes(), np.uint8, offset=header).reshape(-1, 16)
            data[indices[take]] = blocks[:count][take]
            ids_in_batch, dy, dx = np.nonzero(valid & take[:, None, None])
            decoded[rows[ids_in_batch, dy, 0], cols[ids_in_batch, 0, dx]] = pixels[ids_in_batch, dy, dx]
            improved = True
    if improved:
        refined = quality_score(original, decoded, sheet)
        if refined <= score:
            with path.open("r+b") as output:
                output.seek(header)
                output.write(data)
            return refined
    return score


def convert_folder(description, extension, encoder):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.input.is_dir():
        parser.error(f"Missing input directory {args.input}")

    failed = False
    for path in args.input.rglob("*"):
        if path.suffix.lower() != ".png" or not path.is_file():
            continue
        output = args.output / path.relative_to(args.input).with_suffix(extension)
        output.parent.mkdir(parents=True, exist_ok=True)
        try:
            with Image.open(path) as image:
                original = np.asarray(image.convert("RGBA").convert("RGBa"))
            with tempfile.TemporaryDirectory(dir=output.parent) as folder:
                best, label, score = encoder(original, is_sheet(path), Path(folder))
                size = best.stat().st_size
                best.replace(output)
            warning = " (over quality limit)" if score > 1 else ""
            print(f"{path} -> {output} {label}, {path.stat().st_size} -> {size} bytes, score {score:.3f}{warning}")
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            failed = True
            print(f"{path}: {error}", file=sys.stderr)
    if failed:
        sys.exit(1)
