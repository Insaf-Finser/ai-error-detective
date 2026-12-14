
import difflib
import hashlib
from pathlib import Path


class FileEditor:
    def __init__(self, scan_result):
        self.scan_result = scan_result
        self._proposal_hashes = {}

    def _validate_path(self, path: Path) -> Path:
        if not isinstance(path, Path):
            raise TypeError("path must be a Path object")

        resolved_path = path.resolve()
        project_root = self.scan_result.root.resolve()

        if not resolved_path.is_relative_to(project_root):
            raise PermissionError(
                "File is outside the project directory"
            )

        if not resolved_path.exists():
            raise FileNotFoundError("The file does not exist")

        if not resolved_path.is_file():
            raise FileNotFoundError("The path is not a file")

        if resolved_path.stat().st_size > 1_000_000:
            raise ValueError("File exceeds the 1 MB editing limit")

        allowed_files = {
            file.resolve() for file in self.scan_result.files
        }

        if resolved_path not in allowed_files:
            raise PermissionError(
                "File is not in the approved scan results"
            )

        return resolved_path

    def preview(self, path: Path, new_content: str) -> str:
        path = self._validate_path(path)

        if not isinstance(new_content, str):
            raise TypeError("new_content must be a string")

        old_content = path.read_text(encoding="utf-8")

        original_hash = hashlib.sha256(
            old_content.encode("utf-8")
        ).hexdigest()

        self._proposal_hashes[path] = original_hash

        diff = difflib.unified_diff(
            old_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile="original",
            tofile="proposed"
        )

        return "".join(diff)

    def apply(self, path: Path, new_content: str) -> None:
        path = self._validate_path(path)

        if not isinstance(new_content, str):
            raise TypeError("new_content must be a string")

        if path not in self._proposal_hashes:
            raise RuntimeError(
                "No preview exists for this file. Generate a proposal first."
            )

        current_content = path.read_text(encoding="utf-8")

        current_hash = hashlib.sha256(
            current_content.encode("utf-8")
        ).hexdigest()

        if current_hash != self._proposal_hashes[path]:
            raise RuntimeError(
                "File changed after preview. Generate a new proposal."
            )

        path.write_text(new_content, encoding="utf-8")

        del self._proposal_hashes[path]


if __name__ == "__main__":
    from .scanner import ProjectScanner

    scanner = ProjectScanner(".")
    scan_result = scanner.scan()

    editor = FileEditor(scan_result)

    path = Path("test_error.py")

    proposed = """def calculate():
    result = 10 / 2
    return result

calculate()
"""

    print(editor.preview(path, proposed))
