"""Dialog extraction services for accumulating product characteristics in conversation context."""

from .dialog_context import DialogContext
from .dialog_extraction_service import DialogExtractionService, dialog_extraction_service

__all__ = ["DialogContext", "DialogExtractionService", "dialog_extraction_service"]

