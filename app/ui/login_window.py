from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QApplication,
)
from PySide6.QtCore import Qt

from app.services.auth_service import AuthService


class LoginWindow(QDialog):

    def __init__(self, auth_service: AuthService) -> None:
        super().__init__()
        self.auth_service = auth_service
        self.user_data: dict | None = None

        self.setWindowTitle("Login")
        self.setFixedSize(480, 360)

        screen_geo = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen_geo.width() - self.width()) // 2,
            (screen_geo.height() - self.height()) // 2,
        )

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout()
        self.setLayout(layout)

        title = QLabel("YOLO Vision System")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #00FF88; font-size: 24px; font-weight: bold; margin-bottom: 4px;")
        layout.addWidget(title)

        subtitle = QLabel("Sign in to your account")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #888; font-size: 14px; margin-bottom: 16px;")
        layout.addWidget(subtitle)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Email")
        layout.addWidget(self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.returnPressed.connect(self._on_login)
        layout.addWidget(self.password_input)

        self.error_label = QLabel("")
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #FF4444; font-size: 12px;")
        layout.addWidget(self.error_label)

        self.login_btn = QPushButton("Sign In")
        self.login_btn.clicked.connect(self._on_login)
        layout.addWidget(self.login_btn)

        self.register_btn = QPushButton("Sign Up")
        self.register_btn.setStyleSheet(
            "background-color: transparent; color: #00FF88; "
            "border: 1px solid #00FF88; border-radius: 4px; "
            "padding: 10px; font-size: 14px; font-weight: bold;"
        )
        self.register_btn.clicked.connect(self._on_open_register)
        layout.addWidget(self.register_btn)

        layout.addStretch()

        self.setStyleSheet(self._stylesheet())

    def _on_login(self) -> None:
        email = self.email_input.text().strip()
        password = self.password_input.text()

        if not email or not password:
            self.error_label.setText("Please fill in all fields")
            return

        try:
            user, message = self.auth_service.login(email=email, password=password)
        except Exception as e:
            self.error_label.setText(f"Connection error: {e}")
            return

        if user is None:
            self.error_label.setText(message)
        else:
            self.user_data = user
            self.accept()

    def _on_open_register(self) -> None:
        from app.ui.register_window import RegisterWindow

        reg = RegisterWindow(self.auth_service)
        reg.exec()

    @staticmethod
    def _stylesheet() -> str:
        return """
            QDialog { background-color: #222; }
            QLabel { color: #CCC; }
            QLineEdit {
                background-color: #333; color: #FFF;
                border: 1px solid #555; border-radius: 4px;
                padding: 8px; font-size: 14px;
            }
            QLineEdit:focus { border-color: #00FF88; }
            QPushButton {
                background-color: #00FF88; color: #222;
                border: none; border-radius: 4px;
                padding: 10px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #00CC6A; }
            QPushButton:disabled { background-color: #555; color: #888; }
        """
