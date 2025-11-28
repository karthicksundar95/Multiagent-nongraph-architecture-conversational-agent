# Multi-Agent System Architecture Diagram

## System Architecture Overview

```mermaid
graph TB
    subgraph "User Interface"
        User[👤 User]
        Main[📱 main.py]
    end
    
    subgraph "Core Orchestration"
        AgentLoop[🔄 AgentLoop<br/>Orchestrator]
        Session[📋 AgentSession<br/>State Management]
    end
    
    subgraph "Agent Layer"
        Perception[🧠 Perception Agent<br/>Query Understanding]
        Decision[🎯 Decision Agent<br/>Planning & Strategy]
        Summarizer[📝 Summarization Agent<br/>Output Summarization]
        Responder[💬 Responder Agent<br/>Natural Response]
    end
    
    subgraph "Execution Layer"
        Executor[⚙️ Action Executor<br/>Code Execution]
        MultiMCP[🔧 MultiMCP<br/>Tool Manager]
    end
    
    subgraph "MCP Servers"
        MCP1[📊 MCP Server 1<br/>Math Operations]
        MCP2[📄 MCP Server 2<br/>Document Processing]
        MCP3[🌐 MCP Server 3<br/>Web Search]
        MCP4[🛠️ MCP Server 4<br/>Utilities]
    end
    
    subgraph "Memory System"
        MemoryRetrieval[🔍 Memory Retrieval]
        MemoryManager[💾 Memory Manager]
        MemoryClassifier[🏷️ Memory Classifier]
        MemoryWriter[✍️ Memory Writer]
        VectorStore[🗄️ Conversation Vector Store<br/>FAISS]
        UserPrefs[⭐ User Preferences<br/>JSON]
    end
    
    subgraph "Safety & Quality"
        GuardrailMgr[🛡️ Guardrail Manager]
        GuardrailAgent[🔍 Guardrail Agent]
        Evaluator[📊 Evaluator]
        LLMJudge[⚖️ LLM Judge]
        RAGEvaluator[📈 RAG Quality Evaluator]
    end
    
    subgraph "Storage Layer"
        ConvLogs[💬 Conversation Logs<br/>FAISS Vector DB]
        SessionLogs[📚 Session Logs<br/>JSON]
        GuardrailLogs[🛡️ Guardrail Logs<br/>JSON + SQLite]
        EvalLogs[📊 Evaluation Logs<br/>JSON + SQLite]
        MonitorDB[(🗄️ Monitoring DB<br/>SQLite)]
    end
    
    User --> Main
    Main --> AgentLoop
    AgentLoop --> Session
    AgentLoop --> Perception
    AgentLoop --> Decision
    AgentLoop --> MemoryRetrieval
    AgentLoop --> GuardrailMgr
    AgentLoop --> Evaluator
    AgentLoop --> Summarizer
    AgentLoop --> Responder
    
    Perception --> MemoryRetrieval
    Decision --> Executor
    Executor --> MultiMCP
    MultiMCP --> MCP1
    MultiMCP --> MCP2
    MultiMCP --> MCP3
    MultiMCP --> MCP4
    
    MemoryRetrieval --> VectorStore
    MemoryRetrieval --> UserPrefs
    MemoryManager --> MemoryClassifier
    MemoryManager --> MemoryWriter
    MemoryWriter --> VectorStore
    MemoryWriter --> UserPrefs
    MemoryWriter --> SessionLogs
    
    GuardrailMgr --> GuardrailAgent
    GuardrailMgr --> GuardrailLogs
    GuardrailMgr --> MonitorDB
    
    Evaluator --> LLMJudge
    Evaluator --> RAGEvaluator
    Evaluator --> EvalLogs
    Evaluator --> MonitorDB
    
    VectorStore --> ConvLogs
    SessionLogs --> SessionLogs
    GuardrailLogs --> MonitorDB
    EvalLogs --> MonitorDB
    
    style AgentLoop fill:#4A90E2,stroke:#2E5C8A,stroke-width:3px,color:#fff
    style Perception fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style Decision fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
    style MemoryRetrieval fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style GuardrailMgr fill:#E74C3C,stroke:#922B21,stroke-width:2px,color:#fff
    style Evaluator fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
    style VectorStore fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style MonitorDB fill:#95A5A6,stroke:#5D6D7E,stroke-width:2px,color:#fff
```

