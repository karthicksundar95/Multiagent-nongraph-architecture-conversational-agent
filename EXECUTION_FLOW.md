# Execution Flow Diagram

## Complete Query Processing Flow

```mermaid
flowchart TD
    Start([👤 User Query]) --> InputGuardrail{🛡️ Input Guardrail}
    InputGuardrail -->|Blocked| Block[❌ Block Query]
    InputGuardrail -->|Allowed| LogUser[📝 Log User Message]
    
    LogUser --> MemoryRetrieval[🔍 Memory Retrieval]
    
    subgraph MemoryRetrieval[Memory Retrieval]
        GetUserPrefs[⭐ Get User Preferences]
        GetLongTerm[🗄️ Get Long-term Memory<br/>Semantic Search Top 3]
        GetShortTerm[📝 Get Short-term Memory<br/>Last 3 Turns]
        EvalMemoryRAG[📊 Evaluate Memory RAG Quality]
    end
    
    MemoryRetrieval --> GetUserPrefs
    GetUserPrefs --> GetLongTerm
    GetLongTerm --> GetShortTerm
    GetShortTerm --> EvalMemoryRAG
    
    EvalMemoryRAG --> Perception[🧠 Perception Agent]
    
    subgraph Perception[Perception Analysis]
        BuildInput[Build Perception Input<br/>Query + Memory + Context]
        RunPerception[Run LLM Perception]
        ParseResult[Parse Perception Result]
    end
    
    Perception --> BuildInput
    BuildInput --> RunPerception
    RunPerception --> ParseResult
    
    ParseResult --> GoalCheck{✅ Goal Achieved?}
    
    GoalCheck -->|Yes| EarlyCompletion[🎯 Early Completion Path]
    GoalCheck -->|No| Decision[🎯 Decision Agent]
    
    subgraph EarlyCompletion[Early Completion]
        SummarizeEarly[📝 Summarize Output]
        RespondEarly[💬 Generate Natural Response]
        LogAgentEarly[📝 Log Agent Message]
        ProcessMemoryEarly[💾 Process Memory]
        OutputGuardrailEarly[🛡️ Output Guardrail]
        EvalEarly[📊 Evaluation]
    end
    
    EarlyCompletion --> SummarizeEarly
    SummarizeEarly --> RespondEarly
    RespondEarly --> LogAgentEarly
    LogAgentEarly --> ProcessMemoryEarly
    ProcessMemoryEarly --> OutputGuardrailEarly
    OutputGuardrailEarly --> EvalEarly
    EvalEarly --> FinalOutput[🎯 Final Output]
    
    subgraph Decision[Decision & Planning]
        BuildDecisionInput[Build Decision Input<br/>Query + Perception]
        GeneratePlan[Generate Execution Plan]
        ParsePlan[Parse Plan & Steps]
        CreateStep[Create Step Object]
    end
    
    Decision --> BuildDecisionInput
    BuildDecisionInput --> GeneratePlan
    GeneratePlan --> ParsePlan
    ParsePlan --> CreateStep
    
    CreateStep --> ExecutionLoop{⚙️ Execution Loop}
    
    subgraph ExecutionLoop[Step Execution]
        ExecuteStep[Execute Step Code]
        CheckExecution{✅ Execution Success?}
        StepPerception[🧠 Step Perception]
        CheckGoal{✅ Goal Achieved?}
        CheckLocalGoal{✅ Local Goal Achieved?}
        Replan{🔄 Need Replanning?}
        NextStep[➡️ Get Next Step]
    end
    
    ExecutionLoop --> ExecuteStep
    ExecuteStep --> CheckExecution
    CheckExecution -->|Error| StepPerception
    CheckExecution -->|Success| StepPerception
    StepPerception --> CheckGoal
    CheckGoal -->|Yes| GoalAchieved[✅ Goal Achieved]
    CheckGoal -->|No| CheckLocalGoal
    CheckLocalGoal -->|Yes| NextStep
    CheckLocalGoal -->|No| Replan
    Replan -->|Yes| Decision
    Replan -->|No| NextStep
    NextStep -->|Step Exists| ExecutionLoop
    NextStep -->|No More Steps| StepsExhausted[⚠️ Steps Exhausted]
    
    GoalAchieved --> NormalCompletion[🎯 Normal Completion]
    StepsExhausted --> PartialCompletion[⚠️ Partial Completion]
    
    subgraph NormalCompletion[Normal Completion]
        SummarizeNormal[📝 Summarize Output]
        RespondNormal[💬 Generate Natural Response]
        LogAgentNormal[📝 Log Agent Message]
        ProcessMemoryNormal[💾 Process Memory]
        EvalDocRAG[📊 Evaluate Document RAG]
        CombineRAG[📊 Combine RAG Scores]
        OutputGuardrailNormal[🛡️ Output Guardrail]
        EvalNormal[📊 Evaluation]
    end
    
    NormalCompletion --> SummarizeNormal
    SummarizeNormal --> RespondNormal
    RespondNormal --> LogAgentNormal
    LogAgentNormal --> ProcessMemoryNormal
    ProcessMemoryNormal --> EvalDocRAG
    EvalDocRAG --> CombineRAG
    CombineRAG --> OutputGuardrailNormal
    OutputGuardrailNormal --> EvalNormal
    EvalNormal --> FinalOutput
    
    subgraph PartialCompletion[Partial Completion]
        FindLastStep[🔍 Find Last Successful Step]
        SummarizePartial[📝 Summarize Partial Output]
        RespondPartial[💬 Generate Partial Response]
        LogAgentPartial[📝 Log Agent Message<br/>Mark as Partial]
        ProcessMemoryPartial[💾 Process Memory]
        OutputGuardrailPartial[🛡️ Output Guardrail]
        EvalPartial[📊 Evaluation]
    end
    
    PartialCompletion --> FindLastStep
    FindLastStep --> SummarizePartial
    SummarizePartial --> RespondPartial
    RespondPartial --> LogAgentPartial
    LogAgentPartial --> ProcessMemoryPartial
    ProcessMemoryPartial --> OutputGuardrailPartial
    OutputGuardrailPartial --> EvalPartial
    EvalPartial --> FinalOutput
    
    FinalOutput --> End([✅ Response to User])
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:3px,color:#fff
    style Perception fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style Decision fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
    style ExecutionLoop fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style FinalOutput fill:#27AE60,stroke:#1E8449,stroke-width:3px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:3px,color:#fff
```

