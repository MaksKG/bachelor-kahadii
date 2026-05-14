from datetime import datetime, timedelta

import bcrypt

from db.orm.orm import ORM
from db.orm.tables import Tables
from app.services.email_service import EmailService


class AuthService:

    def __init__(self) -> None:
        self.users_orm = ORM(table=Tables.users()).cluster()
        self.reg_orm = ORM(table=Tables.registration()).cluster()
        self.cameras_orm = ORM(table=Tables.cameras()).cluster()
        self.email_service = EmailService()

    @staticmethod
    def _hash_password(password: str) -> str:
        return bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

    @staticmethod
    def _verify_password(password: str, hashed: str) -> bool:
        return bcrypt.checkpw(
            password.encode("utf-8"), hashed.encode("utf-8")
        )

    def register(self, *, username: str, email: str, password: str) -> tuple[bool, str]:
        users_table = Tables.users()
        stmt = self.users_orm.select().where(users_table.c.email == email)
        if self.users_orm.fetch_one(stmt) is not None:
            return False, "Email is already registered"

        reg_table = Tables.registration()
        stmt = self.reg_orm.select().where(
            (reg_table.c.email == email) & (reg_table.c.status == "WAIT")
        )
        existing_reg = self.reg_orm.fetch_one(stmt)

        code = self.email_service.generate_code()
        hashed_password = self._hash_password(password)
        exp_date = datetime.now() + timedelta(minutes=10)

        if existing_reg is not None:
            stmt = self.reg_orm.update().where(
                reg_table.c.id == existing_reg["id"]
            ).values(
                username=username,
                password=hashed_password,
                code=code,
                exp_date=exp_date,
            )
            self.reg_orm.execute(stmt)
        else:
            stmt = self.reg_orm.insert().values(
                username=username,
                password=hashed_password,
                code=code,
                email=email,
                status="WAIT",
                exp_date=exp_date,
            )
            self.reg_orm.execute(stmt)

        sent = self.email_service.send_verification_email(
            recipient_email=email, code=code
        )
        if not sent:
            return False, "Failed to send verification email"

        return True, "Verification code sent to your email"

    def confirm_registration(self, *, email: str, code: str) -> tuple[bool, str]:
        reg_table = Tables.registration()

        stmt = self.reg_orm.select().where(
            (reg_table.c.email == email) & (reg_table.c.status == "WAIT")
        )
        reg_row = self.reg_orm.fetch_one(stmt)

        if reg_row is None:
            return False, "No pending registration found for this email"

        if reg_row["code"].strip() != code.strip():
            return False, "Invalid verification code"

        if reg_row["exp_date"] is None or datetime.now() > reg_row["exp_date"]:
            return False, "Verification code has expired"

        stmt = self.users_orm.insert().values(
            username=reg_row["username"],
            password=reg_row["password"],
            email=reg_row["email"],
        )
        self.users_orm.execute(stmt)

        stmt = self.reg_orm.update().where(
            reg_table.c.id == reg_row["id"]
        ).values(status="APPROVED")
        self.reg_orm.execute(stmt)

        return True, "Registration confirmed successfully"

    def login(self, *, email: str, password: str) -> tuple[dict | None, str]:
        users_table = Tables.users()
        stmt = self.users_orm.select().where(users_table.c.email == email)
        user = self.users_orm.fetch_one(stmt)

        if user is None:
            return None, "Invalid email or password"

        if not self._verify_password(password, user["password"]):
            return None, "Invalid email or password"

        return user, "Login successful"

    def register_camera(
        self,
        *,
        user_id: int,
        name: str,
        host: str,
        port: int,
        username: str,
        password: str,
    ) -> tuple[bool, str]:
        stmt = self.cameras_orm.insert().values(
            user_id=user_id,
            name=name,
            host=host,
            port=port,
            username=username,
            password=password,
        )
        rows_affected = self.cameras_orm.execute(stmt)
        if rows_affected == 0:
            return False, "Failed to register camera"

        return True, "Camera registered successfully"

    def get_user_cameras(self, *, user_id: int) -> list[dict]:
        cameras_table = Tables.cameras()
        stmt = self.cameras_orm.select().where(cameras_table.c.user_id == user_id)
        return self.cameras_orm.fetch_all(stmt)
