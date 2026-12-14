from error_detective.provider import AIProvider
import os
from dotenv import load_dotenv
from groq import Groq
from groq import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
    APIStatusError,
)
import json
from error_detective.provider import AIResponse, ToolCall

load_dotenv()
GROQ_API = os.getenv("GROQ_API_KEY")

class GroqProvider(AIProvider):

    def __init__(self):
        if not GROQ_API:
            raise ValueError("GROQ_API_KEY is missing")
        self.client = Groq(api_key=GROQ_API)

    def generate(
        self,
        messages: list[dict],
        tools: list[dict] | None = None
    ) -> AIResponse:

        try:
            response = self.client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                tools=tools if tools else None,
                tool_choice="auto" if tools else "none"
            )

            message = response.choices[0].message

            tool_calls = []

            for tool_call in message.tool_calls or []:

                tool_calls.append(
                    ToolCall(
                        id=tool_call.id,
                        name=tool_call.function.name,
                        arguments=json.loads(tool_call.function.arguments)
                    )
                )


                
                
                

            return AIResponse(
                content=message.content,
                tool_calls=tuple(tool_calls)
            )

        except AuthenticationError as exc:
            raise RuntimeError("Invalid Groq API key.") from exc

        except RateLimitError as exc:
            raise RuntimeError("Groq rate limit exceeded. Try again later.") from exc

        except APITimeoutError as exc:
            raise RuntimeError("Groq request timed out.") from exc

        except APIConnectionError as exc:
            raise RuntimeError("Could not connect to Groq.") from exc

        except APIStatusError as exc:
            raise RuntimeError(
                f"Groq API returned an error. Status: {exc.status_code}"
            ) from exc


if __name__ == "__main__":
    provider = GroqProvider()

    result = provider.generate(
        messages=[
            {
                "role": "user",
                "content": "Explain ZeroDivisionError and show a simple fix."
            }
        ]
    )

    print(result)