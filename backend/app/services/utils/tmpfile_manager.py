"""Utility service for creating and cleaning up temporary files.

Provides a small interface and a default filesystem-based implementation
that yields a `pathlib.Path` inside a context manager and ensures the
temporary file is removed on exit.
"""

import asyncio
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncContextManager, AsyncIterator


class ITempFileManager:
    """Async interface for temporary file manager."""

    def create(self, suffix: str = "") -> AsyncContextManager[Path]:
        """Return an async context manager that yields a Path to a temp file.

        Implementations must ensure the file is removed when the context exits.
        """
        raise NotImplementedError


class AsyncTempFileManager(ITempFileManager):
    """Async filesystem-based temporary file manager."""

    @asynccontextmanager
    async def create(self, suffix: str = "") -> AsyncIterator[Path]:
        # Create the NamedTemporaryFile in a thread to avoid blocking the loop
        def _create_temp():
            tf = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            name = tf.name
            tf.close()
            return name

        name = await asyncio.to_thread(_create_temp)
        p = Path(name)
        try:
            yield p
        finally:
            try:
                await asyncio.to_thread(lambda: p.unlink(missing_ok=True))
            except Exception:
                # Best-effort cleanup; do not raise during finalization
                pass


# Module-level default async manager instance for simple DI
temp_file_manager = AsyncTempFileManager()
