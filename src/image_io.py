"""Shared image loading and checked output writing; OpenCV is loaded on demand."""

from datetime import datetime
from pathlib import Path


def load_images(paths, *, strict=False):
    """Load images in input order, optionally rejecting any unreadable input."""
    import cv2

    images = []
    for path in paths:
        try:
            image = cv2.imread(str(path))
        except cv2.error as exc:
            if strict:
                raise OSError(f"Cannot read image: {path}") from exc
            image = None
        if image is None:
            if strict:
                raise OSError(f"Cannot read image: {path}")
            print(f"Warning: cannot read {path}; skipping")
            continue
        images.append(image)
        print(f"Loaded: {path} ({image.shape[1]}x{image.shape[0]})")
    return images


def save_image(image, output_path, *, timestamp=True):
    """Save an image and return its actual path; never report failed writes as saved."""
    import cv2

    if image is None or image.size == 0:
        raise ValueError("Cannot save an empty image")
    path = Path(output_path)
    if not path.suffix:
        raise ValueError("Output image path must include a file extension")
    if timestamp:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = path.with_name(f"{path.stem}_{stamp}{path.suffix}")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        written = cv2.imwrite(str(path), image)
    except cv2.error as exc:
        raise OSError(f"Cannot write image: {path}") from exc
    if not written:
        raise OSError(f"Cannot write image: {path}")
    print(f"Saved: {path} ({image.shape[1]}x{image.shape[0]})")
    return path
