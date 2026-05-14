import sys
import os
import gc
import cv2
import threading
import time
from datetime import datetime
from ultralytics import YOLO
import torch

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QComboBox,
    QPushButton,
    QDialog,
    QHBoxLayout,
    QVBoxLayout,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap

from utils.telemetry import VramMonitor
from utils.model_paths import ModelPaths
from utils.person_logger import PersonLogger
from utils.video_recorder import VideoRecorder
from utils.pose_classifier import PoseClassifier


class CameraWorker:
    def __init__(self):
        self.cap = None
        self.running = False
        self.frame = None
        self.thread = None
        self.lock = threading.Lock()

    def start(self, source) -> None:
        self.running = False
        self.frame = None
        self.thread = threading.Thread(
            target=self._open_and_loop, args=(source,), daemon=True
        )
        self.thread.start()

    def _open_and_loop(self, source) -> None:
        old_cap = self.cap

        if isinstance(source, str):
            new_cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        else:
            new_cap = cv2.VideoCapture(int(source))

        if old_cap is not None:
            old_cap.release()

        if not new_cap.isOpened():
            print(f"Cannot open source: {source}")
            new_cap.release()
            return

        with self.lock:
            self.cap = new_cap
            self.running = True

        while self.running:
            ret, frame = new_cap.read()
            if ret:
                self.frame = frame
            else:
                time.sleep(0.05)

    def stop(self) -> None:
        self.running = False

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

        with self.lock:
            if self.cap:
                self.cap.release()
                self.cap = None


