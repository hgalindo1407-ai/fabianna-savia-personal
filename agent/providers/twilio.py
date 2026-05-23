# agent/providers/twilio.py — Adaptador Twilio WhatsApp con soporte de voz
# Generado por AgentKit

import os
import logging
import base64
import httpx
from fastapi import Request
from agent.providers.base import ProveedorWhatsApp, MensajeEntrante
from agent.voice import transcribir_audio

logger = logging.getLogger("agentkit")


class ProveedorTwilio(ProveedorWhatsApp):
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.phone_number = os.getenv("TWILIO_PHONE_NUMBER")

    async def parsear_webhook(self, request: Request) -> list[MensajeEntrante]:
        form = await request.form()
        texto = (form.get("Body") or "").strip()
        telefono = form.get("From", "").replace("whatsapp:", "")
        mensaje_id = form.get("MessageSid", "")

        # Detectar nota de voz u otro audio adjunto
        num_media = int(form.get("NumMedia", "0") or 0)
        if num_media > 0:
            media_url = form.get("MediaUrl0", "")
            media_type = form.get("MediaContentType0", "")
            if media_url and media_type.startswith("audio/"):
                logger.info(f"Audio de {telefono} ({media_type}), transcribiendo...")
                auth = (self.account_sid, self.auth_token) if self.account_sid else None
                texto_transcrito = await transcribir_audio(media_url, auth)
                if texto_transcrito:
                    texto = texto_transcrito
                else:
                    texto = "[no pude entender tu nota de voz, ¿puedes intentarlo otra vez o escribirlo?]"

        if not texto:
            return []

        return [MensajeEntrante(
            telefono=telefono,
            texto=texto,
            mensaje_id=mensaje_id,
            es_propio=False,
        )]

    async def enviar_mensaje(self, telefono: str, mensaje: str) -> bool:
        if not all([self.account_sid, self.auth_token, self.phone_number]):
            logger.warning("Variables de Twilio no configuradas")
            return False
        url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
        auth = base64.b64encode(f"{self.account_sid}:{self.auth_token}".encode()).decode()
        headers = {"Authorization": f"Basic {auth}"}
        data = {
            "From": f"whatsapp:{self.phone_number}",
            "To": f"whatsapp:{telefono}",
            "Body": mensaje,
        }
        async with httpx.AsyncClient() as client:
            r = await client.post(url, data=data, headers=headers)
            if r.status_code != 201:
                logger.error(f"Error Twilio: {r.status_code} — {r.text}")
            return r.status_code == 201
