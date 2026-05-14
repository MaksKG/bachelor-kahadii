from sqlalchemy import select as sa_select, insert as sa_insert, update as sa_update, delete as sa_delete
from sqlalchemy.engine import Engine
from sqlalchemy.sql import Select, Insert, Update, Delete
from db.orm.engines import EngineFactory


class ORM:
    def __init__(self, *, table):
        self.table = table
        self._engine_factory = EngineFactory()
        self._engine: Engine | None = None

    def cluster(self) -> "ORM":
        self._engine = self._engine_factory.get_engine()
        return self

    def _ensure_engine(self) -> Engine:
        if self._engine is None:
            self.cluster()
        return self._engine

    def select(self, *columns) -> Select:
        if columns:
            return sa_select(*columns)
        return sa_select(self.table)

    def insert(self) -> Insert:
        return sa_insert(self.table)

    def update(self) -> Update:
        return sa_update(self.table)

    def delete(self) -> Delete:
        return sa_delete(self.table)

    def fetch_all(self, stmt, params: dict | None = None) -> list[dict]:
        engine = self._ensure_engine()
        params = params or {}
        with engine.connect() as conn:
            result = conn.execute(stmt, params)
            return [dict(r) for r in result.mappings().all()]

    def fetch_one(self, stmt, params: dict | None = None) -> dict | None:
        engine = self._ensure_engine()
        params = params or {}
        with engine.connect() as conn:
            result = conn.execute(stmt, params)
            row = result.mappings().first()
            return dict(row) if row else None

    def execute(self, stmt, params: dict | None = None) -> int:
        engine = self._ensure_engine()
        params = params or {}
        with engine.begin() as conn:
            result = conn.execute(stmt, params)
            return int(result.rowcount or 0)
