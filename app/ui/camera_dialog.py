from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QApplication,
)
from PySide6.QtCore import Qt

from app.services.auth_service import AuthService


class CameraDialog(QDialog):

    def __init__(self, auth_service: AuthService, user_id: int) -> None:
        super().__init__()
        self.auth_service = auth_service
        self.user_id = user_id

        self.setWindowTitle("Add Camera")
        self.setFixedSize(420, 400)

        screen_geo = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen_geo.width() - self.width()) // 2,
            (screen_geo.height() - self.height()) // 2,
        )

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout()
        self.setLayout(layout)

        title = QLabel("Add IP Camera")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #00FF88; font-size: 20px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Camera Name")
        layout.addWidget(self.name_input)

        self.host_input = QLineEdit()
        self.host_input.setPlaceholderText("Host (e.g. 192.168.1.100)")
        layout.addWidget(self.host_input)

        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("Port (e.g. 554)")
        layout.addWidget(self.port_input)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)
        self.message_label.setStyleSheet("color: #FF4444; font-size: 12px;")
        layout.addWidget(self.message_label)

        btn_layout = QHBoxLayout()

        self.add_btn = QPushButton("Add")
        self.add_btn.clicked.connect(self._on_add)
        btn_layout.addWidget(self.add_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setStyleSheet(
            "background-color: #555; color: #CCC; border: none; "
            "border-radius: 4px; padding: 10px; font-size: 14px;"
        )
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()

        self.setStyleSheet(self._stylesheet())

    def _on_add(self) -> None:
        name = self.name_input.text().strip()
        host = self.host_input.text().strip()
        port_text = self.port_input.text().strip()
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not name or not host or not port_text or not username or not password:
            self.message_label.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.message_label.setText("Please fill in all fields")
            return

        try:
            port = int(port_text)
        except ValueError:
            self.message_label.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.message_label.setText("Port must be a number")
            return

        try:
            success, message = self.auth_service.register_camera(
                user_id=self.user_id,
                name=name,
                host=host,
                port=port,
                username=username,
                password=password,
            )
        except Exception as e:
            self.message_label.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.message_label.setText(f"Connection error: {e}")
            return

        if success:
            self.accept()
        else:
            self.message_label.setStyleSheet("color: #FF4444; font-size: 12px;")
            self.message_label.setText(message)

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
