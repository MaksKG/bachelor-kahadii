import math
import torch


class PoseClassifier:
    def __init__(
        self,
        conf_thresh: float = 0.3,
        stand_ratio: float = 0.25,
        head_idle_ratio: float = -0.25,
        ear_angle_thresh: float = 15.0,
        elbow_idle_thresh: float = 80.0,
    ):
        self.conf_thresh = conf_thresh
        self.stand_ratio = stand_ratio
        self.head_idle_ratio = head_idle_ratio
        self.ear_angle_thresh = ear_angle_thresh
        self.elbow_idle_thresh = elbow_idle_thresh

        self.nose = 0
        self.l_ear, self.r_ear = 3, 4
        self.l_shoulder, self.r_shoulder = 5, 6
        self.l_elbow, self.r_elbow = 7, 8
        self.l_wrist, self.r_wrist = 9, 10
        self.l_hip, self.r_hip = 11, 12
        self.l_knee, self.r_knee = 13, 14

    def classify(self, kp_xy: torch.Tensor, kp_conf: torch.Tensor) -> str:
        shoulder_y = self._avg_y(kp_xy, kp_conf, [self.l_shoulder, self.r_shoulder])
        hip_y = self._avg_y(kp_xy, kp_conf, [self.l_hip, self.r_hip])

        if shoulder_y is None or hip_y is None:
            return "unknown"

        torso_h = hip_y - shoulder_y
        if torso_h <= 0:
            return "unknown"

        knee_y = self._avg_y(kp_xy, kp_conf, [self.l_knee, self.r_knee])
        if knee_y is not None and (knee_y - hip_y) / torso_h > self.stand_ratio:
            return "standing"

        nose_y = self._avg_y(kp_xy, kp_conf, [self.nose])
        if nose_y is not None and (nose_y - shoulder_y) / torso_h >= self.head_idle_ratio:
            return "sitting"

        for ear_idx, shldr_idx in [(self.l_ear, self.l_shoulder), (self.r_ear, self.r_shoulder)]:
            angle = self._ear_angle(kp_xy, kp_conf, ear_idx, shldr_idx)
            if angle is not None and angle > self.ear_angle_thresh:
                return "sitting"

        l_angle = self._joint_angle(kp_xy, kp_conf, self.l_shoulder, self.l_elbow, self.l_wrist)
        r_angle = self._joint_angle(kp_xy, kp_conf, self.r_shoulder, self.r_elbow, self.r_wrist)
        elbow_angles = [a for a in [l_angle, r_angle] if a is not None]
        if len(elbow_angles) == 2 and max(elbow_angles) < self.elbow_idle_thresh:
            return "sitting"

        return "working"

    def _ear_angle(
        self, kp_xy: torch.Tensor, kp_conf: torch.Tensor, ear_idx: int, shldr_idx: int
    ) -> float | None:
        if kp_conf[ear_idx].item() < self.conf_thresh or kp_conf[shldr_idx].item() < self.conf_thresh:
            return None
        dx = kp_xy[ear_idx, 0].item() - kp_xy[shldr_idx, 0].item()
        dy = kp_xy[ear_idx, 1].item() - kp_xy[shldr_idx, 1].item()
        return math.degrees(math.atan2(abs(dx), abs(dy))) if dy != 0 else 90.0

    def _joint_angle(
        self,
        kp_xy: torch.Tensor,
        kp_conf: torch.Tensor,
        idx_a: int,
        idx_b: int,
        idx_c: int,
    ) -> float | None:
        if any(kp_conf[i].item() < self.conf_thresh for i in [idx_a, idx_b, idx_c]):
            return None
        ax, ay = kp_xy[idx_a, 0].item(), kp_xy[idx_a, 1].item()
        bx, by = kp_xy[idx_b, 0].item(), kp_xy[idx_b, 1].item()
        cx, cy = kp_xy[idx_c, 0].item(), kp_xy[idx_c, 1].item()
        v1 = (ax - bx, ay - by)
        v2 = (cx - bx, cy - by)
        dot = v1[0] * v2[0] + v1[1] * v2[1]
        mag = math.sqrt(v1[0]**2 + v1[1]**2) * math.sqrt(v2[0]**2 + v2[1]**2)
        if mag == 0:
            return None
        return math.degrees(math.acos(max(-1.0, min(1.0, dot / mag))))

    def _avg_y(self, kp_xy: torch.Tensor, kp_conf: torch.Tensor, indices: list[int]) -> float | None:
        ys = [kp_xy[i, 1].item() for i in indices if kp_conf[i].item() > self.conf_thresh]
        return sum(ys) / len(ys) if ys else None
