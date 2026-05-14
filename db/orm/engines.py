from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from db.orm.db_config import DbConfig


class EngineFactory:
    def __init__(self):
        self.cfg = DbConfig()
        self._engine: Engine | None = None

    def get_engine(self) -> Engine:
        if self._engine is not None:
            return self._engine

        dsn = self.cfg.build_dsn()
        self._engine = create_engine(
            dsn,
            pool_pre_ping=True,
            future=True,
        )
        return self._engine
