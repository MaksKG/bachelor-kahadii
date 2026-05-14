import os


class ModelPaths:
    @staticmethod
    def get(model_name: str) -> str | None:
        paths = {
            "Pose": os.path.join("models", "pose", "yolov8n-pose.pt"),
            "Detection": os.path.join("models", "detect", "yolov8n.pt"),
            "Classification": os.path.join("models", "classify", "yolov8n-cls.pt"),
        }
        return paths.get(model_name)

    @staticmethod
    def all_names() -> list[str]:
        return ["Pose", "Detection", "Classification"]
