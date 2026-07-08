# MCP Architecture Diagrams

This document contains Mermaid diagrams that explain how the MCP Learning Project works.

---

## 1. High-Level Architecture

This shows the overall structure: the Client communicates with the Server
through the MCP Protocol, and the Server delegates work to individual Tools.

```mermaid
graph TB
    subgraph Client["🖥️ MCP Client"]
        UI["Rich CLI / Chat UI"]
        CS["ClientSession"]
    end

    subgraph Transport["🔌 MCP Protocol (stdio)"]
        JSONRPC["JSON-RPC 2.0<br/>over stdin/stdout"]
    end

    subgraph Server["⚙️ MCP Server (FastMCP)"]
        FM["FastMCP Router"]
        subgraph Tools["🧰 Registered Tools"]
            T1["⏰ current_time"]
            T2["🔢 calculator"]
            T3["💬 random_quote"]
            T4["🌤️ weather"]
            T5["🆔 uuid_generator"]
        end
    end

    UI --> CS
    CS <--> JSONRPC
    JSONRPC <--> FM
    FM --> T1
    FM --> T2
    FM --> T3
    FM --> T4
    FM --> T5

    style Client fill:#1a1a2e,stroke:#16213e,color:#e94560
    style Transport fill:#0f3460,stroke:#16213e,color:#e94560
    style Server fill:#1a1a2e,stroke:#16213e,color:#e94560
    style Tools fill:#16213e,stroke:#0f3460,color:#e94560
```

---

## 2. Tool Discovery Sequence

This is one of MCP's key advantages over REST.
The client doesn't need to know tool endpoints in advance —
it discovers them dynamically.

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant C as 🖥️ Client
    participant S as ⚙️ Server

    Note over C,S: Connection Phase
    C->>S: initialize()
    S-->>C: Server capabilities & info

    Note over C,S: Discovery Phase
    C->>S: list_tools()
    S-->>C: Tool schemas (name, description, inputSchema)

    Note over C: Client now knows all available tools
    C->>U: Display tool menu
```

---

## 3. Tool Execution Sequence

Shows the complete request-response flow when a user calls a tool.

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant UI as 🎨 Rich UI
    participant C as 📡 ClientSession
    participant T as 🔌 stdio Transport
    participant S as ⚙️ FastMCP Server
    participant F as 🧰 Tool Function

    U->>UI: Selects tool & enters inputs
    UI->>C: call_tool(name, arguments)
    C->>T: JSON-RPC Request
    Note right of T: {"method": "tools/call",<br/>"params": {"name": "calculator",<br/>"arguments": {"a": 10, "b": 20,<br/>"operation": "add"}}}
    T->>S: stdin pipe
    S->>F: Route to @mcp.tool()
    F->>F: Validate with Pydantic
    F->>F: Execute business logic
    F-->>S: Return result dict
    S-->>T: JSON-RPC Response
    Note left of T: {"result": {"content": [<br/>{"type": "text",<br/>"text": "{\"success\": true,<br/>\"data\": {\"result\": 30}}"}]}}
    T-->>C: stdout pipe
    C-->>UI: Parse response
    UI-->>U: Pretty-print with Rich
```

---

## 4. MCP Request Flow (Text)

For students who prefer a text-based view:

```
User
 ↓
Client UI (Rich)
 ↓
ClientSession.call_tool()
 ↓
JSON-RPC 2.0 Request (serialized to JSON)
 ↓
stdio Transport (stdin pipe to server subprocess)
 ↓
FastMCP Server (deserializes, routes by tool name)
 ↓
@mcp.tool() Function (validates inputs, calls business logic)
 ↓
Tool Business Logic (tools.py — pure Python functions)
 ↓
JSON Response (serialized result)
 ↓
stdio Transport (stdout pipe back to client)
 ↓
ClientSession (deserializes response)
 ↓
Rich UI (pretty-prints JSON with syntax highlighting)
 ↓
User sees the result
```

---

## 5. Project File Map

```mermaid
graph LR
    subgraph Root["📁 mcp-learning-project"]
        PT["pyproject.toml"]
        RM["README.md"]
        GI[".gitignore"]
    end

    subgraph SRV["📁 server/"]
        SS["server.py<br/>(FastMCP + tools)"]
        ST["tools.py<br/>(business logic)"]
        SM["models.py<br/>(Pydantic)"]
        SQ["quotes.py<br/>(data)"]
    end

    subgraph CLI["📁 client/"]
        CC["client.py<br/>(interactive CLI)"]
        CH["chat.py<br/>(AI chat)"]
        CU["ui.py<br/>(Rich helpers)"]
    end

    subgraph DIA["📁 diagrams/"]
        DA["architecture.md"]
    end

    Root --> SRV
    Root --> CLI
    Root --> DIA

    SS --> ST
    SS --> SM
    ST --> SM
    ST --> SQ
    CC --> CU
    CC --> CH
    CH --> CU

    style Root fill:#2d3436,stroke:#636e72,color:#dfe6e9
    style SRV fill:#0984e3,stroke:#74b9ff,color:#dfe6e9
    style CLI fill:#6c5ce7,stroke:#a29bfe,color:#dfe6e9
    style DIA fill:#00b894,stroke:#55efc4,color:#dfe6e9
```