class MainWindow(QMainWindow):
    def __init__(self, user_data: dict | None = None, auth_service=None):
        super().__init__()
        self.user_data = user_data
        self.auth_service = auth_service
        self.logged_out = False
        self.setWindowTitle("YOLO Vision System")
        self.setMinimumSize(1920, 1080)

        self.current_model_name = "None"
        self.model = None
        self.combo_mode = False
        self.models_cache = {
            "Pose": None,
            "Detection": None,
            "Classification": None,
        }
        self.device = 0
        self.half = False
        self._combo_start_time: float | None = None
        self.person_logger = PersonLogger()
        self.video_recorder = VideoRecorder()
        self.pose_classifier = PoseClassifier()
        self._fps = 0.0
        self._fps_frame_count = 0
        self._fps_last_time = time.time()

        self.camera_worker = CameraWorker()
        self.vram_monitor = VramMonitor()
        self.vram_monitor.start()

        self._build_ui()
        self._load_cameras()

        self.timer = QTimer()
        self.timer.timeout.connect(self._update_ui)
        self.timer.start(30)

    def _change_model(self, text: str) -> None:
        print(f"Switching model to: {text}")
        self.current_model_name = text

        if text == "None":
            self.combo_mode = False
            self._combo_start_time = None
            self.person_logger.reset()
            self.video_recorder.stop()
            self.model = None
            self._unload_all_models()
            return

        if text == "Classification":
            self.combo_mode = True
            self._combo_start_time = time.time()
            self.video_recorder.start()
            self.model = None
            self.models_cache["Classification"] = None
            self._ensure_model_loaded("Pose")
            self._ensure_model_loaded("Detection")
            return

        if text not in self.models_cache:
            self.combo_mode = False
            self._combo_start_time = None
            self.person_logger.reset()
            self.video_recorder.stop()
            self.model = None
            return

        self.combo_mode = False
        self._combo_start_time = None
        self.person_logger.reset()
        self.video_recorder.stop()
        self._unload_other_models(keep=text)

        if self.models_cache[text] is None:
            path = ModelPaths.get(text)
            if path is None:
                self.model = None
                return

            try:
                self.models_cache[text] = YOLO(path)
            except Exception as e:
                print("Model load error:", e)
                self.models_cache[text] = None
                self.model = None
                return

        self.model = self.models_cache[text]

    def _ensure_model_loaded(self, name: str) -> None:
        if self.models_cache.get(name) is not None:
            return
        path = ModelPaths.get(name)
        if path is None:
            return
        try:
            self.models_cache[name] = YOLO(path)
        except Exception as e:
            print(f"Model load error ({name}): {e}")

    def _unload_all_models(self):
        for key in self.models_cache:
            self.models_cache[key] = None
        self._clear_gpu_memory()

    def _unload_other_models(self, keep):
        for key in self.models_cache:
            if key != keep:
                self.models_cache[key] = None
        self._clear_gpu_memory()

    def _clear_gpu_memory(self):
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout()
        central.setLayout(main_layout)

        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("background-color: black;")
        self.video_label.setMinimumSize(700, 500)

        side_layout = QVBoxLayout()

        self.camera_selector = QComboBox()
        self.camera_selector.currentIndexChanged.connect(self._change_camera)
        self.camera_selector.setFixedWidth(220)

        self.add_camera_btn = QPushButton("+ Add Camera")
        self.add_camera_btn.setStyleSheet(
            "background-color: transparent; color: #00FF88; "
            "border: 1px solid #00FF88; border-radius: 4px; "
            "padding: 6px; font-size: 12px; font-weight: bold;"
        )
        self.add_camera_btn.setFixedWidth(220)
        self.add_camera_btn.clicked.connect(self._on_add_camera)

        self.model_selector = QComboBox()
        self.model_selector.currentTextChanged.connect(self._change_model)

        self.model_selector.addItem("None")
        self.model_selector.addItem("Pose")
        self.model_selector.addItem("Detection")
        self.model_selector.addItem("Classification")
        self.model_selector.setFixedWidth(220)

        side_layout.addWidget(self.camera_selector)
        side_layout.addWidget(self.add_camera_btn)
        side_layout.addWidget(self.model_selector)
        side_layout.addStretch()

        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setStyleSheet(
            "background-color: transparent; color: #FF4444; "
            "border: 1px solid #FF4444; border-radius: 4px; "
            "padding: 6px; font-size: 12px; font-weight: bold;"
        )
        self.logout_btn.setFixedWidth(220)
        self.logout_btn.clicked.connect(self._on_logout)
        side_layout.addWidget(self.logout_btn)

        self.stats_label = QLabel("GPU Stats loading...")
        self.stats_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.stats_label.setStyleSheet(
            "background-color: #222; color: #00FF88; padding: 10px;"
        )
        self.stats_label.setFixedWidth(300)

        main_layout.addWidget(self.video_label)
        main_layout.addLayout(side_layout)
        main_layout.addWidget(self.stats_label)

    @staticmethod
    def _detect_local_cameras() -> list[dict]:
        prev = os.environ.get("OPENCV_LOG_LEVEL", "")
        os.environ["OPENCV_LOG_LEVEL"] = "SILENT"
        cameras = []
        for i in range(4):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                cameras.append({"name": f"Local Camera {i}", "source": i})
                cap.release()
        if prev:
            os.environ["OPENCV_LOG_LEVEL"] = prev
        else:
            os.environ.pop("OPENCV_LOG_LEVEL", None)
        return cameras

    def _load_cameras(self) -> None:
        self.camera_selector.blockSignals(True)
        self.camera_selector.clear()

        local_cameras = self._detect_local_cameras()
        for cam in local_cameras:
            self.camera_selector.addItem(cam["name"])
            idx = self.camera_selector.count() - 1
            self.camera_selector.setItemData(idx, {"type": "local", "source": cam["source"]})

        if self.auth_service and self.user_data:
            try:
                db_cameras = self.auth_service.get_user_cameras(user_id=self.user_data["id"])
            except Exception:
                db_cameras = []
            for cam in db_cameras:
                self.camera_selector.addItem(cam["name"])
                idx = self.camera_selector.count() - 1
                self.camera_selector.setItemData(idx, {
                    "type": "ip",
                    "id": cam["id"],
                    "host": cam["host"],
                    "port": cam["port"],
                    "username": cam["username"],
                    "password": cam["password"],
                })

        self.camera_selector.blockSignals(False)

        if self.camera_selector.count() > 0:
            self.camera_selector.setCurrentIndex(0)
            self._change_camera(0)

    def _change_camera(self, index):
        if index < 0:
            return
        data = self.camera_selector.itemData(index)
        if data is None:
            return
        if data["type"] == "local":
            self.camera_worker.start(data["source"])
        elif data["type"] == "ip":
            url = f"rtsp://{data['username']}:{data['password']}@{data['host']}:{data['port']}/stream1"
            self.camera_worker.start(url)

    def _on_add_camera(self):
        from app.ui.camera_dialog import CameraDialog

        if not self.auth_service or not self.user_data:
            return
        dialog = CameraDialog(self.auth_service, self.user_data["id"])
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_cameras()

    def _draw_person_labels(self, frame, result) -> None:
        if result.boxes is None or result.keypoints is None:
            return
        for idx, box in enumerate(result.boxes):
            kp_xy = result.keypoints.xy[idx]
            kp_conf = result.keypoints.conf[idx]
            activity = self.pose_classifier.classify(kp_xy, kp_conf)
            x1, y1 = int(box.xyxy[0][0]), int(box.xyxy[0][1])
            cv2.putText(
                frame, f"#{idx + 1} {activity}", (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2, cv2.LINE_AA
            )
            self.person_logger.update(idx, activity)

    def _run_combo_inference(self, frame) -> any:
        processed = frame
        detect_model = self.models_cache.get("Detection")
        pose_model = self.models_cache.get("Pose")
        predict_kwargs = dict(verbose=False, device=self.device, conf=0.5, half=self.half)

        if detect_model is not None:
            non_person_classes = list(range(1, 80))
            detect_results = detect_model.predict(frame, **predict_kwargs, classes=non_person_classes)
            processed = detect_results[0].plot()

        if pose_model is not None:
            pose_results = pose_model.predict(frame, **predict_kwargs)
            processed = pose_results[0].plot(img=processed, labels=False)
            self._draw_person_labels(processed, pose_results[0])

        return processed

    def _update_ui(self) -> None:
        frame = self.camera_worker.frame
        if frame is not None:

            processed = frame

            if self.combo_mode:
                try:
                    processed = self._run_combo_inference(frame)
                    self.video_recorder.write(processed)
                except Exception as e:
                    print("Combo inference error:", e)

            elif self.model is not None:
                try:
                    results = self.model.predict(
                        frame,
                        verbose=False,
                        device=self.device,
                        conf=0.5,
                        half=self.half
                    )
                    processed = results[0].plot()
                except Exception as e:
                    print("Inference error:", e)

            rgb = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytes_per_line = ch * w
            qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)

            pixmap = QPixmap.fromImage(qimg)
            scaled = pixmap.scaled(
                self.video_label.width(),
                self.video_label.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )

            self.video_label.setPixmap(scaled)

        self._fps_frame_count += 1
        elapsed = time.time() - self._fps_last_time
        if elapsed >= 1.0:
            self._fps = self._fps_frame_count / elapsed
            self._fps_frame_count = 0
            self._fps_last_time = time.time()

        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.stats_label.setText(f"{current_time}\nFPS: {self._fps:.1f}\n{self.vram_monitor.text}")

    def _on_logout(self):
        self.logged_out = True
        self.close()

    def closeEvent(self, event):
        self.camera_worker.stop()
        self.vram_monitor.stop()
        self.video_recorder.stop()
        self.model = None
        self._unload_all_models()
        event.accept()


def run_ui():
    app = QApplication(sys.argv)

    from app.services.auth_service import AuthService
    from app.ui.login_window import LoginWindow

    auth_service = AuthService()

    while True:
        login = LoginWindow(auth_service)
        if login.exec() != QDialog.DialogCode.Accepted:
            break

        window = MainWindow(user_data=login.user_data, auth_service=auth_service)
        window.show()
        app.exec()

        if not window.logged_out:
            break

    sys.exit(0)


if __name__ == "__main__":
    run_ui()