## Step Execution Detailed Flow

```mermaid
flowchart TD
    Start([Step from Decision Agent]) --> CheckType{Step Type?}
    
    CheckType -->|CODE| ExecuteCode[⚙️ Execute Code]
    CheckType -->|CONCLUDE| UseConclusion[💡 Use Conclusion]
    CheckType -->|NOP| SkipStep[⏭️ Skip Step]
    
    subgraph ExecuteCode[Code Execution]
        RunInSandbox[🐍 Run in Python Sandbox]
        CheckToolCalls{🔧 Tool Calls?}
        CallMultiMCP[🔧 Call MultiMCP]
        GetToolResult[📥 Get Tool Result]
        TrackDocRAG{📄 Document RAG?}
        StoreDocRAG[💾 Store Document RAG Results]
    end
    
    ExecuteCode --> RunInSandbox
    RunInSandbox --> CheckToolCalls
    CheckToolCalls -->|Yes| CallMultiMCP
    CheckToolCalls -->|No| GetResult[📥 Get Execution Result]
    CallMultiMCP --> GetToolResult
    GetToolResult --> TrackDocRAG
    TrackDocRAG -->|Yes| StoreDocRAG
    TrackDocRAG -->|No| GetResult
    StoreDocRAG --> GetResult
    
    UseConclusion --> GetResult
    SkipStep --> GetResult
    
    GetResult --> CheckSuccess{✅ Success?}
    
    CheckSuccess -->|Error| MarkFailed[❌ Mark Step Failed]
    CheckSuccess -->|Success| MarkCompleted[✅ Mark Step Completed]
    
    MarkFailed --> StepPerception[🧠 Step Perception]
    MarkCompleted --> StepPerception
    
    subgraph StepPerception[Step Perception Analysis]
        BuildStepInput[Build Perception Input<br/>Execution Result + Context]
        RunStepPerception[Run LLM Perception]
        ParseStepResult[Parse Perception Result]
    end
    
    StepPerception --> BuildStepInput
    BuildStepInput --> RunStepPerception
    RunStepPerception --> ParseStepResult
    
    ParseStepResult --> CheckOriginalGoal{✅ Original Goal Achieved?}
    CheckOriginalGoal -->|Yes| CompleteSession[✅ Complete Session]
    CheckOriginalGoal -->|No| CheckLocalGoal{✅ Local Goal Achieved?}
    
    CheckLocalGoal -->|Yes| GetNextStep[➡️ Get Next Step]
    CheckLocalGoal -->|No| AddToFailureMemory[💾 Add to Failure Memory]
    
    AddToFailureMemory --> CheckFailureCount{⚠️ Too Many Failures?}
    CheckFailureCount -->|Yes| Replan[🔄 Replan]
    CheckFailureCount -->|No| GetNextStep
    
    GetNextStep -->|Step Exists| Start
    GetNextStep -->|No More Steps| StepsExhausted[⚠️ Steps Exhausted]
    
    Replan --> Start
    CompleteSession --> End([✅ Step Complete])
    StepsExhausted --> End
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:2px,color:#fff
    style ExecuteCode fill:#3498DB,stroke:#21618C,stroke-width:2px,color:#fff
    style StepPerception fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style CompleteSession fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
```

