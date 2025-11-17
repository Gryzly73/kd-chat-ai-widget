"""
Image resizer utility to downscale images before sending to VLM providers.
"""

from io import BytesIO
from typing import Tuple

from app.core.logging import get_logger
from PIL import Image

logger = get_logger(__name__)


class ImageResizer:
    """Resize image bytes preserving aspect ratio and return JPEG bytes.

    If Pillow is not available, returns original bytes unchanged.
    """

    def __init__(
        self, max_size: Tuple[int, int] = (1024, 1024), quality: int = 85
    ):
        self.max_size = max_size
        self.quality = quality

    def resize_image_bytes(self, image_bytes: bytes) -> bytes:
        """Resize image provided as bytes and return JPEG bytes.

        Args:
            image_bytes: Original image bytes

        Returns:
            Bytes of resized JPEG image (or original bytes if resize not possible)
        """

        try:
            with BytesIO(image_bytes) as inp:
                with Image.open(inp) as img:
                    # Convert to RGB for consistent JPEG output
                    if img.mode != "RGB":
                        img = img.convert("RGB")

                    # Capture original size, then resize using thumbnail to preserve aspect ratio
                    original_size = img.size  # (width, height)
                    img.thumbnail(self.max_size, Image.LANCZOS)
                    new_size = img.size

                    # Log successful resize with before/after sizes
                    try:
                        logger.debug(
                            f"Image resize successful: {original_size[0]}x{original_size[1]} -> {new_size[0]}x{new_size[1]}"
                        )
                    except Exception:
                        # Ensure logging never breaks the resize flow
                        pass

                    with BytesIO() as out:
                        img.save(out, format="JPEG", quality=self.quality)
                        return out.getvalue()
        except Exception as e:
            logger.warning(f"Image resize failed, using original bytes: {e}")
            return image_bytes
