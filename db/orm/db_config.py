from app.settings import settings


class DbConfig:
    def __init__(self):
        self.pg_user = settings.DB_USER
        self.pg_password = settings.DB_PASSWORD
        self.pg_host = settings.DB_HOST
        self.pg_port = settings.DB_PORT

        if not self.pg_user or not self.pg_host:
            raise RuntimeError("DB_USER / DB_HOST are not set in .env")

    def build_dsn(self) -> str:
        if not self.pg_password:
            raise RuntimeError("DB password is empty (check DB_PASSWORD in .env)")

        return (
            f"postgresql+psycopg2://{self.pg_user}:{self.pg_password}"
            f"@{self.pg_host}:{self.pg_port}/yolo"
        )
