import smtplib
import string
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.settings import settings


class EmailService:

    def __init__(self) -> None:
        self.smtp_host = "smtp.gmail.com"
        self.smtp_port = 587
        self.sender_email = settings.SMTP_EMAIL
        self.sender_password = settings.SMTP_PASSWORD
        self.code_length = 8
        self.code_alphabet = string.ascii_uppercase + string.digits

    def generate_code(self) -> str:
        return "".join(random.choices(self.code_alphabet, k=self.code_length))

    def send_verification_email(self, *, recipient_email: str, code: str) -> bool:
        if not self.sender_email or not self.sender_password:
            raise RuntimeError("SMTP_EMAIL / SMTP_PASSWORD are not set in .env")

        message = MIMEMultipart()
        message["From"] = self.sender_email
        message["To"] = recipient_email
        message["Subject"] = "Your verification code"

        body = f"Your verification code is: {code}\n\nThis code expires in 10 minutes."
        message.attach(MIMEText(body, "plain"))

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(message)
            return True
        except smtplib.SMTPException:
            return False
