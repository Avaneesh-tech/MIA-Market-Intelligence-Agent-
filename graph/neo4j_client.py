from collections.abc import Callable
from typing import Any, TypeVar

from core.config import settings
from core.logger import logger

T = TypeVar("T")


class Neo4jUnavailableError(RuntimeError):
    pass


class Neo4jClient:
    def __init__(self) -> None:
        self._driver: Any | None = None
        if not settings.NEO4J_URI or not settings.NEO4J_PASSWORD:
            logger.warning("Neo4j is not configured; graph operations are disabled")
            return

        try:
            from neo4j import GraphDatabase

            self._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD),
            )
        except Exception as exc:
            logger.error("Failed to initialize Neo4j driver", error=str(exc))
            self._driver = None

    @property
    def is_available(self) -> bool:
        return self._driver is not None

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()

    def verify_connectivity(self) -> bool:
        if self._driver is None:
            return False
        try:
            self._driver.verify_connectivity()
            return True
        except Exception as exc:
            logger.error("Neo4j connectivity check failed", error=str(exc))
            return False

    def read(self, operation: Callable[[Any], T]) -> T:
        if self._driver is None:
            raise Neo4jUnavailableError("Neo4j is not configured")
        with self._driver.session(database=settings.NEO4J_DATABASE) as session:
            return session.execute_read(operation)

    def write(self, operation: Callable[[Any], T]) -> T:
        if self._driver is None:
            raise Neo4jUnavailableError("Neo4j is not configured")
        with self._driver.session(database=settings.NEO4J_DATABASE) as session:
            return session.execute_write(operation)
