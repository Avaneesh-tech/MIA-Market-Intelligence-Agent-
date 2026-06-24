from typing import Any

from fastapi import WebSocket


class IntelligenceStreamManager:
    def __init__(self) -> None:
        self.active_connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)

    async def publish_event(self, payload: dict[str, Any]) -> None:
        await self.broadcast({"type": "event", "payload": payload})

    async def publish_theme_change(self, payload: dict[str, Any]) -> None:
        await self.broadcast({"type": "theme_change", "payload": payload})

    async def publish_alert(self, payload: dict[str, Any]) -> None:
        await self.broadcast({"type": "alert", "payload": payload})


intelligence_stream_manager = IntelligenceStreamManager()
