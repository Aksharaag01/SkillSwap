"""Upload checks. File type is decided from content, never from the name or header."""

import uuid
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps, UnidentifiedImageError

from .exceptions import InvalidInput

AVATAR_SIZE = 512
MAX_PIXELS = 40_000_000


@deconstructible
class PrivateStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.PRIVATE_MEDIA_ROOT, base_url=None)


def _open_image(data: bytes, field: str) -> Image.Image:
    try:
        image = Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        if image.width * image.height > MAX_PIXELS:
            raise InvalidInput(field, "This image is too large.")
        image.load()
        return image
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise InvalidInput(field, "Upload a JPG, PNG or WebP image.") from exc


def process_avatar(upload) -> ContentFile:
    """Crop to a square and re-encode. This drops metadata such as GPS location."""
    if upload.size > settings.MAX_AVATAR_BYTES:
        raise InvalidInput("avatar", "The picture must be smaller than 2 MB.")
    image = ImageOps.exif_transpose(_open_image(upload.read(), "avatar")).convert("RGB")
    image = ImageOps.fit(image, (AVATAR_SIZE, AVATAR_SIZE), Image.Resampling.LANCZOS)
    out = BytesIO()
    image.save(out, "WEBP", quality=86)
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.webp")


def check_document(upload) -> ContentFile:
    if upload.size > settings.MAX_DOCUMENT_BYTES:
        raise InvalidInput("document", "The file must be smaller than 5 MB.")
    data = upload.read()
    if data.startswith(b"%PDF-"):
        extension = "pdf"
    else:
        extension = _open_image(data, "document").format.lower()
    return ContentFile(data, name=f"{uuid.uuid4().hex}.{extension}")
