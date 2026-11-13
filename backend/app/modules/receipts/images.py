from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def sanitize_image(blob: bytes) -> tuple[bytes, str]:
    if not 0 < len(blob) <= MAX_BYTES:
        raise ValueError("Choose an image up to 5 MB.")
    try:
        with Image.open(BytesIO(blob), formats=list(MIME)) as original:
            image_format = original.format
            if original.width * original.height > MAX_PIXELS or getattr(original, "is_animated", False):
                raise ValueError("Choose a still image with at most 16 million pixels.")
            image = ImageOps.exif_transpose(original)
            clean = image.convert("RGBA" if image_format != "JPEG" and "A" in image.getbands() else "RGB")
            clean.info.clear()
            output = BytesIO()
            clean.save(output, format=image_format)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Choose a valid JPEG, PNG or WebP image.") from error
    result = output.getvalue()
    if len(result) > MAX_BYTES:
        raise ValueError("The processed image exceeds 5 MB.")
    return result, MIME[image_format]
