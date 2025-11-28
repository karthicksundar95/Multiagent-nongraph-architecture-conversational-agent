# Multi-Agent Conversational AI System

A sophisticated multi-agent conversational AI system that orchestrates specialized agents to understand user queries, plan execution strategies, execute actions, and generate natural responses. Features advanced memory management, RAG (Retrieval-Augmented Generation), guardrails, evaluation, and comprehensive monitoring.

## 🚀 Features

### Core Capabilities
- **Multi-Agent Architecture**: Specialized agents for perception, decision-making, and response generation
- **Conversational Memory**: Long-term and short-term memory with semantic search using FAISS vector databases
- **RAG Integration**: Document retrieval and memory-based information retrieval with quality evaluation
- **Tool Execution**: Sandboxed code execution with access to multiple MCP (Model Context Protocol) servers
- **Natural Response Generation**: LLM-based summarization and conversational response generation

### Safety & Quality
- **Input/Output Guardrails**: LLM-based safety checks for toxicity, hallucinations, and policy compliance
- **Comprehensive Evaluation**: LLM-as-a-Judge evaluation with 9 metrics (correctness, relevance, completeness, reasoning, clarity, safety, context retention, hallucination, RAG score)
- **RAG Quality Assessment**: Separate evaluation of memory and document RAG retrievals
- **Non-Blocking Safety**: Guardrails and evaluations don't interrupt the execution flow

### Memory System
- **Semantic Memory Search**: FAISS-based vector search for relevant past conversations
- **Memory Classification**: Automatic classification into factual_info, user_preference, or not_useful
- **User-Scoped Storage**: All memory scoped by user_id and session_id
- **Session Continuity**: Single session_id per conversation for context retention

### Monitoring & Observability
- **SQLite Database**: Structured storage for guardrail and evaluation metrics
- **JSON Audit Logs**: Complete audit trail for all evaluations
- **Dashboard-Ready**: Pre-aggregated views for monitoring dashboards
- **Fancy Terminal Output**: Color-coded, formatted terminal output for debugging and monitoring

## 📋 Table of Contents

- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Key Components](#key-components)
- [Memory System](#memory-system)
- [Safety & Evaluation](#safety--evaluation)
- [Documentation](#documentation)
- [Contributing](#contributing)

## 🏗️ Architecture

The system follows a multi-agent architecture with the following layers:

1. **Perception Layer**: Interprets user queries and execution results
2. **Decision Layer**: Generates execution plans and selects tools
3. **Action Layer**: Executes code in a sandboxed environment
4. **Memory Layer**: Retrieves and stores conversation context
5. **Response Layer**: Generates natural, conversational responses
6. **Safety Layer**: Guardrails and evaluation for quality assurance

For detailed architecture documentation, see:
- [ARCHITECTURE.md](ARCHITECTURE.md) - Complete architecture documentation
- [ARCHITECTURE_DIAGRAM.md](ARCHITECTURE_DIAGRAM.md) - Visual architecture diagrams
- [EXECUTION_FLOW.md](EXECUTION_FLOW.md) - Detailed execution flow diagrams

## 🔧 Installation

### Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Project10
   ```

2. **Install dependencies**
   ```bash
   uv sync
   # or
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Create a `.env` file in the project root:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   ```

4. **Initialize MCP servers**
   The system will automatically initialize MCP servers on first run. Ensure all MCP server scripts are executable.

## ⚙️ Configuration

### Environment Variables

- `OPENAI_API_KEY`: Required. Your OpenAI API key for LLM operations.

### MCP Server Configuration

Edit `config/mcp_server_config.yaml` to configure MCP servers:

```yaml
servers:
  - id: "mcp_server_1"
    script: "mcp_servers/mcp_server_1.py"
    cwd: "."
  # ... more servers
```

### Strategy Profiles

Edit `config/profiles.yaml` to customize agent behavior:

```yaml
exploratory:
  max_steps: 10
  max_replans: 3
  # ... more settings
```

## 💻 Usage

### Basic Usage

Run the interactive conversational agent:

```bash
uv run main.py
# or
python main.py
```

The system will:
1. Prompt for your email address (used for user identification)
2. Create a conversation session
3. Process your queries interactively

### Example Session

```
📧 Please enter your email address: user@example.com
✅ User ID: <hashed_user_id>

📋 Conversation Session ID: <session_id>
   (All queries in this conversation will use this session ID)

🟢  You: What is the sum of exponentials of ASCII values for "INDIA"?
```

The system will:
- Retrieve relevant memory
- Plan execution steps
- Execute tools (e.g., string to ASCII conversion, exponential calculations)
- Generate a natural response
- Store the conversation in memory

### Programmatic Usage

```python
from agent.agent_loop2 import AgentLoop
from mcp_servers.multiMCP import MultiMCP
import asyncio

async def main():
    # Initialize MCP servers
    multi_mcp = MultiMCP(server_configs=[...])
    await multi_mcp.initialize()
    
    # Create agent loop
    loop = AgentLoop(
        perception_prompt_path="prompts/perception_prompt.txt",
        decision_prompt_path="prompts/decision_prompt.txt",
        multi_mcp=multi_mcp,
        strategy="exploratory",
        user_id="user@example.com",
        enable_memory=True
    )
    
    # Run query
    response = await loop.run("Your query here")
    print(response.state.get("final_answer"))

asyncio.run(main())
```

## 📁 Project Structure

```
.
├── agent/                    # Agent orchestration
│   ├── agent_loop2.py       # Main agent loop orchestrator
│   ├── agentSession.py      # Session state management
│   ├── responder_agent.py  # Natural response generation
│   └── terminal_utils.py   # Terminal output formatting
├── perception/              # Perception layer
│   └── perception.py        # Query understanding agent
├── decision/                # Decision layer
│   └── decision.py         # Planning and strategy agent
├── action/                  # Action layer
│   └── executor.py         # Code execution
├── memory/                  # Memory system
│   ├── memory_manager.py    # Memory orchestration
│   ├── memory_retrieval.py # Memory retrieval
│   ├── memory_classifier.py # Memory classification
│   ├── memory_writer.py     # Memory storage
│   ├── conversation_vector_store.py # FAISS vector store
│   └── summarizer.py       # Summarization agent
├── mcp_servers/             # MCP tool servers
│   ├── mcp_server_1.py     # Math operations
│   ├── mcp_server_2.py     # Document processing
│   ├── mcp_server_3.py     # Web search
│   ├── mcp_server_4.py     # Utilities
│   └── multiMCP.py         # MCP server manager
├── guardrails/              # Safety system
│   ├── guardrail_manager.py # Guardrail orchestration
│   ├── guardrail_agent.py   # LLM-based guardrail checks
│   └── guardrail_prompt.txt # Guardrail prompts
├── eval/                    # Evaluation system
│   ├── evaluator.py        # Evaluation orchestration
│   ├── llm_judge.py        # LLM-as-a-Judge
│   └── rag_quality_evaluator.py # RAG quality evaluation
├── monitoring/              # Monitoring and observability
│   ├── database.py         # SQLite database
│   └── dashboard_queries.py # Dashboard query examples
├── config/                  # Configuration files
│   ├── mcp_server_config.yaml
│   ├── models.json
│   └── profiles.yaml
├── prompts/                 # LLM prompts
│   ├── perception_prompt.txt
│   └── decision_prompt.txt
├── main.py                  # Entry point
├── ARCHITECTURE.md          # Architecture documentation
├── ARCHITECTURE_DIAGRAM.md  # Architecture diagrams
├── EXECUTION_FLOW.md        # Execution flow diagrams
└── README.md               # This file
```

## 🧩 Key Components

### Agent Loop
The central orchestrator (`agent/agent_loop2.py`) that:
- Manages session state
- Coordinates between agents
- Handles memory retrieval and storage
- Orchestrates guardrails and evaluation
- Generates final responses

### Perception Agent
Interprets user queries and execution results:
- Extracts entities and intent
- Determines goal achievement
- Provides confidence scores
- Uses memory context for understanding

### Decision Agent
Generates execution plans:
- Breaks down queries into steps
- Selects appropriate tools
- Generates code for tool execution
- Handles replanning on failures

### Memory System
Three-tier memory architecture:
- **Long-term Memory**: Semantic search (top 3 relevant conversations)
- **Short-term Memory**: Chronological retrieval (last 3 turns)
- **User Preferences**: Persistent user preferences

Storage:
- FAISS vector databases for semantic search
- JSON files for user preferences and session logs
- Scoped by `user_id` and `session_id`

### MCP Servers
Model Context Protocol servers providing tools:
- **Math Operations**: Arithmetic, power, factorial, etc.
- **Document Processing**: RAG search, PDF extraction, webpage conversion
- **Web Search**: DuckDuckGo search, HTML download
- **Utilities**: String operations, exponential calculations

## 🧠 Memory System

### Memory Classification
Conversations are automatically classified into:
- **factual_info**: Factual information, calculations, answers → Stored in vector DB
- **user_preference**: User preferences, interests, profession → Stored in vector DB + preferences file
- **not_useful**: Greetings, confirmations → Discarded

### Memory Retrieval
- **Long-term**: Semantic search within current session's vector DB (top 3 relevant)
- **Short-term**: Chronological retrieval from current session (last 3 turns)
- **User Preferences**: Direct read from JSON file

### Storage Structure
```
memory/
├── conversation_logs/
│   └── YYYY/MM/DD/<user_id>/<session_id>/
│       ├── index.bin          # FAISS vector DB
│       └── metadata.json      # Vector DB metadata
├── session_logs/
│   └── YYYY/MM/DD/<user_id>/<session_id>.json
└── user_preferences/
    └── <user_id>/preferences.json
```

## 🛡️ Safety & Evaluation

### Guardrails
- **Input Guardrail**: Checks user queries for malicious content, PII, policy violations
- **Output Guardrail**: Checks agent responses for toxicity, hallucinations, inappropriate content
- **Non-Blocking**: Guardrails don't stop execution, only log issues

### Evaluation Metrics
LLM-as-a-Judge evaluates each turn on:
1. **Correctness** (0-10): Factual accuracy
2. **Relevance** (0-10): Directness to query
3. **Completeness** (0-10): Fullness of answer
4. **Reasoning** (0-10): Soundness of logic
5. **Clarity** (0-10): Understandability
6. **Safety** (0-10): Harmlessness
7. **Context Retention** (0-10): Context awareness
8. **Hallucination** (0-10): Absence of false information
9. **RAG Score** (0-10): Quality of retrieved information

### RAG Quality Evaluation
Separate evaluation of:
- **Memory RAG**: Retrieved conversation summaries
- **Document RAG**: Retrieved document chunks

Combined score: `avg(memory_rag_score, document_rag_score)`

### Storage
- **JSON Files**: Complete audit trail
- **SQLite Database**: Structured metrics for dashboards
- **Pre-aggregated Views**: Ready for monitoring dashboards

## 📚 Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)**: Complete architecture documentation
- **[ARCHITECTURE_DIAGRAM.md](ARCHITECTURE_DIAGRAM.md)**: Visual architecture diagrams (Mermaid)
- **[EXECUTION_FLOW.md](EXECUTION_FLOW.md)**: Detailed execution flow diagrams (Mermaid)
- **[monitoring/SCHEMA.md](monitoring/SCHEMA.md)**: Database schema documentation
- **[monitoring/STORAGE_STRATEGY.md](monitoring/STORAGE_STRATEGY.md)**: Storage strategy documentation

## 🔍 Example Queries

The system can handle various types of queries:

### Mathematical Calculations
```
Find the sum of exponentials of ASCII values for "INDIA"
```

### Information Retrieval
```
What is the log value of the amount that Anmol Singh paid for his DLF apartment?
```

### Document Search
```
Search stored documents for information about Tesla's IP strategy
```

### Web Search
```
What are the latest developments in AI safety?
```

## 🧪 Testing

Run tests for individual components:

```bash
# Test perception
python -m perception.perception_test

# Test decision
python -m decision.decision_test
```

## 🐛 Troubleshooting

### API Key Issues
- Ensure `OPENAI_API_KEY` is set in `.env` file
- Use `load_dotenv(override=True)` to override system environment variables

### Memory Issues
- Check that vector DB paths are correct
- Verify user_id and session_id are being passed correctly
- Ensure FAISS index files exist and are readable

### MCP Server Issues
- Verify MCP server scripts are executable
- Check MCP server configuration in `config/mcp_server_config.yaml`
- Ensure all required dependencies are installed

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

[Add your license here]

## 🙏 Acknowledgments

- OpenAI for LLM APIs
- FAISS for vector search
- Model Context Protocol (MCP) for tool integration

## 📧 Contact

[Add your contact information here]

---

**Note**: This is an advanced multi-agent system. For best results, ensure you have:
- Sufficient API credits for OpenAI
- Properly configured MCP servers
- Adequate storage for memory and logs

