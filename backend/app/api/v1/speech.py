"""Speech API endpoints for transcription and synthesis."""

import tempfile
from pathlib import Path
from typing import Any, Dict

from app.core.logging import get_logger
from app.schemas.speech import TTSRequest, TTSResponse
from app.services.speech.speech_service import speech_service
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response

logger = get_logger(__name__)

router = APIRouter(tags=["speech"])


@router.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file to transcribe")
) -> Dict[str, Any]:
    """
    Transcribe audio file to text.

    Args:
        audio: Audio file (wav, mp3, etc.)

    Returns:
        Dict containing transcribed text
    """
    if not audio.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Validate file type
    allowed_types = [
        "audio/wav",
        "audio/mpeg",
        "audio/mp3",
        "audio/ogg",
        "audio/webm",
    ]
    if audio.content_type not in allowed_types:
        logger.warning(f"Unsupported audio type: {audio.content_type}")
        # Don't raise error, let the speech service handle it

    try:
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".wav"
        ) as temp_file:
            content = await audio.read()
            temp_file.write(content)
            temp_path = temp_file.name

        logger.info(
            f"Processing audio transcription for file: {audio.filename}"
        )

        # Transcribe using speech service
        transcribed_text = await speech_service.transcribe(temp_path)

        # Clean up temporary file
        Path(temp_path).unlink(missing_ok=True)

        logger.info(
            f"Transcription completed successfully, text length: {len(transcribed_text)}"
        )

        return {"text": transcribed_text, "status": "success"}

    except Exception as e:
        logger.error(f"Error during transcription: {str(e)}")
        # Clean up temporary file in case of error
        try:
            Path(temp_path).unlink(missing_ok=True)
        except:
            pass

        raise HTTPException(
            status_code=500, detail=f"Transcription failed: {str(e)}"
        )


@router.post("/synthesize", response_class=Response)
async def synthesize_text(request: TTSRequest) -> Response:
    """
    Synthesize text to speech.

    Args:
        request: TTS request with text and optional voice parameters

    Returns:
        Audio file as binary response
    """
    try:
        # Create temporary file for output
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".ogg"
        ) as temp_file:
            temp_path = temp_file.name

        logger.info(
            f"Processing text synthesis, text length: {len(request.text)}"
        )

        # Synthesize using speech service
        await speech_service.synthesize(
            request.text,
            temp_path,
            voice=request.voice,
            lang=request.lang,
            fmt=request.format,
        )

        # Read the generated audio file
        audio_data = Path(temp_path).read_bytes()

        logger.info(
            f"Audio synthesis completed, file size: {len(audio_data)} bytes"
        )

        # Check if audio file was created successfully
        if not audio_data:
            logger.error("Generated audio file is empty")
            raise HTTPException(
                status_code=500, detail="Generated audio file is empty"
            )

        # Clean up temporary file
        Path(temp_path).unlink(missing_ok=True)

        logger.info("Text synthesis completed successfully")

        # Determine content type based on format
        content_type = (
            "audio/ogg" if request.format == "oggopus" else "audio/wav"
        )
        file_extension = "ogg" if request.format == "oggopus" else "wav"

        return Response(
            content=audio_data,
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename=synthesized.{file_extension}",
                "Cache-Control": "no-cache",
            },
        )

    except Exception as e:
        logger.error(f"Error during synthesis: {str(e)}")
        # Clean up temporary file in case of error
        try:
            Path(temp_path).unlink(missing_ok=True)
        except:
            pass

        raise HTTPException(
            status_code=500, detail=f"Synthesis failed: {str(e)}"
        )
