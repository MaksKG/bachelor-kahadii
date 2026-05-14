import argparse


def str2bool(v):
    if isinstance(v, bool):
        return v
    if v.lower() in ("yes", "true", "t", "1"):
        return True
    elif v.lower() in ("no", "false", "f", "0"):
        return False
    raise argparse.ArgumentTypeError("Boolean value expected.")


class Args:
    def __init__(self):
        self.parser = argparse.ArgumentParser(
            description="YOLO Vision System entry point"
        )
        self.parser.add_argument(
            "--setup",
            type=str2bool,
            nargs="?",
            const=True,
            default=False,
            help="Run initial setup: create venv, install deps, download models",
        )
        self.parser.add_argument(
            "--ui",
            type=str2bool,
            nargs="?",
            const=True,
            default=False,
            help="Launch the PySide6 GUI",
        )
        self.args = self.parser.parse_args()

    @property
    def setup(self) -> bool:
        return self.args.setup

    @property
    def ui(self) -> bool:
        return self.args.ui
