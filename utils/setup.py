import os, sys, signal, subprocess, asyncio, importlib.util, shlex, importlib, re


class Venvire:
    def __init__(self):
        signal.signal(signal.SIGINT, self._signal_exit)

    async def _check_venv(self):
        venv_path = os.getenv("VIRTUAL_ENV")
        venv_name = os.path.basename(venv_path) if venv_path else None
        default_venv = "venvire"
        if venv_name != default_venv:
            venv_dir = os.path.join(os.getcwd(), default_venv)
            python_bin = (
                os.path.join(venv_dir, "bin", "python")
                if os.name != "nt"
                else os.path.join(venv_dir, "Scripts", "python.exe")
            )
            if not os.path.exists(venv_dir):
                await self._create_venv(default_venv)

        if sys.prefix == sys.base_prefix:
            print(f"Error: The script is not running inside any virtual environment.")
            await self._create_venv(default_venv)
            print(f"Now you can enter the venv '{default_venv}'")
            sys.exit(1)

        print(f"Current envire : {venv_name}")

    async def _create_venv(self, venv_name: str):
        python_executable = sys.executable
        venv_path = os.path.join(os.getcwd(), venv_name)

        if os.path.exists(venv_path):
            print(f"Bruh, '{venv_name}' already exists in {venv_path}")
            return

        try:
            print(f"Creating '{venv_name}'...")
            process = await asyncio.create_subprocess_exec(
                python_executable, "-m", "venv", venv_path
            )
            await process.wait()
            print(f"Venv '{venv_name}' created in {venv_path}")
        except Exception as e:
            print(f"Error creating venv: {e}")
            sys.exit(1)

    def _signal_exit(self, sig, frame):
        from utils.palette import Palette as p

        p.redBack("Signal CTRL+C detected")

    async def envire(self):
        await self._check_venv()


class Libs_collector:
    TORCH_INDEX_URL = "https://download.pytorch.org/whl/cu130"
    TORCH_PACKAGES = {"torch", "torchvision", "torchaudio"}

    def __init__(self, req_path="requirements.txt"):
        self.global_args = []
        self.requirements = self._check_file(req_path)

        if self.requirements != req_path:
            raise Exception(f"Error with requirements : {self.requirements}")

    def _check_file(self, req_path: str = None):
        errors = []

        if not req_path:
            errors.append("❌ No file path provided.")

        if not os.path.exists(req_path):
            errors.append(f"❌ File does not exist: {req_path}")

        if not os.path.isfile(req_path):
            errors.append(f"❌ Path is not a file: {req_path}")

        if not req_path.lower().endswith(".txt"):
            errors.append(f"❌ File is not a .txt: {req_path}")

        if os.path.getsize(req_path) == 0:
            errors.append(f"❌ File is empty: {req_path}")

        try:
            with open(req_path, "r", encoding="utf-8") as f:
                f.read()
        except UnicodeDecodeError:
            errors.append(
                f"❌ File is not a valid UTF-8 text file (possibly binary): {req_path}"
            )

        if not errors or len(errors) < 1:
            return req_path
        else:
            return " \n".join(errors)

    def _get_global_tags(self, package: str = None):
        if not package or not package.startswith("--"):
            return

        args_package = package.split(" ")
        self.global_args.extend(args_package)

    def install(self, package, module: str = None):
        self._get_global_tags(package)

        if package.startswith("--"):
            return

        module = module or package
        log_dir = os.path.join("logs", "install")
        os.makedirs(log_dir, exist_ok=True)

        parts = shlex.split(module.strip())
        module = parts[0]
        args = parts[1:]
        args = (args or []) + self.global_args
        log_path = os.path.join(log_dir, f"{module}.log")

        if importlib.util.find_spec(module) and (not args or len(args) < 1):
            return

        with open(log_path, "w") as log_file:
            if not args or len(args) < 1:
                cmd = [sys.executable, "-m", "pip", "install", package]
            else:
                cmd = [sys.executable, "-m", "pip", "install", module] + args

            subprocess.run(cmd, stdout=log_file, stderr=subprocess.STDOUT)

    def _get_installed_version(self, pkg_name: str) -> str | None:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "show", pkg_name],
                capture_output=True,
                text=True,
            )
            for line in result.stdout.splitlines():
                if line.startswith("Version:"):
                    return line.split(":", 1)[1].strip()
        except Exception:
            pass
        return None

    def _install_torch_group(self, torch_lines: list[str]):
        log_dir = os.path.join("logs", "install")
        os.makedirs(log_dir, exist_ok=True)
        log_path = os.path.join(log_dir, "torch_group.log")

        all_ok = True
        for line in torch_lines:
            parts = re.split(r"\s*==\s*", line.strip(), maxsplit=1)
            pkg_name = parts[0]
            required_ver = parts[1] if len(parts) > 1 else None
            installed_ver = self._get_installed_version(pkg_name)
            if installed_ver != required_ver:
                all_ok = False
                break

        if all_ok:
            print("✅ Torch packages already at required versions, skipping.")
            return

        print(f"🔥 Installing torch group with CUDA index ({self.TORCH_INDEX_URL})...")
        cmd = (
            [sys.executable, "-m", "pip", "install"]
            + torch_lines
            + ["--index-url", self.TORCH_INDEX_URL]
        )
        with open(log_path, "w") as log_file:
            subprocess.run(cmd, stdout=log_file, stderr=subprocess.STDOUT)
        print("✅ Torch group installed.")

    def set_up(self):
        req = ["colorama", "tqdm"]

        for r in req:
            self.install(r)

        if not self.requirements:
            print("⚠️ No requirements path specified.")

            return

        with open(self.requirements, "r", encoding="utf-8") as f:
            lines = [
                line.strip() for line in f if line.strip() and not line.startswith("#")
            ]

        torch_lines = []
        regular_lines = []
        for line in lines:
            pkg_name = re.split(r"\s*(?:==|>=|<=|~=|!=|>|<)\s*", line.strip(), maxsplit=1)[0].lower()
            if pkg_name in self.TORCH_PACKAGES:
                torch_lines.append(line)
            else:
                regular_lines.append(line)

        if torch_lines:
            self._install_torch_group(torch_lines)

        import importlib

        tqdm = importlib.import_module("tqdm").tqdm
        counter = 0

        for line in tqdm(regular_lines, desc="📦 Installing from requirements", colour="blue"):
            pkg_name = re.split(r"\s*(?:==|>=|<=|~=|!=|>|<)\s*", line.strip(), maxsplit=1)[0]
            self.install(pkg_name)
            counter += 1

        from utils.palette import Palette as p

        p.cyanTag("Packages", "All packages was installed -> ", counter)

class SetUp:
    def __init__(self):
        self.venv = Venvire()
        self.libs_collector = Libs_collector()

    async def envire(self):
        await self.venv.envire()

    def libs(self):
        self.libs_collector.set_up()
