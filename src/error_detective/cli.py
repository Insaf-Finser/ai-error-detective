
from pathlib import Path

from error_normalizer.parser import parse_error

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.rule import Rule

from .scanner import ProjectScanner
from .tools import Tool, ToolRegistry
from .context import ContextBuilder
from .agent import Agent
from .providers.groq_provider import GroqProvider
from .editor import FileEditor


# --------------------------------------------------
# TERMINAL CONFIGURATION
# --------------------------------------------------

theme = Theme({
    "success": "bold green",
    "error": "bold red",
    "info": "cyan",
    "warning": "bold yellow",
})

console = Console(theme=theme)


# --------------------------------------------------
# UI COMPONENTS
# --------------------------------------------------

def show_banner():
    banner = Text()
    banner.append("AI ", style="bold cyan")
    banner.append("ERROR DETECTIVE", style="bold white")
    banner.append("\nYour AI-powered debugging assistant", style="dim")

    console.print()
    console.print(
        Panel(
            banner,
            border_style="cyan",
            padding=(1, 3),
            expand=False
        )
    )
    console.print()


def show_section(title: str):
    console.print()
    console.print(Rule(f"[bold cyan]{title}[/bold cyan]"))
    console.print()


def show_error(error):
    error_text = Text()
    error_text.append(error.error_type, style="bold red")
    error_text.append("\n")
    error_text.append(error.message, style="white")

    console.print(
        Panel(
            error_text,
            title="[bold red]ERROR DETECTED[/bold red]",
            border_style="red",
            padding=(1, 2)
        )
    )


def show_debug_context(debug_context):
    show_section("SOURCE CODE CONTEXT")

    if not debug_context.files:
        console.print(
            "[warning]No relevant source files were found.[/warning]"
        )
        return

    for file in debug_context.files:
        console.print(
            f"[bold cyan]{file.path}[/bold cyan] "
            f"[dim]Lines {file.start_line}-{file.end_line}[/dim]"
        )

        syntax = Syntax(
            file.content,
            "python",
            theme="monokai",
            line_numbers=True,
            start_line=file.start_line,
            word_wrap=True
        )

        console.print(
            Panel(
                syntax,
                border_style="blue",
                padding=(0, 1)
            )
        )


def show_diagnosis(diagnosis: str):
    show_section("AI DIAGNOSIS")
    console.print(
        Panel(
            Markdown(diagnosis),
            title="[bold green]Analysis Complete[/bold green]",
            border_style="green",
            padding=(1, 2)
        )
    )


def show_proposal(proposal):
    show_section("PROPOSED CODE CHANGES")

    console.print(
        f"[bold cyan]File:[/bold cyan] {proposal.path}"
    )

    if not proposal.diff:
        console.print("[dim]No changes detected.[/dim]")
        return False

    diff_syntax = Syntax(
        proposal.diff,
        "diff",
        theme="monokai",
        line_numbers=False,
        word_wrap=True
    )

    console.print(
        Panel(
            diff_syntax,
            title="[bold yellow]Review Changes[/bold yellow]",
            border_style="yellow",
            padding=(1, 1)
        )
    )

    return True


# --------------------------------------------------
# INPUT
# --------------------------------------------------

def read_traceback() -> str:
    lines = []

    while True:
        line = input()

        if line.strip() == "END":
            break

        lines.append(line)

    return "\n".join(lines)


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

