import threading

from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QStackedWidget,
    QApplication,
)
from PySide6.QtCore import Qt, Signal, QTimer

from app.services.auth_service import AuthService


class RegisterWindow(QDialog):

    register_result = Signal(bool, str)

    def __init__(self, auth_service: AuthService) -> None:
        super().__init__()
        self.auth_service = auth_service
        self.pending_email = ""

        self.setWindowTitle("Sign Up")
        self.setFixedSize(480, 420)

        screen_geo = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen_geo.width() - self.width()) // 2,
            (screen_geo.height() - self.height()) // 2,
        )

        self.register_result.connect(self._on_register_result)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout()
        self.setLayout(layout)

        title = QLabel("Sign Up")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #00FF88; font-size: 22px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)

        self.stacked = QStackedWidget()

        page0 = QWidget()
        page0_layout = QVBoxLayout()
        page0.setLayout(page0_layout)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        page0_layout.addWidget(self.username_input)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Email")
        page0_layout.addWidget(self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        page0_layout.addWidget(self.password_input)

        self.step1_message = QLabel("")
        self.step1_message.setWordWrap(True)
        self.step1_message.setStyleSheet("color: #FF4444; font-size: 12px;")
        page0_layout.addWidget(self.step1_message)

        self.send_code_btn = QPushButton("Send Code")
        self.send_code_btn.clicked.connect(self._on_send_code)
        page0_layout.addWidget(self.send_code_btn)

        page0_layout.addStretch()
        self.stacked.addWidget(page0)

        page1 = QWidget()
        page1_layout = QVBoxLayout()
        page1.setLayout(page1_layout)

        info_label = QLabel("Verification code sent to your email")
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setStyleSheet("color: #00FF88; font-size: 14px; margin-bottom: 10px;")
        page1_layout.addWidget(info_label)

        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("Verification Code")
        self.code_input.setMaxLength(8)
        page1_layout.addWidget(self.code_input)

        self.step2_message = QLabel("")
        self.step2_message.setWordWrap(True)
        self.step2_message.setStyleSheet("color: #FF4444; font-size: 12px;")
        page1_layout.addWidget(self.step2_message)

        self.confirm_btn = QPushButton("Confirm")
        self.confirm_btn.clicked.connect(self._on_confirm)
        page1_layout.addWidget(self.confirm_btn)

        self.back_btn = QPushButton("Back")
        self.back_btn.setStyleSheet(
            "background-color: #555; color: #CCC; border: none; "
            "border-radius: 4px; padding: 10px; font-size: 14px;"
        )
        self.back_btn.clicked.connect(self._on_back_to_step1)
        page1_layout.addWidget(self.back_btn)

        page1_layout.addStretch()
        self.stacked.addWidget(page1)

        self.stacked.setCurrentIndex(0)
        layout.addWidget(self.stacked)

        self.setStyleSheet(self._stylesheet())

    def _on_send_code(self) -> None:
        username = self.username_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()

        if not username or not email or not password:
            self.step1_message.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.step1_message.setText("Please fill in all fields")
            return

        self.pending_email = email
        self.send_code_btn.setEnabled(False)
        self.send_code_btn.setText("Sending...")
        self.step1_message.setText("")

        thread = threading.Thread(
            target=self._register_thread,
            args=(username, email, password),
            daemon=True,
        )
        thread.start()

    def _register_thread(self, username: str, email: str, password: str) -> None:
        try:
            success, message = self.auth_service.register(
                username=username, email=email, password=password
            )
        except Exception as e:
            success, message = False, f"Connection error: {e}"
        self.register_result.emit(success, message)

    def _on_register_result(self, success: bool, message: str) -> None:
        self.send_code_btn.setEnabled(True)
        self.send_code_btn.setText("Send Code")

        if success:
            self.stacked.setCurrentIndex(1)
        else:
            self.step1_message.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.step1_message.setText(message)

    def _on_confirm(self) -> None:
        code = self.code_input.text().strip()
        if not code:
            self.step2_message.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.step2_message.setText("Please enter the verification code")
            return

        try:
            success, message = self.auth_service.confirm_registration(
                email=self.pending_email, code=code
            )
        except Exception as e:
            success, message = False, f"Connection error: {e}"

        if success:
            self.step2_message.setStyleSheet("color: #00FF88; font-size: 12px;")
            self.step2_message.setText(message)
            self.confirm_btn.setEnabled(False)
            self.back_btn.setEnabled(False)
            QTimer.singleShot(1500, self.accept)
        else:
            self.step2_message.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.step2_message.setText(message)

    def _on_back_to_step1(self) -> None:
        self.stacked.setCurrentIndex(0)
        self.step2_message.setText("")
        self.code_input.clear()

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
