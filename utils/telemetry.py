import threading


class VramMonitor:

    def __init__(self, interval_sec: float = 1.0, device_index: int | None = None) -> None:
        self.interval_sec = interval_sec
        self.device_index = device_index
        self.text = "Initializing..."
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    @staticmethod
    def _bytes_to_gb(x: int) -> float:
        return x / (1024**3)

    def _loop(self) -> None:
        try:
            import torch
        except Exception:
            self.text = "Torch not installed"
            return

        try:
            import psutil
        except Exception:
            self.text = "psutil not installed"
            return

        if not torch.cuda.is_available():
            self.text = "CUDA not available"
            return

        device = self.device_index
        if device is None:
            try:
                device = torch.cuda.current_device()
            except Exception:
                device = 0

        name = torch.cuda.get_device_name(device)
        process = psutil.Process()
        process.cpu_percent()

        while not self._stop_event.is_set():
            try:
                allocated = torch.cuda.memory_allocated(device)
                reserved = torch.cuda.memory_reserved(device)
                peak_alloc = torch.cuda.max_memory_allocated(device)
                peak_res = torch.cuda.max_memory_reserved(device)

                cpu = psutil.cpu_percent(interval=None)
                ram_gb = self._bytes_to_gb(process.memory_info().rss)

                gb = self._bytes_to_gb
                self.text = (
                    f"GPU: {name}\n"
                    f"alloc(real): {gb(allocated):.4f} GB\n"
                    f"reserved(cache): {gb(reserved):.4f} GB\n"
                    f"peak_alloc: {gb(peak_alloc):.4f} GB\n"
                    f"peak_res: {gb(peak_res):.4f} GB\n"
                    f"CPU: {cpu:.1f}%\n"
                    f"RAM(process): {ram_gb:.2f} GB"
                )
            except Exception as e:
                self.text = f"Telemetry error: {e}"

            self._stop_event.wait(self.interval_sec)