## Memory System Architecture

```mermaid
graph LR
    subgraph "Memory Retrieval Flow"
        Query[User Query]
        MemoryRetrieval[Memory Retrieval]
        
        subgraph "Retrieval Types"
            LongTerm[🔍 Long-term Memory<br/>Semantic Search<br/>Top 3 Relevant]
            ShortTerm[📝 Short-term Memory<br/>Chronological<br/>Last 3 Turns]
            UserPrefs[⭐ User Preferences<br/>Direct Read]
        end
        
        Query --> MemoryRetrieval
        MemoryRetrieval --> LongTerm
        MemoryRetrieval --> ShortTerm
        MemoryRetrieval --> UserPrefs
        
        LongTerm --> VectorDB[🗄️ FAISS Vector DB<br/>conversation_logs/<br/>YYYY/MM/DD/<br/>user_id/session_id/]
        ShortTerm --> VectorDB
        UserPrefs --> PrefsFile[📄 JSON File<br/>user_preferences/<br/>user_id/preferences.json]
    end
    
    subgraph "Memory Storage Flow"
        Turn[Conversation Turn]
        MemoryManager[Memory Manager]
        Classifier[Memory Classifier<br/>LLM-based]
        
        subgraph "Classification"
            Factual[📊 factual_info]
            Preference[⭐ user_preference]
            NotUseful[❌ not_useful]
        end
        
        Summarizer[Summarization Agent<br/>Query + Response]
        MemoryWriter[Memory Writer]
        
        Turn --> MemoryManager
        MemoryManager --> Classifier
        Classifier --> Factual
        Classifier --> Preference
        Classifier --> NotUseful
        
        Factual --> Summarizer
        Preference --> Summarizer
        NotUseful --> Discard[Discard]
        
        Summarizer --> MemoryWriter
        MemoryWriter --> VectorDB
        MemoryWriter --> PrefsFile
        MemoryWriter --> SessionLog[📚 Session Log<br/>JSON]
    end
    
    style VectorDB fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style PrefsFile fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style Classifier fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style MemoryWriter fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
```

## Safety & Quality Assurance Architecture

```mermaid
graph TB
    subgraph "Input Processing"
        UserInput[User Input]
        InputGuardrail[🛡️ Input Guardrail]
        GuardrailAgent[Guardrail Agent<br/>LLM-based]
    end
    
    subgraph "Output Processing"
        AgentOutput[Agent Output]
        OutputGuardrail[🛡️ Output Guardrail]
        RAGEval[📈 RAG Evaluation]
    end
    
    subgraph "Evaluation System"
        Evaluator[📊 Evaluator]
        LLMJudge[⚖️ LLM Judge]
        
        subgraph "Evaluation Metrics"
            Correctness[✓ Correctness]
            Relevance[🎯 Relevance]
            Completeness[✅ Completeness]
            Reasoning[🧠 Reasoning]
            Clarity[💬 Clarity]
            Safety[🛡️ Safety]
            Context[📝 Context Retention]
            Hallucination[👻 Hallucination]
            RAGScore[📊 RAG Score]
        end
    end
    
    subgraph "Storage"
        GuardrailJSON[📄 Guardrail JSON Logs]
        EvalJSON[📄 Evaluation JSON Logs]
        MonitorDB[(🗄️ SQLite Database)]
    end
    
    UserInput --> InputGuardrail
    InputGuardrail --> GuardrailAgent
    GuardrailAgent --> GuardrailJSON
    GuardrailAgent --> MonitorDB
    
    AgentOutput --> OutputGuardrail
    OutputGuardrail --> GuardrailAgent
    AgentOutput --> RAGEval
    RAGEval --> EvalJSON
    
    AgentOutput --> Evaluator
    Evaluator --> LLMJudge
    LLMJudge --> Correctness
    LLMJudge --> Relevance
    LLMJudge --> Completeness
    LLMJudge --> Reasoning
    LLMJudge --> Clarity
    LLMJudge --> Safety
    LLMJudge --> Context
    LLMJudge --> Hallucination
    RAGEval --> RAGScore
    
    Correctness --> EvalJSON
    Relevance --> EvalJSON
    Completeness --> EvalJSON
    Reasoning --> EvalJSON
    Clarity --> EvalJSON
    Safety --> EvalJSON
    Context --> EvalJSON
    Hallucination --> EvalJSON
    RAGScore --> EvalJSON
    
    EvalJSON --> MonitorDB
    
    style InputGuardrail fill:#E74C3C,stroke:#922B21,stroke-width:2px,color:#fff
    style OutputGuardrail fill:#E74C3C,stroke:#922B21,stroke-width:2px,color:#fff
    style Evaluator fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
    style MonitorDB fill:#95A5A6,stroke:#5D6D7E,stroke-width:2px,color:#fff
```

