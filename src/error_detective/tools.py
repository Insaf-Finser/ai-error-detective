from .scanner import ProjectScanner
class Tool:
    def __init__(self,name,desc,func,args):
        self.name=name
        self.desc=desc
        self.func = func
        self.args = args


class ToolRegistry:
    
    def __init__(self):
        self.tools = {}

    def register(self,tool:Tool):
        if tool.name in self.tools:
            raise ValueError(f"The tool with name {tool.name} already exists.....")
        self.tools[tool.name] = tool

    def get_tool(self, name: str):
        if name not in self.tools:
            raise ValueError(f"Tool '{name}' is not registered")
        return self.tools[name]
    
    def execute(self, tool_name: str, args: dict):
        tool = self.get_tool(tool_name)
        expected_args = tool.args

        if not isinstance(args, dict):
            raise TypeError("Tool arguments must be a dictionary")

        # Check for missing arguments
        missing = set(expected_args) - set(args)
        if missing:
            raise ValueError(
                f"Missing arguments for '{tool_name}': {', '.join(missing)}"
            )

        # Check for unexpected arguments
        unexpected = set(args) - set(expected_args)
        if unexpected:
            raise ValueError(
                f"Unexpected arguments for '{tool_name}': {', '.join(unexpected)}"
            )

        # Validate argument types
        for arg_name, expected_type in expected_args.items():
            value = args[arg_name]

            # bool is a subclass of int in Python, so require exact type
            if type(value) is not expected_type:
                raise TypeError(
                    f"Argument '{arg_name}' for tool '{tool_name}' must be "
                    f"{expected_type.__name__}, got {type(value).__name__}"
                )

        return tool.func(**args)

    def get_tool_definitions(self) -> list[dict]:
        tools = []

        type_mapping = {
            str: "string",
            int: "integer",
            float: "number",
            bool: "boolean"
        }

        for tool in self.tools.values():
            properties = {}
            required = []

            for arg_name, arg_type in tool.args.items():
                if arg_type not in type_mapping:
                    raise TypeError(
                        f"Unsupported argument type: {arg_type}"
                    )

                properties[arg_name] = {
                    "type": type_mapping[arg_type]
                }
                required.append(arg_name)

            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.desc,
                    "parameters": {
                        "type": "object",
                        "properties": properties,
                        "required": required
                    }
                }
            })

        return tools



if __name__ == "__main__":
    registry = ToolRegistry()
    scanner = ProjectScanner( "D:/proj/learning/04-error-detective")
    registry.register(
        Tool(
            name="scan_project",
            desc="Scan the selected project and return eligible files",
            func=scanner.scan,
            args={}
        )
    )
    print(registry.get_tool_definitions())
        
