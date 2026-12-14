# AI Error Detective

An AI-powered Python debugging assistant that analyzes tracebacks, inspects project source code, explains errors, and proposes code fixes for your approval.

## Features

- **Error detection:** Parses Python tracebacks using `error-normalizer`.
- **Project scanning:** Scans project files while respecting ignored and sensitive files.
- **Source inspection:** Extracts relevant code around traceback locations.
- **AI diagnosis:** Uses Groq AI to investigate errors and explain their causes.
- **Edit proposals:** Generates suggested code changes and previews them as diffs.
- **User approval:** Changes are applied only after explicit approval.
- **File protection:** Detects changes made to files after a preview to prevent accidental overwrites.

## Requirements

- Python 3.10 or newer
- A Groq API key
- Internet connection

## Installation

Clone the repository and open its directory.

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the project:

```bash
pip install -e .
```

## Configuration

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Never commit your API key or `.env` file to GitHub.

## Usage

Run the application:

```bash
python -m error_detective.cli
```

Paste your Python traceback into the terminal.

Type `END` on a new line when finished.

AI Error Detective will analyze the error, inspect relevant source files, and present a diagnosis.

If it identifies a suitable fix, it will display a proposed code diff.

- Enter `y` to approve the change.
- Enter `n` to reject the change.

Files are not modified without approval.

## Safety

AI Error Detective includes safeguards for code editing:

- Only files included in the approved project scan can be edited.
- Files outside the project directory are rejected.
- Files larger than 1 MB cannot be edited.
- Changes are previewed before approval.
- File changes after preview are detected before applying an edit.

Always review proposed changes before approving them.

## Technology

- Python
- Groq API
- FastAPI-independent CLI architecture
- `error-normalizer`
- Rich terminal interface

## Current Limitations

- Python traceback analysis is currently supported through `error-normalizer`.
- AI diagnosis requires a configured Groq API key.
- AI-generated fixes may be incorrect and should be reviewed.
- Code changes require user approval.

## License

MIT License.
