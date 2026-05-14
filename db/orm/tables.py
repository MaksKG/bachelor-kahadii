from sqlalchemy import MetaData, Table, Column, Integer, DateTime, String, ForeignKey, CheckConstraint, CHAR
from sqlalchemy.sql import text as sa_text



class Tables:
    _metadata = MetaData()
    _cache: dict[str, Table] = {}

    @classmethod
    def metadata(cls) -> MetaData:
        return cls._metadata

    @classmethod
    def users(cls) -> Table:
        key = "public.users"
        if key in cls._cache:
            return cls._cache[key]
        t = Table(
            "users",
            cls._metadata,

            Column("id", Integer, primary_key=True, autoincrement=True),
            Column("username", String(100), nullable=False),
            Column("password", String(255), nullable=False),
            Column("email", String(255), nullable=False, unique=True),
            Column("update_date", DateTime(timezone=False), nullable=True),
            Column(
                "create_date",
                DateTime(timezone=False),
                nullable=False,
                server_default=sa_text("CURRENT_TIMESTAMP"),
            ),

            schema="public",
        )
        cls._cache[key] = t
        return t

    @classmethod
    def cameras(cls) -> Table:
        key = "public.cameras"
        if key in cls._cache:
            return cls._cache[key]
        t = Table(
            "cameras",
            cls._metadata,

            Column("id", Integer, primary_key=True, autoincrement=True),
            Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            Column("name", String(150), nullable=False),
            Column("host", String(255), nullable=False),
            Column("port", Integer, nullable=False),
            Column("username", String(150), nullable=False),
            Column("password", String(255), nullable=False),

            schema="public",
        )
        cls._cache[key] = t
        return t

    @classmethod
    def registration(cls) -> Table:
        key = "public.registration"
        if key in cls._cache:
            return cls._cache[key]
        t = Table(
            "registration",
            cls._metadata,

            Column("id", Integer, primary_key=True, autoincrement=True),
            Column("username", String(100), nullable=False),
            Column("password", String(255), nullable=False),
            Column("code", CHAR(8), nullable=False),
            Column("email", String(255), nullable=False, unique=True),
            Column("status", String(20), nullable=False),
            Column("exp_date", DateTime(timezone=False), nullable=True),
            Column(
                "create_date",
                DateTime(timezone=False),
                nullable=False,
                server_default=sa_text("CURRENT_TIMESTAMP"),
            ),

            CheckConstraint("status IN ('APPROVED', 'REJECTED', 'WAIT')", name="registration_status_check"),

            schema="public",
        )
        cls._cache[key] = t
        return t