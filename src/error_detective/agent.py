
import json

from .context import DebugContext
from .provider import AIProvider
from .tools import ToolRegistry
from dataclasses import dataclass
from pathlib import Path


@dataclass
class EditProposal:
    path: Path
    new_content: str
    diff: str


@dataclass
class AgentResult:
    diagnosis: str
    proposals: list[EditProposal]

class Agent:
    def __init__(
        self,
        ai_provider: AIProvider,
        tool_registry: ToolRegistry
    ):
        self.ai_provider = ai_provider
        self.tool_registry = tool_registry
        self.max_iterations = 5

    def run(self, debug_context: DebugContext) -> AgentResult:

        file_sections = []

        for file in debug_context.files:
            file_sections.append(f"""
File: {file.path}
Lines: {file.start_line}-{file.end_line}
Code:
{file.content}
""")

        prompt = f"""
You are an experienced software debugging assistant.

Analyze the provided error and source code to identify
the most likely root cause.

## Error Information
Error Type: {debug_context.error.error_type}
Error Message: {debug_context.error.message}

## Traceback
{debug_context.error.frames}

## Relevant Source Files
{"".join(file_sections)}

## Instructions
1. Identify the most likely root cause.
2. Explain why the error occurred in simple terms.
3. Identify the responsible file and line when possible.
4. Suggest a practical fix.
5. Provide corrected code when useful.
6. Explain how to prevent the issue.
- Make the smallest possible change to fix the identified error.
- Do not modify unrelated code, formatting, comments, or execution structure.
- Preserve the original behavior wherever possible.
- Only change additional code when it is necessary for the fix.

## Important Rules
- Base your diagnosis on the supplied evidence and current file contents.
- Always inspect the current version of relevant files before proposing edits.
- Compare the traceback with the current source code.
- If the reported error appears to have already been fixed, do not propose an edit.
- If the traceback and current source disagree, explain the discrepancy.
- Never invent files, functions, variables, or code.
- Distinguish confirmed facts from assumptions.
- Never claim that changes have been applied.
- Only propose minimal changes necessary to fix the confirmed problem.
- Preserve existing code structure and indentation.
- Do not add a main guard, print statements, or other execution changes unless required to fix the error.
- Do not rewrite an entire file when a small targeted change is sufficient.
- The proposed file content must retain all existing functionality unrelated to the error.

## Tool Usage
- Use scan_project when you need an overview of the project.
- Use read_file to inspect relevant source files.
- Do not repeatedly read files whose contents are already provided.
- If you identify a code change, you MUST call propose_edit.
- Before calling propose_edit, inspect the relevant file using read_file.
- Provide the complete proposed file content to propose_edit.
- Never claim that changes have been applied.
- After proposing an edit, provide your final diagnosis.

Use these sections:

### 1. Problem Summary
### 2. Root Cause
### 3. Why It Happened
### 4. Recommended Fix
### 5. Corrected Code
### 6. Prevention
"""

        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]

        tool_definitions = self.tool_registry.get_tool_definitions()

        proposals = []

        proposed_files = set()

        for _ in range(self.max_iterations):

            response = self.ai_provider.generate(
                messages=messages,
                tools=tool_definitions
            )

            print("AI TOOL CALLS:", response.tool_calls)

            # No more tool calls: return the final answer
            if not response.tool_calls:
                return AgentResult(
                    diagnosis=response.content or "The AI returned an empty response.",
                    proposals=proposals
                )

            # Add the assistant's tool-call request to conversation history
            messages.append({
                "role": "assistant",
                "content": response.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": json.dumps(call.arguments)
                        }
                    }
                    for call in response.tool_calls
                ]
            })

           

            # Execute each requested tool
            for call in response.tool_calls:
                print(f"EXECUTING TOOL: {call.name}")

                try:
                    result = self.tool_registry.execute(
                        call.name,
                        call.arguments
                    )

                    if call.name == "propose_edit":
                        proposal_path = Path(call.arguments["path"]).resolve()

                        if proposal_path in proposed_files:
                            raise ValueError(
                                f"An edit has already been proposed for {proposal_path}"
                            )

                        proposed_files.add(proposal_path)

                        proposals.append(
                            EditProposal(
                                path=proposal_path,
                                new_content=call.arguments["new_content"],
                                diff=result
                            )
                        )

                    result_content = json.dumps(result, default=str)
                    successful_proposal = call.name == "propose_edit"

                except Exception as exc:
                    result_content = json.dumps({"error": str(exc)})
                    successful_proposal = False

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result_content
                })

                if successful_proposal:
                    return AgentResult(
                        diagnosis=response.content or "Edit proposal generated.",
                        proposals=proposals
                    )