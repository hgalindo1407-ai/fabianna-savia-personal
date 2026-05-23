# agent/voice.py — Transcripción de notas de voz con OpenAI Whisper
# Generado por AgentKit

import os
import logging
import httpx

logger = logging.getLogger("agentkit")


async def transcribir_audio(url_audio: str, auth_twilio: tuple[str, str] | None = None) -> str | None:
    """
    Descarga un audio de Twilio y lo transcribe con OpenAI Whisper.

    Args:
        url_audio: URL del audio (formato MediaUrl0 de Twilio)
        auth_twilio: (account_sid, auth_token) para descargar el audio

    Returns:
        Texto transcrito, o None si falla
    """
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        logger.warning("OPENAI_API_KEY no configurado — no se puede transcribir audio")
        return None

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r_audio = await client.get(url_audio, auth=auth_twilio, follow_redirects=True)
            if r_audio.status_code != 200:
                logger.error(f"Error descargando audio de Twilio: {r_audio.status_code}")
                return None

            audio_bytes = r_audio.content
            content_type = r_audio.headers.get("content-type", "audio/ogg")
            ext = "ogg"
            if "mpeg" in content_type or "mp3" in content_type:
                ext = "mp3"
            elif "wav" in content_type:
                ext = "wav"
            elif "mp4" in content_type or "m4a" in content_type:
                ext = "m4a"

            files = {
                "file": (f"audio.{ext}", audio_bytes, content_type),
                "model": (None, "whisper-1"),
                "language": (None, "es"),
            }
            headers = {"Authorization": f"Bearer {openai_key}"}

            r_whisper = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers=headers,
                files=files,
            )

            if r_whisper.status_code != 200:
                logger.error(f"Error Whisper API: {r_whisper.status_code} - {r_whisper.text}")
                return None

            texto = r_whisper.json().get("text", "").strip()
            logger.info(f"Audio transcrito ({len(audio_bytes)} bytes → {len(texto)} chars): {texto[:100]}")
            return texto

    except Exception as e:
        logger.error(f"Error transcribiendo audio: {e}")
        return None