## Tool Execution Architecture

```mermaid
graph TB
    subgraph "Decision Layer"
        Decision[🎯 Decision Agent]
        Plan[Execution Plan]
        Step[Step with Code]
    end
    
    subgraph "Execution Layer"
        Executor[⚙️ Action Executor]
        Sandbox[🐍 Python Sandbox]
        MultiMCP[🔧 MultiMCP]
    end
    
    subgraph "MCP Server 1: Math"
        MathTools[➕ add<br/>➖ subtract<br/>✖️ multiply<br/>➗ divide<br/>🔢 power<br/>📐 factorial]
    end
    
    subgraph "MCP Server 2: Documents"
        DocTools[📄 RAG Search<br/>🌐 Webpage Convert<br/>📑 PDF Extract]
    end
    
    subgraph "MCP Server 3: Web"
        WebTools[🔍 DuckDuckGo Search<br/>⬇️ HTML Download]
    end
    
    subgraph "MCP Server 4: Utilities"
        UtilTools[🔤 String Ops<br/>📊 Exponential Sum]
    end
    
    Decision --> Plan
    Plan --> Step
    Step --> Executor
    Executor --> Sandbox
    Sandbox --> MultiMCP
    MultiMCP --> MathTools
    MultiMCP --> DocTools
    MultiMCP --> WebTools
    MultiMCP --> UtilTools
    
    MathTools --> Result[Execution Result]
    DocTools --> Result
    WebTools --> Result
    UtilTools --> Result
    
    Result --> Perception[🧠 Step Perception]
    
    style Decision fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
    style Executor fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style MultiMCP fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style Perception fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
```

## Data Storage Architecture

```mermaid
graph TB
    subgraph "Memory Storage"
        ConvVector[🗄️ Conversation Vector Store<br/>FAISS Index]
        ConvPath[📁 conversation_logs/<br/>YYYY/MM/DD/<br/>user_id/session_id/]
        SessionLog[📚 Session Logs<br/>JSON]
        SessionPath[📁 session_logs/<br/>YYYY/MM/DD/<br/>user_id/session_id.json]
        UserPref[⭐ User Preferences<br/>JSON]
        PrefPath[📁 user_preferences/<br/>user_id/preferences.json]
    end
    
    subgraph "Evaluation Storage"
        GuardrailJSON[🛡️ Guardrail Logs<br/>JSON]
        GuardrailPath[📁 guardrails/evaluations/<br/>YYYY/MM/DD/<br/>user_id/session_id/]
        EvalJSON[📊 Evaluation Logs<br/>JSON]
        EvalPath[📁 eval/evaluations/<br/>YYYY/MM/DD/<br/>user_id/session_id.json]
    end
    
    subgraph "Database Storage"
        MonitorDB[(🗄️ SQLite Database<br/>monitoring.db)]
        
        subgraph "Tables"
            GuardrailTable[guardrail_evaluations]
            EvalTable[eval_evaluations]
        end
        
        subgraph "Views"
            GuardrailMetrics[guardrail_metrics]
            EvalMetrics[eval_metrics]
        end
    end
    
    ConvVector --> ConvPath
    SessionLog --> SessionPath
    UserPref --> PrefPath
    
    GuardrailJSON --> GuardrailPath
    GuardrailJSON --> MonitorDB
    EvalJSON --> EvalPath
    EvalJSON --> MonitorDB
    
    MonitorDB --> GuardrailTable
    MonitorDB --> EvalTable
    GuardrailTable --> GuardrailMetrics
    EvalTable --> EvalMetrics
    
    style ConvVector fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style MonitorDB fill:#95A5A6,stroke:#5D6D7E,stroke-width:2px,color:#fff
    style GuardrailTable fill:#E74C3C,stroke:#922B21,stroke-width:2px,color:#fff
    style EvalTable fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
```

