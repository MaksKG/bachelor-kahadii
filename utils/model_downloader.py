import os
import shutil
from dataclasses import dataclass
from typing import Iterable, Optional

from ultralytics import YOLO
from tqdm import tqdm


@dataclass(frozen=True)
class ModelSpec:
    key: str          
    weights: str      
    subdir: str      


class FS:
    @staticmethod
    def ensure_dir(path: str) -> None:
        os.makedirs(path, exist_ok=True)

    @staticmethod
    def exists(path: str) -> bool:
        return os.path.exists(path)

    @staticmethod
    def remove_if_exists(path: str) -> None:
        if os.path.isfile(path):
            os.remove(path)

    @staticmethod
    def copy(src: str, dst: str) -> None:
        shutil.copy2(src, dst)


class YoloWeightsResolver:
    def resolve(self, weights_name: str) -> str:
        model = YOLO(weights_name)  
        ckpt_path = getattr(model, "ckpt_path", None)

        if ckpt_path and os.path.isfile(ckpt_path):
            return os.path.abspath(ckpt_path)

        if os.path.isfile(weights_name):
            return os.path.abspath(weights_name)

        home = os.path.expanduser("~")
        candidates = [
            os.path.join(home, ".config", "Ultralytics", weights_name),
            os.path.join(home, ".cache", "Ultralytics", weights_name),
        ]
        for c in candidates:
            if os.path.isfile(c):
                return os.path.abspath(c)

        raise FileNotFoundError(
            f"Could not locate downloaded weights for: {weights_name}. "
            f"Try running once: YOLO('{weights_name}') and check Ultralytics cache."
        )


class ModelDownloader:
    def __init__(
        self,
        models_root: str = "models",
        *,
        overwrite: bool = False,
        resolver: Optional[YoloWeightsResolver] = None,
    ) -> None:
        self.models_root = models_root
        self.overwrite = overwrite
        self.resolver = resolver or YoloWeightsResolver()

        FS.ensure_dir(self.models_root)

    def download_many(self, specs: Iterable[ModelSpec]) -> list[str]:
        saved_paths: list[str] = []
        for spec in tqdm(list(specs), desc="Downloading YOLOv8 weights"):
            saved_paths.append(self.download_one(spec))
        return saved_paths

    def download_one(self, spec: ModelSpec) -> str:
        src_path = self.resolver.resolve(spec.weights)

        target_dir = os.path.join(self.models_root, spec.subdir)
        FS.ensure_dir(target_dir)

        target_path = os.path.join(target_dir, spec.weights)

        if FS.exists(target_path) and not self.overwrite:
            return target_path

        if self.overwrite:
            FS.remove_if_exists(target_path)

        FS.copy(src_path, target_path)
        if os.path.abspath(src_path) != os.path.abspath(target_path):
            FS.remove_if_exists(src_path)
        return target_path


class YoloModelPack:
    def __init__(self, size: str = "n") -> None:
        if size not in {"n", "s", "m", "l", "x"}:
            raise ValueError("size must be one of: n, s, m, l, x")
        self.size = size

    def detect(self) -> ModelSpec:
        return ModelSpec(key="detect", weights=f"yolov8{self.size}.pt", subdir="detect")

    def pose(self) -> ModelSpec:
        return ModelSpec(key="pose", weights=f"yolov8{self.size}-pose.pt", subdir="pose")

    def classify(self) -> ModelSpec:
        return ModelSpec(key="classify", weights=f"yolov8{self.size}-cls.pt", subdir="classify")

    def all(self) -> list[ModelSpec]:
        return [self.detect(), self.pose(), self.classify()]
