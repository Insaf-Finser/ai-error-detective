from error_detective.provider import AIProvider

class OpenAIProvider(AIProvider):

    def generate(self, prompt: str) -> str:
        return "Hello"

if __name__ == "__main__":

    provider = OpenAIProvider()
    result = provider.generate("Explain this error")

    print(result)