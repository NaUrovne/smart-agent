# Agent Architecture Documentation

## Overview

This file agent is a Python application that demonstrates Claude's tool use capabilities for file system operations. The agent can read files, write files, and list directory contents through a conversational interface.

## Architecture Components

### 1. Core Dependencies

- **Anthropic SDK**: Interfaces with Claude API for natural language processing and tool use
- **Python Standard Library**: `os` module for file system operations

### 2. Tool Definition System

The agent defines tools using Claude's tool schema format:

```python
tools = [
    {
        "name": "tool_name",
        "description": "Human-readable description",
        "input_schema": {
            "type": "object",
            "properties": {
                "parameter_name": {
                    "type": "parameter_type",
                    "description": "Parameter description"
                }
            },
            "required": ["required_parameters"]
        }
    }
]
```

### 3. Available Tools

#### `read_file`
- **Purpose**: Reads and returns file contents
- **Parameters**: `file_path` (required)
- **Error Handling**: FileNotFoundError, PermissionError, general exceptions

#### `write_file`
- **Purpose**: Writes content to files, creating directories as needed
- **Parameters**: `file_path` (required), `content` (required)
- **Features**: Auto-creates parent directories using `os.makedirs(exist_ok=True)`

#### `list_directory`
- **Purpose**: Lists files and directories with type indicators
- **Parameters**: `directory_path` (optional, defaults to current directory)
- **Output Format**: `[DIR]` or `[FILE]` prefixes with sorted entries

### 4. Tool Execution Flow

#### Tool Dispatcher
The `execute_tool()` function acts as a central dispatcher:
- Maps tool names to implementation functions
- Handles parameter extraction from tool input
- Returns execution results as strings

#### Error Handling Strategy
Each tool function implements comprehensive error handling:
- Specific exception types (FileNotFoundError, PermissionError)
- Generic exception fallback
- User-friendly error messages

## 5. Conversation Loop Architecture

### Message Management
The agent maintains a conversation history using Claude's message format:
- User messages: `{"role": "user", "content": user_input}`
- Assistant messages: `{"role": "assistant", "content": response.content}`
- Tool results: Appended as user messages with tool result format

### Response Processing Loop
The main conversation loop handles two response types:

#### End Turn Response (`stop_reason == "end_turn"`)
- Extracts text content from response blocks
- Displays assistant's message to user
- Adds response to message history

#### Tool Use Response (`stop_reason == "tool_use"`)
- Processes tool use blocks from Claude's response
- Executes requested tools via `execute_tool()`
- Formats tool results with proper IDs
- Continues conversation loop for Claude to process results

## 6. Tool Use Protocol

### Request Flow
1. User provides natural language input
2. Claude analyzes input and determines if tools are needed
3. Claude responds with `tool_use` blocks containing:
   - Tool name
   - Tool parameters
   - Unique tool use ID

### Execution Flow
1. Agent extracts tool use blocks from response
2. For each tool use block:
   - Calls `execute_tool()` with tool name and parameters
   - Creates tool result object with matching ID
3. Sends tool results back to Claude as user message
4. Claude processes results and continues conversation

### Tool Result Format
```python
{
    "type": "tool_result",
    "tool_use_id": block.id,  # Matches the tool use ID
    "content": result         # String result from tool execution
}
```

## 7. Error Handling and Robustness

### API Error Handling
The agent handles various Anthropic API errors:
- `APIConnectionError`: Network connectivity issues
- `AuthenticationError`: Invalid API key
- `RateLimitError`: API rate limiting
- `APIError`: General API errors

### File System Error Handling
Each file operation includes appropriate error handling:
- Permission errors
- File/directory not found
- Invalid paths
- Encoding issues

## 8. Configuration

### Model Selection
- Uses `claude-sonnet-4-20250514` model
- Configured with 4096 max tokens
- Tools array passed to Claude for capability discovery

### Environment Requirements
- `ANTHROPIC_API_KEY` environment variable must be set
- UTF-8 file encoding assumed for all operations

## 9. Usage Patterns

### Typical Interaction Flow
1. User requests file operation in natural language
2. Claude determines appropriate tool(s) to use
3. Agent executes tools and returns results
4. Claude interprets results and responds to user
5. Conversation continues with maintained context

### Multi-step Operations
The architecture supports complex operations requiring multiple tool calls:
- Claude can chain tool uses within a single response
- Tool results inform subsequent tool use decisions
- Conversation context maintains operation state

## 10. Extensibility

### Adding New Tools
To add new tools:
1. Define tool schema in `tools` array
2. Implement tool function with error handling
3. Add case to `execute_tool()` dispatcher
4. No changes needed to conversation loop

### Potential Enhancements
- Tool parameter validation
- Async tool execution
- Tool result caching
- Enhanced error recovery
- Multi-format file support
- Directory tree operations
- File metadata operations

## 11. Security Considerations

### Current Limitations
- No path traversal protection
- No file size limits
- No file type restrictions
- Full file system access within Python permissions

### Recommended Improvements
- Implement path sanitization
- Add file size limits
- Restrict accessible directories
- Validate file operations before execution
- Add audit logging

## 12. Performance Characteristics

### Blocking Operations
- All file operations are synchronous
- Network calls to Claude API are blocking
- No concurrent tool execution

### Memory Usage
- Entire file contents loaded into memory for read operations
- Conversation history grows indefinitely
- No streaming for large files

This architecture provides a clean separation between tool definition, execution, and the conversational interface, making it easy to understand, maintain, and extend.