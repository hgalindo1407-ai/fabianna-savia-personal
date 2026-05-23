# agent/admin.py — Panel web para revisar conversaciones de Savia
# Generado por AgentKit

import os
import secrets
from datetime import datetime, timedelta
from collections import defaultdict
from fastapi import HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from agent.memory import async_session, Mensaje


def _verificar_password(password: str | None) -> None:
    """Verifica el password del admin. Lanza 401 si no coincide."""
    admin_pwd = os.getenv("ADMIN_PASSWORD", "")
    if not admin_pwd:
        raise HTTPException(
            status_code=500,
            detail="ADMIN_PASSWORD no configurado en variables de entorno",
        )
    if not password or not secrets.compare_digest(password, admin_pwd):
        raise HTTPException(status_code=401, detail="Password incorrecto")


async def vista_conversaciones(key: str | None = Query(None, description="Password admin")) -> HTMLResponse:
    """Muestra todas las conversaciones agrupadas por número de teléfono."""
    _verificar_password(key)

    try:
        async with async_session() as session:
            query = select(Mensaje).order_by(Mensaje.timestamp.desc()).limit(500)
            result = await session.execute(query)
            mensajes = list(result.scalars().all())
    except Exception:
        # DB no inicializada todavía
        mensajes = []

    conversaciones: dict[str, list[Mensaje]] = defaultdict(list)
    for m in mensajes:
        conversaciones[m.telefono].append(m)
    for tel in conversaciones:
        conversaciones[tel].reverse()

    hoy = datetime.utcnow().date()
    ayer = hoy - timedelta(days=1)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Savia Admin</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #0d0d0d;
    color: #e8e8e8;
    margin: 0;
    padding: 16px;
    line-height: 1.5;
  }}
  h1 {{
    font-size: 20px;
    border-bottom: 1px solid #c8102e;
    padding-bottom: 8px;
    margin-bottom: 24px;
    color: #fff;
  }}
  .meta {{ color: #888; font-size: 13px; margin-bottom: 24px; }}
  .conversacion {{
    background: #1a1a1a;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 24px;
  }}
  .telefono {{
    color: #c8102e;
    font-weight: 600;
    font-size: 14px;
    margin-bottom: 12px;
  }}
  .mensaje {{
    padding: 10px 14px;
    border-radius: 10px;
    margin: 8px 0;
    max-width: 85%;
    font-size: 14px;
    word-wrap: break-word;
    white-space: pre-wrap;
  }}
  .user {{ background: #2a2a2a; margin-right: auto; }}
  .assistant {{ background: #1f3a5f; margin-left: auto; }}
  .timestamp {{
    color: #666;
    font-size: 11px;
    margin-top: 4px;
    margin-bottom: 8px;
  }}
  .badge {{
    display: inline-block;
    background: #c8102e;
    color: #fff;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 10px;
    margin-left: 6px;
  }}
  .empty {{
    text-align: center;
    color: #666;
    padding: 40px;
    font-style: italic;
  }}
</style>
</head>
<body>
<h1>🌱 Savia · Conversaciones</h1>
<div class="meta">Últimos 500 mensajes · Generado {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC</div>
"""

    if not conversaciones:
        html += '<div class="empty">Sin conversaciones todavía.</div>'
    else:
        for telefono, msgs in conversaciones.items():
            html += f'<div class="conversacion"><div class="telefono">📱 {telefono}</div>'
            for m in msgs:
                badge = ""
                fecha = m.timestamp.date()
                if fecha == hoy:
                    badge = '<span class="badge">HOY</span>'
                elif fecha == ayer:
                    badge = '<span class="badge">AYER</span>'
                hora = m.timestamp.strftime("%d/%m %H:%M")
                rol_label = "Usuario" if m.role == "user" else "Savia"
                contenido = m.content.replace("<", "&lt;").replace(">", "&gt;")
                html += f"""
<div class="timestamp">{hora}{badge} · {rol_label}</div>
<div class="mensaje {m.role}">{contenido}</div>
"""
            html += "</div>"

    html += "</body></html>"
    return HTMLResponse(content=html)
