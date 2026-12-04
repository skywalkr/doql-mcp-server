# doql-mcp

An [MCP](https://modelcontextprotocol.io) server that exposes read-only [Device42](https://www.device42.com) DOQL queries and the live Device42 data dictionary to MCP clients such as VS Code Copilot Chat or Claude Desktop.

## Features

- **Run DOQL queries** with the `query_doql` tool. Only a single `SELECT` statement is accepted; semicolons and other statements are rejected.
- **Discover views and columns** with the `list_schemas` and `get_schema` tools, which read the dictionary loaded from the Device42 instance at startup.
- **Browse the data dictionary** as MCP resources: `device42://dictionary` for the full dictionary and `device42://schema/<view>` for each view.
- **DOQL workflow prompt** named `device42-doql`, served from the skill file packaged at `src/doql_mcp/skills/device42-doql/SKILL.md`.
- **Two transports**: `stdio` (default) for local clients and `streamable-http` for remote or containerized use.

## Requirements

- Python 3.10 or newer
- Network access to a Device42 instance
- Device42 credentials: an API Client key and secret, or a username and password

## Installation

```bash
pip install .
```

For development, install in editable mode:

```bash
pip install -e .
```

This installs the `doql-mcp` command.

## Configuration

The server reads its configuration from environment variables.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `API_BASE_URL` | Yes | | Base URL of the Device42 instance, for example `https://d42.example.com`. |
| `AUTH_TYPE` | Yes | | `basic` for username/password or `tauth` for API Client token authentication. |
| `AUTH_CLIENT_ID` | For `tauth` | | API Client key. Used with `AUTH_CLIENT_SECRET` to request a bearer token. |
| `AUTH_CLIENT_SECRET` | For `tauth` | | API Client secret. |
| `AUTH_USERNAME` | For `basic` | | Username for HTTP basic auth. |
| `AUTH_PASSWORD` | For `basic` | | Password for HTTP basic auth. |
| `VERIFY_SSL` | No | `true` | Set to `false` to skip TLS certificate verification. Accepts `1`, `true`, `yes`, or `on` as true. |
| `API_TIMEOUT` | No | `30` | HTTP timeout in seconds. |

Only the credentials for the selected `AUTH_TYPE` are used. Both credentials for that type must be set.

## Usage

Start the server with the default stdio transport:

```bash
export API_BASE_URL=https://d42.example.com
export AUTH_TYPE=tauth
export AUTH_CLIENT_ID=your-key
export AUTH_CLIENT_SECRET=your-secret
doql-mcp
```

Serve over streamable HTTP instead:

```bash
doql-mcp --transport streamable-http --host 127.0.0.1 --port 8000
```

| Option | Default | Description |
| --- | --- | --- |
| `--transport` | `stdio` | `stdio` or `streamable-http`. |
| `--host` | `127.0.0.1` | Bind address for `streamable-http`. |
| `--port` | `8000` | Port for `streamable-http`. |

On startup the server downloads the data dictionary from Device42 and fails if it cannot. Logs are written to stderr, so stdout stays clean for the stdio transport.

You can also run the package as a module with `python -m doql_mcp`.

### MCP client configuration

Example stdio configuration for an MCP client:

```json
{
  "mcpServers": {
    "device42-doql": {
      "command": "doql-mcp",
      "env": {
        "API_BASE_URL": "https://d42.example.com",
        "AUTH_TYPE": "tauth",
        "AUTH_CLIENT_ID": "your-key",
        "AUTH_CLIENT_SECRET": "your-secret"
      }
    }
  }
}
```

## Tools

| Tool | Arguments | Description |
| --- | --- | --- |
| `query_doql` | `query: str`, `output_type: "json" \| "csv"` (default `json`) | Runs a read-only DOQL `SELECT` and returns the result. CSV results include a header row. |
| `list_schemas` | `search: str` (optional) | Lists view names, filtered by a case-insensitive substring. |
| `get_schema` | `name: str` | Returns the dictionary entry for one view, including its columns and data types. |

Example DOQL query:

```
SELECT name FROM view_device_v2 LIMIT 5
```

## Docker

Build the image:

```bash
docker build -t doql-mcp .
```

Run it with the streamable HTTP transport on port 8000, which is the image default:

```bash
docker run --rm -p 8000:8000 \
  -e API_BASE_URL=https://d42.example.com \
  -e AUTH_TYPE=tauth \
  -e AUTH_CLIENT_ID=your-key \
  -e AUTH_CLIENT_SECRET=your-secret \
  doql-mcp
```

The container runs as a non-root user (`app`, UID 1000).

## Project layout

```
src/doql_mcp/
  __main__.py    Entry point for `python -m doql_mcp`
  cli.py         Argument parsing, startup, and transport selection
  client.py      Async HTTP client for the Device42 API (auth, dictionary, DOQL)
  config.py      Environment-based settings and authentication checks
  dictionary.py  Converts the dictionary payload into a view-name mapping
  server.py      MCP server, tools, resources, and prompt
  skills/        DOQL workflow guide served as the device42-doql prompt
data/dd.json     Sample data dictionary snapshot (not read at runtime)
.github/skills/  Copy of the DOQL skill for VS Code Copilot (keep in sync with skills/)
Dockerfile       Container image definition
```

## Development

Run the server locally against a Device42 instance using the configuration above. Run the tests with `python -m unittest discover -s tests`.

## Notes

- The schema comes from the live Device42 instance and can differ between deployments.
- DOQL result sets can be large. Use `LIMIT`, select only the columns you need, and prefer `csv` for bulk exports.
