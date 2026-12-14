
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class ScanResult:
    root: Path
    files: list[Path] = field(default_factory=list)
    ignored: list[Path] = field(default_factory=list)


class ProjectScanner:
    DEFAULT_IGNORES = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        "dist",
        "build",
        ".next",
        ".idea",
        ".vscode",
    }

    SENSITIVE_NAMES = {
        ".env",
        ".env.local",
        "credentials.json",
        "secrets.json",
    }

    MAX_FILE_SIZE = 1_000_000  # 1 MB

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

        if not self.root.is_dir():
            raise NotADirectoryError(self.root)

    def scan(self) -> ScanResult:
        result = ScanResult(root=self.root)

        ignore_file = self.root / ".detectiveignore"
        patterns = []

        if ignore_file.is_file():
            with ignore_file.open(encoding="utf-8") as f:
                patterns = [
                    line.strip()
                    for line in f
                    if line.strip() and not line.lstrip().startswith("#")
                ]

        for path in self.root.rglob("*"):

            # TODO 1: Verify that the resolved path stays inside root.
            if path.is_symlink():
                result.ignored.append(path)
                continue
            if not path.resolve().is_relative_to(self.root):
                raise ValueError(f"Path {path} is outside of the root directory {self.root}")
            
            # TODO 2: Skip excluded directories.
            relative_path = path.relative_to(self.root)
            if any(part in self.DEFAULT_IGNORES for part in relative_path.parts):
                result.ignored.append(path)
                continue
            # TODO 3: Skip sensitive files.
            if path.name in self.SENSITIVE_NAMES:
                result.ignored.append(path)
                continue
            # TODO 4: Skip files larger than MAX_FILE_SIZE.
            if path.is_file() and path.stat().st_size > self.MAX_FILE_SIZE:
                result.ignored.append(path)
                continue
            # TODO 5: Apply .detectiveignore patterns.
          

        
            if path == ignore_file or any(
                relative_path.match(pattern) for pattern in patterns
            ):
                result.ignored.append(path)
                continue
            
            # TODO 6: Add eligible files to result.files.
            if path.is_file():
                result.files.append(path)

            pass

        return result