def main():

    project_path = Path.cwd()

    show_banner()

    console.print("[bold]Paste your traceback below.[/bold]")
    console.print(
        "[dim]Type END on a new line when finished.[/dim]\n"
    )

    traceback_text = read_traceback()

    if not traceback_text.strip():
        console.print("[error]No traceback provided.[/error]")
        return

    # --------------------------------------------------
    # PARSE ERROR
    # --------------------------------------------------

    show_section("PARSING TRACEBACK")

    try:
        error = parse_error(traceback_text)
    except Exception as exc:
        console.print(
            Panel(
                str(exc),
                title="[bold red]Traceback Parsing Failed[/bold red]",
                border_style="red"
            )
        )
        return

    show_error(error)

    # --------------------------------------------------
    # SCAN PROJECT
    # --------------------------------------------------

    scanner = ProjectScanner(project_path)
    registry = ToolRegistry()

    with console.status(
        "[cyan]Scanning project files...[/cyan]",
        spinner="dots"
    ):
        scan_result = scanner.scan()

    console.print(
        f"[success]Project scanned successfully.[/success] "
        f"[dim]{len(scan_result.files)} eligible files found.[/dim]"
    )

    editor = FileEditor(scan_result)

    # --------------------------------------------------
    # PROJECT TOOLS
    # --------------------------------------------------

    def scan_project_summary():
        return {
            "project_root": str(scan_result.root),
            "total_files": len(scan_result.files),
            "sample_files": [
                str(path.relative_to(scan_result.root))
                for path in scan_result.files[:20]
            ],
            "truncated": len(scan_result.files) > 20
        }

    def read_file(path: str):
        requested_path = Path(path)

        if not requested_path.is_absolute():
            requested_path = scan_result.root / requested_path

        resolved_path = requested_path.resolve()
        project_root = scan_result.root.resolve()

        if not resolved_path.is_relative_to(project_root):
            raise PermissionError(
                "Cannot read files outside the project"
            )

        allowed_files = {
            file.resolve() for file in scan_result.files
        }

        if resolved_path not in allowed_files:
            raise PermissionError(
                "This file is not in the approved scan results"
            )

        if not resolved_path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        if resolved_path.stat().st_size > 1_000_000:
            raise ValueError(
                "File exceeds the 1 MB reading limit"
            )

        try:
            return resolved_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "File is not valid UTF-8 text"
            ) from exc

    def propose_edit(path: str, new_content: str):
        requested_path = Path(path)

        if not requested_path.is_absolute():
            requested_path = scan_result.root / requested_path

        return editor.preview(requested_path, new_content)

    # Register tools

    registry.register(
        Tool(
            name="scan_project",
            desc="Get a summary of the project's files",
            func=scan_project_summary,
            args={}
        )
    )

    context_builder = ContextBuilder(scan_result, error)

    registry.register(
        Tool(
            name="build_debug_context",
            desc="Build debugging context using the error and project files",
            func=context_builder.build,
            args={}
        )
    )

    registry.register(
        Tool(
            name="read_file",
            desc="Read an eligible source file in the selected project",
            func=read_file,
            args={"path": str}
        )
    )

    registry.register(
        Tool(
            name="propose_edit",
            desc=(
                "Generate a preview of proposed changes to an approved "
                "project file. This tool only creates a diff. "
                "It never modifies files."
            ),
            func=propose_edit,
            args={
                "path": str,
                "new_content": str
            }
        )
    )

    # --------------------------------------------------
    # BUILD DEBUG CONTEXT
    # --------------------------------------------------

    with console.status(
        "[cyan]Building debugging context...[/cyan]",
        spinner="dots"
    ):
        debug_context = registry.execute(
            "build_debug_context",
            {}
        )

    show_debug_context(debug_context)

    # --------------------------------------------------
    # AI DIAGNOSIS
    # --------------------------------------------------

    ai_provider = GroqProvider()
    agent = Agent(ai_provider, registry)

    show_section("AI ANALYSIS")

    with console.status(
        "[cyan]AI is investigating the error...[/cyan]",
        spinner="dots"
    ):
        result = agent.run(debug_context)

    show_diagnosis(result.diagnosis)

    # --------------------------------------------------
    # EDIT APPROVAL
    # --------------------------------------------------

    if not result.proposals:
        console.print(
            Panel(
                "[success]No file modifications were proposed.[/success]",
                title="FINISHED",
                border_style="green"
            )
        )
        return

    show_section("EDIT APPROVAL")

    for index, proposal in enumerate(result.proposals, start=1):

        console.print(
            f"[bold]Proposal {index} of {len(result.proposals)}[/bold]"
        )

        has_changes = show_proposal(proposal)

        if not has_changes:
            continue

        approval = Prompt.ask(
            "\n[bold yellow]Apply this change?[/bold yellow]",
            choices=["y", "n"],
            default="n"
        )

        if approval == "y":
            try:
                editor.apply(
                    proposal.path,
                    proposal.new_content
                )

                console.print(
                    Panel(
                        f"[success]Changes applied successfully.[/success]\n"
                        f"[dim]{proposal.path}[/dim]",
                        title="EDIT APPLIED",
                        border_style="green"
                    )
                )

            except Exception as exc:
                console.print(
                    Panel(
                        f"[error]{exc}[/error]",
                        title="EDIT FAILED",
                        border_style="red"
                    )
                )

        else:
            console.print(
                "[warning]Changes rejected. No files were modified.[/warning]"
            )

    # --------------------------------------------------
    # FINISHED
    # --------------------------------------------------

    console.print()

    console.print(
        Panel(
            "[bold green]Debugging session completed.[/bold green]",
            border_style="green",
            padding=(1, 2)
        )
    )


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        console.print("\n[warning]Operation cancelled by user.[/warning]")

    except Exception:
        console.print(
            "\n[bold red]An unexpected error occurred.[/bold red]"
        )
        console.print_exception()
