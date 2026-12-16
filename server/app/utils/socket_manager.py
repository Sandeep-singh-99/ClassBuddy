import asyncio
import json
from typing import List, Dict
from fastapi import WebSocket
from app.core.logger import logger
from app.dependencies.redis_async_client import redis_async_client


class ConnectionManager:
    def __init__(self):
        # group_id -> list of local WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Single PubSub instance for this manager
        self.pubsub = redis_async_client.pubsub()
        self.listen_task = None
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, group_id: str):
        """Accepts a WebSocket connection and ensures Redis subscription."""
        await websocket.accept()

        async with self._lock:
            if group_id not in self.active_connections:
                self.active_connections[group_id] = []
                # Subscribe to the specific group channel
                await self.pubsub.subscribe(f"chat:{group_id}")
                logger.info(f"Subscribed to Redis channel: chat:{group_id}")

            self.active_connections[group_id].append(websocket)

    async def disconnect(self, websocket: WebSocket, group_id: str):
        """Removes a WebSocket connection and cleans up Redis subscription if empty."""
        async with self._lock:
            conns = self.active_connections.get(group_id)
            if not conns:
                return
            if websocket in conns:
                conns.remove(websocket)

            if not conns:
                del self.active_connections[group_id]
                await self._safe_unsubscribe(group_id)

    async def _safe_unsubscribe(self, group_id: str):
        try:
            await self.pubsub.unsubscribe(f"chat:{group_id}")
            logger.info(f"Unsubscribed from Redis channel: chat:{group_id}")
        except Exception as e:
            logger.warning(f"Error unsubscribing from chat:{group_id}: {e}")

    async def broadcast(self, message: dict, group_id: str):
        """
        Publishes a message to the Redis channel.
        The local listener will pick this up and send it to all local clients.
        """
        try:
            await redis_async_client.publish(f"chat:{group_id}", json.dumps(message))
        except Exception as e:
            logger.error(f"Error publishing to Redis: {e}")

    async def start_listener(self):
        """Starts the background Redis listener task."""
        if self.listen_task is None or self.listen_task.done():
            self.listen_task = asyncio.create_task(self.listen_to_redis())
            logger.info("Redis listener started.")

    async def stop_listener(self):
        """Cancels the background Redis listener task."""
        if self.listen_task:
            self.listen_task.cancel()
            try:
                await self.listen_task
            except asyncio.CancelledError:
                pass
            self.listen_task = None
            logger.info("Redis listener stopped.")

    async def _reset_pubsub_and_resubscribe(self):
        """Recreates the Redis PubSub object and resubscribes to all active groups."""
        async with self._lock:
            try:
                await self.pubsub.close()
            except Exception:
                pass
            self.pubsub = redis_async_client.pubsub()
            channels = [f"chat:{gid}" for gid in self.active_connections.keys()]
            if channels:
                await self.pubsub.subscribe(*channels)
                logger.info(f"Resubscribed to {len(channels)} Redis chat channels.")

    async def listen_to_redis(self):
        """
        Continuously listens for messages on subscribed Redis channels
        and broadcasts them to local WebSockets.
        """
        logger.info("Listening to Redis Pub/Sub...")
        while True:
            try:
                async for message in self.pubsub.listen():
                    if message["type"] == "message":
                        channel = message["channel"]
                        if isinstance(channel, bytes):
                            channel = channel.decode("utf-8")
                        if ":" in channel:
                            group_id = channel.split(":", 1)[1]
                            if group_id in self.active_connections:
                                try:
                                    data = json.loads(message["data"])
                                    for connection in list(
                                        self.active_connections.get(group_id, [])
                                    ):
                                        try:
                                            await connection.send_json(data)
                                        except Exception as e:
                                            logger.warning(f"Evicting dead WebSocket in {group_id}: {e}")
                                            await self.disconnect(connection, group_id)
                                except json.JSONDecodeError:
                                    logger.warning("Error decoding Redis message JSON")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"Redis listener error: {e}. Reconnecting in 5 seconds...")
                await asyncio.sleep(5)
                try:
                    await self._reset_pubsub_and_resubscribe()
                except Exception as resub_err:
                    logger.error(f"Failed to resubscribe Redis pubsub: {resub_err}")

            try:
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break


manager = ConnectionManager()