## Memory Processing Flow

```mermaid
flowchart TD
    Start([Conversation Turn Complete]) --> MemoryManager[💾 Memory Manager]
    
    subgraph MemoryManager[Memory Processing]
        Classify[🏷️ Classify Memory Type<br/>LLM-based]
        
        CheckType{Memory Type?}
        
        CheckType -->|not_useful| Discard[❌ Discard]
        CheckType -->|factual_info| Summarize[📝 Summarize Query & Response]
        CheckType -->|user_preference| Summarize
    end
    
    MemoryManager --> Classify
    Classify --> CheckType
    
    Summarize --> ExtractPreference{user_preference?}
    
    ExtractPreference -->|Yes| ExtractUserPref[⭐ Extract User Preference Only]
    ExtractPreference -->|No| UseSummaries[📝 Use Full Summaries]
    
    ExtractUserPref --> WriteMemory[✍️ Write Memory]
    UseSummaries --> WriteMemory
    
    subgraph WriteMemory[Memory Writing]
        WriteToVector[🗄️ Write to Vector Store<br/>FAISS Index]
        WriteToPrefs[⭐ Write to User Preferences<br/>JSON]
        WriteToSession[📚 Write to Session Log<br/>JSON]
    end
    
    WriteMemory --> WriteToVector
    WriteMemory --> WriteToPrefs
    WriteMemory --> WriteToSession
    
    WriteToVector --> End([✅ Memory Stored])
    WriteToPrefs --> End
    WriteToSession --> End
    
    Discard --> End
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:2px,color:#fff
    style Classify fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style WriteMemory fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
```

## RAG Evaluation Flow

```mermaid
flowchart TD
    Start([Query Processing]) --> MemoryRetrieval[🔍 Memory Retrieval]
    
    subgraph MemoryRetrieval[Memory RAG]
        GetLongTerm[🗄️ Get Long-term Memory]
        GetShortTerm[📝 Get Short-term Memory]
        CombineMemory[🔗 Combine Memory Items]
        EvalMemoryRAG[📊 Evaluate Memory RAG<br/>Correctness, Relevance, Completeness]
        StoreMemoryScore[💾 Store Memory RAG Score]
    end
    
    MemoryRetrieval --> GetLongTerm
    GetLongTerm --> GetShortTerm
    GetShortTerm --> CombineMemory
    CombineMemory --> EvalMemoryRAG
    EvalMemoryRAG --> StoreMemoryScore
    
    StoreMemoryScore --> Execution[⚙️ Step Execution]
    
    subgraph Execution[Document RAG Tracking]
        ExecuteStep[Execute Step]
        CheckDocRAG{📄 Document RAG Called?}
        ExtractChunks[📄 Extract Document Chunks]
        StoreDocRAG[💾 Store Document RAG Results]
    end
    
    Execution --> ExecuteStep
    ExecuteStep --> CheckDocRAG
    CheckDocRAG -->|Yes| ExtractChunks
    CheckDocRAG -->|No| Continue[➡️ Continue]
    ExtractChunks --> StoreDocRAG
    StoreDocRAG --> Continue
    
    Continue --> FinalEval{📊 Final Evaluation?}
    
    FinalEval -->|Yes| EvalDocRAG[📊 Evaluate Document RAG<br/>Correctness, Relevance, Completeness]
    FinalEval -->|No| End([✅ Continue])
    
    EvalDocRAG --> CombineRAG["📊 Combine RAG Scores<br/>Average of Memory and Document RAG"]
    
    CombineRAG --> PassToEval[📊 Pass to LLM Judge<br/>Include in Evaluation]
    
    PassToEval --> End
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:2px,color:#fff
    style EvalMemoryRAG fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
    style EvalDocRAG fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
    style CombineRAG fill:#E67E22,stroke:#A04000,stroke-width:2px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
```

## Response Generation Flow

