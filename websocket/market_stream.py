from typing import Any

from fastapi import WebSocket


class MarketStreamManager:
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

    async def publish_portfolio_impact(self, payload: dict[str, Any]) -> None:
        await self.broadcast({"type": "portfolio_impact", "payload": payload})


market_stream_manager = MarketStreamManager()
