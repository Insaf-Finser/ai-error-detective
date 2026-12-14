from dataclasses import dataclass
from pathlib import Path
from error_normalizer.models import ErrorInfo
import logging
from .scanner import ScanResult
logger = logging.getLogger(__name__)
@dataclass(frozen=True)
class FileContext:
    path: Path
    start_line: int
    end_line: int
    content: str

@dataclass(frozen=True)
class DebugContext:
    error: ErrorInfo
    files: tuple[FileContext,...]


class ContextBuilder:

    def __init__(self,scan_result:ScanResult,error:ErrorInfo):
        self.scan_result = scan_result
        self.error = error
        self.project_root = scan_result.root.resolve()

    def _get_relevant_files(self) -> list[Path]:
        frames = self.error.frames

        relevant_files = []

        

        for frame in frames:
            filename = frame.filename
            path = Path(filename)

            if not path.is_absolute():
                path = self.scan_result.root / path

            resolved_path = path.resolve()
            is_inside = resolved_path.is_relative_to(self.project_root)
            if not is_inside:
                logger.warning(
                    "Skipping %s: outside project directory",
                    resolved_path
                )
                continue
            if not resolved_path in self.scan_result.files:
                logger.warning(
                    "Skipping %s: file not included in scan results",
                    resolved_path
                )
                continue
            if resolved_path in relevant_files:
                logger.debug(
                    "Skipping duplicate file: %s",
                    resolved_path
                )
                continue

            relevant_files.append(resolved_path)
        return relevant_files
            
    def _extract_file_context(
        self,
        path: Path,
        line_number: int
    ) -> FileContext | None:
        try:
            with path.open(encoding="utf-8") as f:
                lines = f.readlines()
        except (OSError, UnicodeDecodeError) as exc:
            logger.error("Could not read %s: %s", path, exc)
            return None

        if not lines:
            logger.warning("Skipping empty file: %s", path)
            return None

        

        if line_number < 1:
            logger.warning("Invalid line number: %s", line_number)
            return None

        if line_number > len(lines):
            logger.warning("Line number %s exceeds file length for %s", line_number, path)
            return None
        start_line =max(1, line_number - 5)
        end_line = min(len(lines), line_number + 5)
        required_lines = lines[start_line-1:end_line]

        content ="".join(required_lines)

        return FileContext(
            path=path,
            start_line=start_line,
            end_line=end_line,
            content= content
        )

    def build(self) -> DebugContext:
        relevant_files = self._get_relevant_files()
        file_contexts = []

        for path in relevant_files:
            for frame in self.error.frames:
                # Resolve the frame filename
                frame_path = frame.filename

                if not frame_path.is_absolute():
                    frame_path = self.project_root / frame_path

                resolved_path = frame_path.resolve()

                # Compare it with path
                if path == resolved_path:
                    result = self._extract_file_context(path=path,line_number=frame.line_number)
                    if result:
                        file_contexts.append(result)
                        break
                # If they match:
                    # Extract context using frame.line_number
                    # If result isn't None, append it
                    # Break

        return DebugContext(
            error=self.error,
            files=tuple(file_contexts)
        )