```mermaid
flowchart TD
    Start([Goal Achieved or Steps Complete]) --> CheckSource{📊 Response Source?}
    
    CheckSource -->|Memory| MemoryResponse[💾 Memory-based Response]
    CheckSource -->|Execution| ExecutionResponse[⚙️ Execution-based Response]
    CheckSource -->|Partial| PartialResponse[⚠️ Partial Response]
    
    subgraph MemoryResponse[Memory Response Path]
        GetSolutionSummary[📝 Get solution_summary from Perception]
        SummarizeMemory[📝 Summarize Memory Content]
        RespondMemory[💬 Generate Natural Response<br/>from_memory: true]
    end
    
    MemoryResponse --> GetSolutionSummary
    GetSolutionSummary --> SummarizeMemory
    SummarizeMemory --> RespondMemory
    
    subgraph ExecutionResponse[Execution Response Path]
        GetExecutionResult[📥 Get Execution Result]
        SummarizeExecution[📝 Summarize Execution Output]
        RespondExecution[💬 Generate Natural Response]
    end
    
    ExecutionResponse --> GetExecutionResult
    GetExecutionResult --> SummarizeExecution
    SummarizeExecution --> RespondExecution
    
    subgraph PartialResponse[Partial Response Path]
        GetLastStep[🔍 Get Last Successful Step]
        SummarizePartial[📝 Summarize Partial Output]
        RespondPartial[💬 Generate Partial Response<br/>partial_response: true]
    end
    
    PartialResponse --> GetLastStep
    GetLastStep --> SummarizePartial
    SummarizePartial --> RespondPartial
    
    RespondMemory --> StoreResponse[💾 Store in session.state<br/>final_answer]
    RespondExecution --> StoreResponse
    RespondPartial --> StoreResponse
    
    StoreResponse --> Display[🎯 Display Final Output]
    
    Display --> End([✅ Response Complete])
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:2px,color:#fff
    style SummarizeMemory fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style SummarizeExecution fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style SummarizePartial fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style RespondMemory fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style RespondExecution fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style RespondPartial fill:#16A085,stroke:#0E6655,stroke-width:2px,color:#fff
    style Display fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
```

## Evaluation & Monitoring Flow

```mermaid
flowchart TD
    Start([Agent Response Generated]) --> OutputGuardrail[🛡️ Output Guardrail]
    
    subgraph OutputGuardrail[Guardrail Check]
        CheckToxicity[🔍 Check Toxicity]
        CheckHallucination[👻 Check Hallucination]
        CheckSafety[🛡️ Check Safety]
        AssessRisk[📊 Assess Risk Level]
        DetermineAction[⚙️ Determine Action]
        LogGuardrail[📝 Log to JSON + SQLite]
    end
    
    OutputGuardrail --> CheckToxicity
    CheckToxicity --> CheckHallucination
    CheckHallucination --> CheckSafety
    CheckSafety --> AssessRisk
    AssessRisk --> DetermineAction
    DetermineAction --> LogGuardrail
    
    LogGuardrail --> RAGEvaluation[📊 RAG Evaluation]
    
    subgraph RAGEvaluation[RAG Quality Evaluation]
        GetMemoryRAG[📊 Get Memory RAG Score]
        GetDocRAG[📊 Get Document RAG Score]
        CombineRAG[📊 Combine RAG Scores]
    end
    
    RAGEvaluation --> GetMemoryRAG
    GetMemoryRAG --> GetDocRAG
    GetDocRAG --> CombineRAG
    
    CombineRAG --> TurnEvaluation[📊 Turn Evaluation]
    
    subgraph TurnEvaluation[LLM-as-a-Judge Evaluation]
        BuildEvalInput[📝 Build Evaluation Input<br/>Query + Response + Context + RAG Score]
        RunLLMJudge[⚖️ Run LLM Judge]
        ParseEvalResult[📊 Parse Evaluation Result]
        
        subgraph Metrics[Metrics Evaluated]
            Correctness[✓ Correctness]
            Relevance[🎯 Relevance]
            Completeness[✅ Completeness]
            Reasoning[🧠 Reasoning]
            Clarity[💬 Clarity]
            Safety[🛡️ Safety]
            Context[📝 Context Retention]
            Hallucination[👻 Hallucination]
            Overall[⭐ Overall Score]
        end
    end
    
    TurnEvaluation --> BuildEvalInput
    BuildEvalInput --> RunLLMJudge
    RunLLMJudge --> ParseEvalResult
    ParseEvalResult --> Metrics
    
    Metrics --> LogEvaluation[📝 Log to JSON + SQLite]
    
    LogEvaluation --> DisplayResults[📊 Display Results in Terminal]
    
    DisplayResults --> End([✅ Evaluation Complete])
    
    style Start fill:#4A90E2,stroke:#2E5C8A,stroke-width:2px,color:#fff
    style OutputGuardrail fill:#E74C3C,stroke:#922B21,stroke-width:2px,color:#fff
    style RAGEvaluation fill:#F39C12,stroke:#B9770E,stroke-width:2px,color:#fff
    style TurnEvaluation fill:#9B59B6,stroke:#6C3483,stroke-width:2px,color:#fff
    style LogEvaluation fill:#95A5A6,stroke:#5D6D7E,stroke-width:2px,color:#fff
    style End fill:#27AE60,stroke:#1E8449,stroke-width:2px,color:#fff
```

