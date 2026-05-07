import json
import os
import subprocess
import anthropic
import requests

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-20250514"

tools = [
    {
        "name": "read_file",
        "description": "Read the contents of a file",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the file to read"},
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write content to a file, creating it if it doesn't exist",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the file to write"},
                "content": {"type": "string", "description": "Content to write to the file"},
            },
            "required": ["file_path", "content"],
        },
    },
    {
        "name": "list_directory",
        "description": "List files and folders in a directory",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory_path": {
                    "type": "string",
                    "description": "Path to the directory to list (defaults to current directory)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "http_request",
        "description": "Make an HTTP request (GET, POST, PATCH, or DELETE) to a URL",
        "input_schema": {
            "type": "object",
            "properties": {
                "method": {
                    "type": "string",
                    "description": "HTTP method: GET, POST, PATCH, or DELETE",
                    "enum": ["GET", "POST", "PATCH", "DELETE"],
                },
                "url": {"type": "string", "description": "The URL to send the request to"},
                "body": {
                    "type": "string",
                    "description": "JSON string body for POST or PATCH requests (optional)",
                },
            },
            "required": ["method", "url"],
        },
    },
    {
        "name": "run_command",
        "description": "Execute a shell command and return its output",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The shell command to execute"},
            },
            "required": ["command"],
        },
    },
]


def read_file(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File '{file_path}' not found."
    except PermissionError:
        return f"Error: Permission denied reading '{file_path}'."
    except Exception as e:
        return f"Error reading file: {e}"


def write_file(file_path: str, content: str) -> str:
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True) if os.path.dirname(file_path) else None
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote {len(content)} characters to '{file_path}'."
    except PermissionError:
        return f"Error: Permission denied writing to '{file_path}'."
    except Exception as e:
        return f"Error writing file: {e}"


def list_directory(directory_path: str = ".") -> str:
    try:
        entries = os.listdir(directory_path)
        if not entries:
            return f"Directory '{directory_path}' is empty."
        result = []
        for entry in sorted(entries):
            full_path = os.path.join(directory_path, entry)
            prefix = "[DIR] " if os.path.isdir(full_path) else "[FILE]"
            result.append(f"{prefix} {entry}")
        return "\n".join(result)
    except FileNotFoundError:
        return f"Error: Directory '{directory_path}' not found."
    except PermissionError:
        return f"Error: Permission denied accessing '{directory_path}'."
    except Exception as e:
        return f"Error listing directory: {e}"


def http_request(method: str, url: str, body: str = None) -> str:
    try:
        headers = {"Content-Type": "application/json"}
        json_body = json.loads(body) if body else None
        response = requests.request(method, url, json=json_body, headers=headers, timeout=30)
        try:
            response_body = json.dumps(response.json(), indent=2)
        except ValueError:
            response_body = response.text
        return f"Status: {response.status_code}\nBody:\n{response_body}"
    except requests.exceptions.ConnectionError:
        return f"Error: Could not connect to '{url}'."
    except requests.exceptions.Timeout:
        return "Error: Request timed out after 30 seconds."
    except json.JSONDecodeError as e:
        return f"Error: Invalid JSON body — {e}"
    except Exception as e:
        return f"Error making HTTP request: {e}"


def run_command(command: str) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = []
        if result.stdout:
            output.append(f"stdout:\n{result.stdout.rstrip()}")
        if result.stderr:
            output.append(f"stderr:\n{result.stderr.rstrip()}")
        output.append(f"exit code: {result.returncode}")
        return "\n".join(output) if output else "Command completed with no output."
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds."
    except Exception as e:
        return f"Error running command: {e}"


def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "read_file":
        return read_file(tool_input["file_path"])
    elif tool_name == "write_file":
        return write_file(tool_input["file_path"], tool_input["content"])
    elif tool_name == "list_directory":
        return list_directory(tool_input.get("directory_path", "."))
    elif tool_name == "http_request":
        return http_request(tool_input["method"], tool_input["url"], tool_input.get("body"))
    elif tool_name == "run_command":
        return run_command(tool_input["command"])
    else:
        return f"Error: Unknown tool '{tool_name}'."


def run_agent():
    print("File Agent ready. I can read, write, and list files.")
    print("Type 'quit' to exit.\n")

    messages = []

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() == "quit":
            print("Goodbye!")
            break
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            while True:
                response = client.messages.create(
                    model=MODEL,
                    max_tokens=4096,
                    tools=tools,
                    messages=messages,
                )

                if response.stop_reason == "end_turn":
                    for block in response.content:
                        if block.type == "text":
                            print(f"\nAgent: {block.text}\n")
                    messages.append({"role": "assistant", "content": response.content})
                    break

                if response.stop_reason == "tool_use":
                    messages.append({"role": "assistant", "content": response.content})

                    tool_results = []
                    for block in response.content:
                        if block.type == "tool_use":
                            print(f"[Using tool: {block.name}]")
                            result = execute_tool(block.name, block.input)
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            })

                    messages.append({"role": "user", "content": tool_results})

        except anthropic.APIConnectionError:
            print("Error: Could not connect to the API. Check your internet connection.\n")
        except anthropic.AuthenticationError:
            print("Error: Invalid API key. Check your ANTHROPIC_API_KEY environment variable.\n")
        except anthropic.RateLimitError:
            print("Error: Rate limit reached. Please wait a moment and try again.\n")
        except anthropic.APIError as e:
            print(f"API error: {e}\n")


if __name__ == "__main__":
    run_agent()
