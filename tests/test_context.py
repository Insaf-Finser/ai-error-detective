from pathlib import Path

from error_normalizer.models import ErrorInfo, StackFrame
from error_detective.context import ContextBuilder
from error_detective.scanner import ScanResult


def test_build_extracts_context_around_error_line(tmp_path):
    app_file = tmp_path / "app.py"
    app_file.write_text(
        "".join(f"line {number}: expected source code\n" for number in range(1, 16)),
        encoding="utf-8",
    )
    scan_result = ScanResult(root=tmp_path, files=[app_file])
    error = ErrorInfo(
        error_type="RuntimeError",
        message="test error",
        language="python",
        frames=(
            StackFrame(
                filename=Path("app.py"),
                line_number=8,
                function="run",
                source_line="line 8: expected source code",
            ),
        ),
        raw="",
    )

    context = ContextBuilder(scan_result, error).build()

    assert len(context.files) == 1
    assert context.files[0].path == app_file
    assert context.files[0].start_line == 3
    assert context.files[0].end_line == 13
    assert "line 8: expected source code" in context.files[0].content

def make_frame(filename: Path, line_number: int) -> StackFrame:
    return StackFrame(
        filename=filename,
        line_number=line_number,
        function="run",
        source_line="test source line",
    )


def make_error(*frames: StackFrame) -> ErrorInfo:
    return ErrorInfo(
        error_type="RuntimeError",
        message="test error",
        language="python",
        frames=frames,
        raw="",
    )


def test_build_skips_external_files(tmp_path):
    app_file = tmp_path / "app.py"
    app_file.write_text("print('inside project')\n", encoding="utf-8")

    external_file = tmp_path.parent / f"{tmp_path.name}_external.py"
    external_file.write_text("print('outside project')\n", encoding="utf-8")

    scan_result = ScanResult(root=tmp_path, files=[app_file])

    error = make_error(
        make_frame(app_file, 1),
        make_frame(external_file, 1),
    )

    context = ContextBuilder(scan_result, error).build()

    assert len(context.files) == 1
    assert context.files[0].path == app_file


def test_build_removes_duplicate_files(tmp_path):
    app_file = tmp_path / "app.py"
    app_file.write_text(
        "".join(f"line {number}\n" for number in range(1, 21)),
        encoding="utf-8",
    )

    scan_result = ScanResult(root=tmp_path, files=[app_file])

    error = make_error(
        make_frame(Path("app.py"), 4),
        make_frame(Path("app.py"), 15),
    )

    context = ContextBuilder(scan_result, error).build()

    assert len(context.files) == 1
    assert context.files[0].start_line == 1
    assert context.files[0].end_line == 9
    assert "line 4" in context.files[0].content
    assert "line 15" not in context.files[0].content


def test_build_skips_invalid_line_numbers(tmp_path):
    app_file = tmp_path / "app.py"
    app_file.write_text("print('hello')\n", encoding="utf-8")

    scan_result = ScanResult(root=tmp_path, files=[app_file])

    error = make_error(make_frame(Path("app.py"), 0))

    context = ContextBuilder(scan_result, error).build()

    assert len(context.files) == 0


def test_build_skips_empty_files(tmp_path):
    app_file = tmp_path / "app.py"
    app_file.write_text("", encoding="utf-8")

    scan_result = ScanResult(root=tmp_path, files=[app_file])

    error = make_error(make_frame(Path("app.py"), 1))

    context = ContextBuilder(scan_result, error).build()

    assert len(context.files) == 0
