"""WebSocket endpoint for real-time transaction feeds."""
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Set
import structlog

logger = structlog.get_logger()
router = APIRouter()

# In-memory connection manager
class ConnectionManager:
    def __init__(self):
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.add(ws)
        logger.info("ws_client_connected", total=len(self.active))

    def disconnect(self, ws: WebSocket):
        self.active.discard(ws)
        logger.info("ws_client_disconnected", total=len(self.active))

    async def broadcast(self, message: dict):
        dead = set()
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        self.active -= dead


manager = ConnectionManager()


@router.websocket("/transactions")
async def transaction_feed(ws: WebSocket):
    """Live feed of processed transactions."""
    await manager.connect(ws)
    try:
        while True:
            # Keep-alive ping every 30s
            await asyncio.sleep(30)
            await ws.send_json({"type": "ping"})
    except WebSocketDisconnect:
        manager.disconnect(ws)


async def broadcast_transaction(event: dict):
    """Called by transaction service after processing."""
    await manager.broadcast({"type": "transaction", "data": event})


async def broadcast_alert(event: dict):
    """Called when a fraud alert is generated."""
    await manager.broadcast({"type": "alert", "data": event})
