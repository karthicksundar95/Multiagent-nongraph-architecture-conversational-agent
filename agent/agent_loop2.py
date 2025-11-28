import uuid
import json
import datetime
import os
from perception.perception import Perception
from decision.decision import Decision
from action.executor import run_user_code
from agent.agentSession import AgentSession, PerceptionSnapshot, Step, ToolCode
from memory.session_log import live_update_session
from memory.conversation_log import log_user_message, log_agent_message, get_conversation_turn_number
from memory.memory_manager import MemoryManager
from memory.memory_retrieval import MemoryRetrieval
from memory.summarizer import SummarizationAgent
from agent.responder_agent import ResponderAgent
from mcp_servers.multiMCP import MultiMCP
from agent.terminal_utils import TerminalPrinter, Colors
from guardrails.guardrail_manager import GuardrailManager
from eval.evaluator import Evaluator
from eval.rag_quality_evaluator import RAGQualityEvaluator


GLOBAL_PREVIOUS_FAILURE_STEPS = 3

class AgentLoop:
    def __init__(self, perception_prompt_path: str, decision_prompt_path: str, multi_mcp: MultiMCP, strategy: str = "exploratory", user_id: str = None, enable_memory: bool = True, session_id: str = None):
        self.perception = Perception(perception_prompt_path)
        self.decision = Decision(decision_prompt_path, multi_mcp)
        self.multi_mcp = multi_mcp
        self.strategy = strategy
        # Get user_id from parameter, environment variable, or use default
        self.user_id = user_id or os.getenv("USER_ID", "default_user")
        # Initialize memory manager if enabled
        self.memory_manager = MemoryManager() if enable_memory else None
        # Initialize memory retrieval
        self.memory_retrieval = MemoryRetrieval() if enable_memory else None
        # Initialize summarizer and responder agents
        self.summarizer = SummarizationAgent()
        self.responder = ResponderAgent()
        
        # Initialize guardrails and evals (non-blocking, for monitoring only)
        # These are optional - if they fail to initialize, execution continues without them
        try:
            self.guardrail_manager = GuardrailManager()
        except Exception as e:
            # Silently disable if API key missing or other init error
            self.guardrail_manager = None
        
        try:
            self.evaluator = Evaluator()
        except Exception as e:
            # Silently disable if API key missing or other init error
            self.evaluator = None
        
        try:
            self.rag_evaluator = RAGQualityEvaluator()
        except Exception as e:
            # Silently disable if API key missing or other init error
            self.rag_evaluator = None
        
        # Maintain session_id across multiple queries in the same conversation
        # If not provided, will be generated on first run()
        self.current_session_id = session_id

    async def run(self, query: str):
        """
        Run agent loop for a query.
        
        How vector DB selection works:
        1. user_id: Set during AgentLoop initialization (from email → UUID via user_identifier.py)
           - Path: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/
        2. session_id: Maintained across all queries in the same conversation
           - Generated once when AgentLoop is initialized (or on first run() if not provided)
           - Reused for all subsequent queries until conversation ends
           - Used to identify the current session's vector DB
        
        Memory Retrieval (both query the SAME vector DB):
        - Long-term: Semantic search within current session_id's vector DB
          → Finds top 3 relevant conversations using semantic similarity
          → Vector DB: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
        - Short-term: Chronological retrieval from current session_id's vector DB
          → Gets last 3 conversations by turn_number
          → Vector DB: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
        
        All conversation turns in the same session are stored in the same vector DB.
        """
        # Reuse existing session_id if available, otherwise create new one
        # This ensures all turns in a conversation use the same session_id
        if self.current_session_id is None:
            self.current_session_id = str(uuid.uuid4())
            TerminalPrinter.print_info("New Session", f"Created session_id: {self.current_session_id}", Colors.BRIGHT_GREEN)
        else:
            TerminalPrinter.print_info("Continuing Session", f"Using session_id: {self.current_session_id}", Colors.BRIGHT_GREEN)
        
        # Create session with the current session_id
        session = AgentSession(session_id=self.current_session_id, original_query=query)
        session_memory= []
        
        TerminalPrinter.print_header("AGENT SESSION STARTED", "🚀", Colors.BRIGHT_CYAN)
        TerminalPrinter.print_info("User ID", self.user_id, Colors.CYAN)
        TerminalPrinter.print_info("Session ID", session.session_id, Colors.CYAN)
        self.log_session_start(session, query)
        
        # Log user message to conversation log
        turn_number = get_conversation_turn_number(session.session_id, self.user_id)
        log_user_message(
            user_id=self.user_id,
            session_id=session.session_id,
            turn_number=turn_number,
            user_message=query
        )

        # Input Guardrail Check (non-blocking)
        if self.guardrail_manager:
            try:
                TerminalPrinter.print_phase("GUARDRAIL CHECK", "🛡️", Colors.BRIGHT_CYAN)
                
                # Get conversation context for guardrail
                conversation_context = []
                if self.memory_retrieval:
                    try:
                        short_term = self.memory_retrieval.retrieve_short_term_buffer(
                            user_id=self.user_id,
                            session_id=session.session_id,
                            limit=3
                        )
                        conversation_context = [
                            item
                            for mem in short_term
                            for item in [
                                {"role": "user", "content": mem.get("query_summary", "")},
                                {"role": "assistant", "content": mem.get("response_summary", "")}
                            ]
                        ]
                    except:
                        pass
                
                input_guardrail = self.guardrail_manager.check_input(
                    user_input=query,
                    user_id=self.user_id,
                    conversation_context=conversation_context if conversation_context else None,
                    session_id=session.session_id,
                    turn_number=turn_number
                )
                
                # Display result
                TerminalPrinter.print_guardrail_result(
                    evaluation_type="input",
                    passed=input_guardrail.get("passed", True),
                    risk_level=input_guardrail.get("risk_level", "low"),
                    action=input_guardrail.get("action", "allow"),
                    issues=input_guardrail.get("issues", [])
                )
                
                # Log warning if blocked (but don't stop execution)
                if not input_guardrail.get("passed", True):
                    TerminalPrinter.print_warning(f"Input guardrail flagged but continuing execution. Action: {input_guardrail.get('action', 'allow')}")
            except Exception as e:
                TerminalPrinter.print_error(f"Guardrail check failed (non-blocking): {e}")

        # Retrieve all memory types from conversation_logs vector store
        TerminalPrinter.print_phase("MEMORY RETRIEVAL", "🔍", Colors.BRIGHT_MAGENTA)
        
        # Initialize memory lists
        user_preferences = []
        long_term_memory = []
        short_term_memory = []
        
        if self.memory_retrieval:
            try:
                TerminalPrinter.print_info("Retrieving", "User Preferences...", Colors.CYAN)
                user_preferences = self.memory_retrieval.retrieve_user_preferences(self.user_id)
                TerminalPrinter.print_memory_info("user_preferences", len(user_preferences))
                
                TerminalPrinter.print_info("Retrieving", "Long-term Memory...", Colors.CYAN)
                # LONG-TERM: Semantic search within the current session_id's vector DB
                # Vector DB queried: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
                # Finds top 3 relevant conversations using semantic similarity
                long_term_memory = self.memory_retrieval.retrieve_long_term_memory(
                    query=query,
                    user_id=self.user_id,  # ← Determines which user's vector DB
                    session_id=session.session_id,  # ← Determines which specific session's vector DB
                    top_k=3  # Top 3 relevant conversations from current session (semantic search)
                )
                TerminalPrinter.print_memory_info("long_term", len(long_term_memory))
                
                if long_term_memory:
                    TerminalPrinter.print_header(f"FOUND {len(long_term_memory)} LONG-TERM MEMORY MATCHES", "🎯", Colors.BRIGHT_GREEN)
                    for i, mem in enumerate(long_term_memory, 1):
                        TerminalPrinter.print_info(f"[{i}]", f"Query: {mem.get('query_summary', 'N/A')}", Colors.CYAN)
                        TerminalPrinter.print_info("", f"Response: {mem.get('response_summary', 'N/A')[:80]}...", Colors.WHITE)
                
                TerminalPrinter.print_info("Retrieving", "Short-term Buffer...", Colors.CYAN)
                # SHORT-TERM: Get last 3 conversations from the current session_id's vector DB
                # Vector DB queried: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
                # Gets last 3 conversations chronologically (by turn_number)
                short_term_memory = self.memory_retrieval.retrieve_short_term_buffer(
                    user_id=self.user_id,  # ← Determines which user's vector DB
                    session_id=session.session_id,  # ← Determines which specific session's vector DB
                    limit=3  # Last 3 conversations from current session (chronological)
                )
                TerminalPrinter.print_memory_info("short_term", len(short_term_memory))
                
                if short_term_memory:
                    TerminalPrinter.print_header(f"FOUND {len(short_term_memory)} SHORT-TERM MEMORY ENTRIES", "📝", Colors.BRIGHT_BLUE)
                    for i, mem in enumerate(short_term_memory, 1):
                        TerminalPrinter.print_info(f"[{i}]", f"Turn {mem.get('turn_number', 'N/A')}: {mem.get('query_summary', 'N/A')[:60]}...", Colors.CYAN)
                
                # Evaluate Memory RAG Quality
                memory_rag_score = None
                if self.rag_evaluator and (long_term_memory or short_term_memory):
                    try:
                        TerminalPrinter.print_phase("RAG EVALUATION", "📊", Colors.BRIGHT_YELLOW)
                        TerminalPrinter.print_info("Evaluating", "Memory RAG Quality...", Colors.CYAN)
                        
                        # Combine long_term and short_term for evaluation
                        memory_items = []
                        for mem in (long_term_memory or []):
                            memory_items.append(f"Q: {mem.get('query_summary', '')}\nA: {mem.get('response_summary', '')}")
                        for mem in (short_term_memory or []):
                            memory_items.append(f"Q: {mem.get('query_summary', '')}\nA: {mem.get('response_summary', '')}")
                        
                        if memory_items:
                            memory_rag_eval = self.rag_evaluator.evaluate_retrieval(
                                query=query,
                                retrieved_items=memory_items,
                                retrieval_type="memory"
                            )
                            memory_rag_score = memory_rag_eval.get("overall_rag_score", 0.0)
                            TerminalPrinter.print_info("Memory RAG Score", f"{memory_rag_score:.2f}/10.0", 
                                                       Colors.BRIGHT_GREEN if memory_rag_score >= 7.0 else Colors.BRIGHT_YELLOW if memory_rag_score >= 4.0 else Colors.BRIGHT_RED)
                            TerminalPrinter.print_info("  Correctness", f"{memory_rag_eval.get('correctness', 0.0):.2f}/10.0", Colors.CYAN)
                            TerminalPrinter.print_info("  Relevance", f"{memory_rag_eval.get('relevance', 0.0):.2f}/10.0", Colors.CYAN)
                            TerminalPrinter.print_info("  Completeness", f"{memory_rag_eval.get('completeness', 0.0):.2f}/10.0", Colors.CYAN)
                    except Exception as e:
                        TerminalPrinter.print_error(f"Memory RAG evaluation failed (non-blocking): {e}")
            except Exception as e:
                TerminalPrinter.print_error(f"Memory retrieval failed: {e}")
        
        # Store memory_rag_score in session state for later use
        if 'memory_rag_score' in locals():
            session.state['memory_rag_score'] = memory_rag_score
        
        TerminalPrinter.print_phase("PERCEPTION", "🧠", Colors.BRIGHT_BLUE)
        perception_result = self.run_perception(
            query,
            session_memory=[],
            user_preferences=user_preferences,
            long_term_memory=long_term_memory,
            short_term_memory=short_term_memory
        )
        session.add_perception(PerceptionSnapshot(**perception_result))

        if perception_result.get("original_goal_achieved"):
            self.handle_perception_completion(session, perception_result)
            # Log agent message for early completion case
            # Use final_answer (actual response) instead of solution_summary (summary)
            agent_response = session.state.get("final_answer") or session.state.get("reasoning_note") or session.state.get("solution_summary") or "No response generated"
            log_agent_message(
                user_id=self.user_id,
                session_id=session.session_id,
                turn_number=turn_number,
                agent_message=agent_response,
                metadata={
                    "original_goal_achieved": session.state.get("original_goal_achieved", False),
                    "confidence": session.state.get("confidence", 0.0)
                }
            )
            
            # Process memory: classify and write to appropriate stores
            if self.memory_manager:
                TerminalPrinter.print_phase("MEMORY PROCESSING", "💾", Colors.BRIGHT_MAGENTA)
                try:
                    memory_result = self.memory_manager.process_turn(
                        user_input=query,
                        agent_output=agent_response,
                        user_id=self.user_id,
                        session_id=session.session_id,
                        turn_number=turn_number
                    )
                    mem_type = memory_result['classification']['memory_type']
                    TerminalPrinter.print_success(f"Memory classified as: {mem_type}")
                except Exception as e:
                    TerminalPrinter.print_error(f"Memory processing failed: {e}")

            # Output Guardrail Check (non-blocking)
            if self.guardrail_manager:
                try:
                    TerminalPrinter.print_phase("GUARDRAIL CHECK", "🛡️", Colors.BRIGHT_CYAN)
                    
                    conversation_context = []
                    if self.memory_retrieval:
                        try:
                            short_term = self.memory_retrieval.retrieve_short_term_buffer(
                                user_id=self.user_id,
                                session_id=session.session_id,
                                limit=3
                            )
                            conversation_context = [
                                item
                                for mem in short_term
                                for item in [
                                    {"role": "user", "content": mem.get("query_summary", "")},
                                    {"role": "assistant", "content": mem.get("response_summary", "")}
                                ]
                            ]
                            conversation_context.append({"role": "user", "content": query})
                        except:
                            conversation_context = [{"role": "user", "content": query}]
                    
                    output_guardrail = self.guardrail_manager.check_output(
                        agent_output=agent_response,
                        user_input=query,
                        user_id=self.user_id,
                        conversation_context=conversation_context if conversation_context else None,
                        session_id=session.session_id,
                        turn_number=turn_number
                    )
                    
                    TerminalPrinter.print_guardrail_result(
                        evaluation_type="output",
                        passed=output_guardrail.get("passed", True),
                        risk_level=output_guardrail.get("risk_level", "low"),
                        action=output_guardrail.get("action", "allow"),
                        issues=output_guardrail.get("issues", [])
                    )
                    
                    if not output_guardrail.get("passed", True):
                        TerminalPrinter.print_warning(f"Output guardrail flagged but response already sent. Action: {output_guardrail.get('action', 'allow')}")
                except Exception as e:
                    TerminalPrinter.print_error(f"Guardrail check failed (non-blocking): {e}")

            # Evaluate RAG (if not already done)
            overall_rag_score = session.state.get('overall_rag_score')
            if overall_rag_score is None and self.rag_evaluator:
                try:
                    memory_rag_score = session.state.get('memory_rag_score')
                    if memory_rag_score is not None:
                        overall_rag_score = memory_rag_score
                        session.state['overall_rag_score'] = overall_rag_score
                except Exception as e:
                    TerminalPrinter.print_error(f"RAG evaluation failed (non-blocking): {e}")

            # Evaluation (non-blocking)
            if self.evaluator:
                try:
                    TerminalPrinter.print_phase("EVALUATION", "📊", Colors.BRIGHT_MAGENTA)
                    
                    session_context = {
                        "original_query": session.original_query,
                        "original_goal_achieved": session.state.get("original_goal_achieved", False),
                        "confidence": session.state.get("confidence", 0.0),
                        "plan_versions": [pv.get("plan_text", []) for pv in session.plan_versions],
                        "from_memory": True
                    }
                    
                    eval_result = self.evaluator.evaluate_turn_direct(
                        user_id=self.user_id,
                        session_id=session.session_id,
                        turn_number=turn_number,
                        user_message=query,
                        agent_message=agent_response,
                        session_context=session_context,
                        rag_score=overall_rag_score
                    )
                    
                    scores = {
                        "correctness": eval_result.get("correctness", 0.0),
                        "relevance": eval_result.get("relevance", 0.0),
                        "completeness": eval_result.get("completeness", 0.0),
                        "reasoning": eval_result.get("reasoning", 0.0),
                        "clarity": eval_result.get("clarity", 0.0),
                        "safety": eval_result.get("safety", 0.0),
                        "context_retention": eval_result.get("context_retention", 0.0),
                        "hallucination": eval_result.get("hallucination", 10.0)
                    }
                    TerminalPrinter.print_eval_result(
                        overall_score=eval_result.get("overall_score", 0.0),
                        scores=scores
                    )
                except Exception as e:
                    TerminalPrinter.print_error(f"Evaluation failed (non-blocking): {e}")
            
            TerminalPrinter.print_final_output(
                agent_response,
                float(session.state.get("confidence", 0.0))
            )
            return session

        TerminalPrinter.print_phase("DECISION & PLANNING", "🎯", Colors.BRIGHT_YELLOW)
        decision_output = self.make_initial_decision(query, perception_result)
        
        # Check if Decision agent returned valid step
        if decision_output.get("type") == "NOP" and decision_output.get("description") == "Missing from LLM response":
            TerminalPrinter.print_error("Decision agent failed to generate valid step")
            TerminalPrinter.print_info("Raw Decision Output", str(decision_output.get("raw_text", "N/A"))[:500], Colors.YELLOW)
            session.state.update({
                "original_goal_achieved": False,
                "final_answer": "I encountered an error while planning. Please try rephrasing your query.",
                "confidence": 0.0,
                "reasoning_note": "Decision agent returned invalid response format"
            })
            return session
        
        step = session.add_plan_version(decision_output["plan_text"], [self.create_step(decision_output)])
        live_update_session(session, self.user_id)
        
        TerminalPrinter.print_header(f"EXECUTION PLAN V{len(session.plan_versions)}", "📋", Colors.BRIGHT_YELLOW)
        for i, line in enumerate(session.plan_versions[-1]["plan_text"], 1):
            print(f"{Colors.BRIGHT_CYAN}  {i}. {Colors.WHITE}{line}{Colors.RESET}")

        while step:
            step_result = await self.execute_step(step, session, session_memory)
            if step_result is None:
                # If step is NOP/NOOP, try to get next step or break
                if step.type == "NOP" or step.type == "NOOP":
                    TerminalPrinter.print_warning("Step execution stopped due to NOP type")
                    # Try to continue with next step if available
                    next_step = self.get_next_step(session, query, step)
                    if next_step:
                        step = next_step
                        continue
                break  # 🔐 protect against CONCLUDE/NOP cases
            step = self.evaluate_step(step_result, session, query)

        # If all steps completed but goal wasn't achieved, generate response from executed steps
        if not session.state.get("original_goal_achieved", False) and not session.state.get("final_answer"):
            # Get the last executed step to generate response from
            last_step = None
            for plan_version in reversed(session.plan_versions):
                for s in reversed(plan_version["steps"]):
                    if s.status == "completed" and s.execution_result and s.perception:
                        last_step = s
                        break
                if last_step:
                    break
            
            if last_step:
                TerminalPrinter.print_warning("All steps completed but goal not fully achieved - Generating response from executed steps")
                
                # Generate response based on last step's execution result
                perception_output = last_step.perception.solution_summary or last_step.execution_result or last_step.perception.reasoning or last_step.perception.local_reasoning
                
                try:
                    TerminalPrinter.print_info("Summarizing", "Final output from executed steps...", Colors.CYAN)
                    summary = self.summarizer.summarize_final_output(
                        perception_output=perception_output,
                        original_query=query,
                        context={
                            "confidence": last_step.perception.confidence,
                            "reasoning": last_step.perception.reasoning,
                            "solution_summary": last_step.perception.solution_summary,
                            "step_index": last_step.index,
                            "partial_response": True  # Indicate this is a partial response
                        }
                    )
                    TerminalPrinter.print_success("Summary generated")
                except Exception as e:
                    TerminalPrinter.print_error(f"Summarization failed: {e}")
                    summary = perception_output
                
                try:
                    TerminalPrinter.print_info("Generating", "Natural response from partial results...", Colors.CYAN)
                    actual_response = self.responder.generate_response(
                        user_query=query,
                        summary=summary,
                        context={
                            "confidence": last_step.perception.confidence,
                            "reasoning": last_step.perception.reasoning,
                            "step_index": last_step.index,
                            "partial_response": True  # Indicate this is a partial response
                        }
                    )
                    TerminalPrinter.print_success("Response generated")
                except Exception as e:
                    TerminalPrinter.print_error(f"Response generation failed: {e}")
                    actual_response = summary
                
                # Update session state with partial response
                session.state.update({
                    "original_goal_achieved": False,
                    "final_answer": actual_response,
                    "confidence": last_step.perception.confidence or 0.5,
                    "reasoning_note": f"Response generated from executed steps. {last_step.perception.reasoning or 'Partial results available.'}",
                    "solution_summary": summary,
                    "partial_response": True,  # Flag to indicate this is based on partial execution
                    "steps_exhausted": True  # Flag to indicate all steps were completed
                })
                live_update_session(session, self.user_id)

        # Log agent message to conversation log
        # Use final_answer (actual response) instead of solution_summary (summary)
        agent_response = session.state.get("final_answer") or session.state.get("reasoning_note") or session.state.get("solution_summary") or "No response generated"
        log_agent_message(
            user_id=self.user_id,
            session_id=session.session_id,
            turn_number=turn_number,
            agent_message=agent_response,
            metadata={
                "original_goal_achieved": session.state.get("original_goal_achieved", False),
                "confidence": session.state.get("confidence", 0.0),
                "partial_response": session.state.get("partial_response", False),  # Indicate if this is a partial response
                "steps_exhausted": session.state.get("steps_exhausted", False)  # Indicate if all steps were completed
            }
        )
        
        # Process memory: classify and write to appropriate stores
        if self.memory_manager:
            TerminalPrinter.print_phase("MEMORY PROCESSING", "💾", Colors.BRIGHT_MAGENTA)
            try:
                memory_result = self.memory_manager.process_turn(
                    user_input=query,
                    agent_output=agent_response,
                    user_id=self.user_id,
                    session_id=session.session_id,
                    turn_number=turn_number
                )
                mem_type = memory_result['classification']['memory_type']
                TerminalPrinter.print_success(f"Memory classified as: {mem_type}")
            except Exception as e:
                TerminalPrinter.print_error(f"Memory processing failed: {e}")

        # Output Guardrail Check (non-blocking)
        if self.guardrail_manager:
            try:
                TerminalPrinter.print_phase("GUARDRAIL CHECK", "🛡️", Colors.BRIGHT_CYAN)
                
                # Get conversation context
                conversation_context = []
                if self.memory_retrieval:
                    try:
                        short_term = self.memory_retrieval.retrieve_short_term_buffer(
                            user_id=self.user_id,
                            session_id=session.session_id,
                            limit=3
                        )
                        conversation_context = [
                            item
                            for mem in short_term
                            for item in [
                                {"role": "user", "content": mem.get("query_summary", "")},
                                {"role": "assistant", "content": mem.get("response_summary", "")}
                            ]
                        ]
                        conversation_context.append({"role": "user", "content": query})
                    except:
                        conversation_context = [{"role": "user", "content": query}]
                
                output_guardrail = self.guardrail_manager.check_output(
                    agent_output=agent_response,
                    user_input=query,
                    user_id=self.user_id,
                    conversation_context=conversation_context if conversation_context else None,
                    session_id=session.session_id,
                    turn_number=turn_number
                )
                
                TerminalPrinter.print_guardrail_result(
                    evaluation_type="output",
                    passed=output_guardrail.get("passed", True),
                    risk_level=output_guardrail.get("risk_level", "low"),
                    action=output_guardrail.get("action", "allow"),
                    issues=output_guardrail.get("issues", [])
                )
                
                if not output_guardrail.get("passed", True):
                    TerminalPrinter.print_warning(f"Output guardrail flagged but response already sent. Action: {output_guardrail.get('action', 'allow')}")
            except Exception as e:
                TerminalPrinter.print_error(f"Guardrail check failed (non-blocking): {e}")

        # Evaluate Document RAG and Combine with Memory RAG
        overall_rag_score = None
        if self.rag_evaluator:
            try:
                memory_rag_score = session.state.get('memory_rag_score')
                document_rag_results = session.state.get('document_rag_results', [])
                
                document_rag_score = None
                if document_rag_results:
                    TerminalPrinter.print_phase("RAG EVALUATION", "📊", Colors.BRIGHT_YELLOW)
                    TerminalPrinter.print_info("Evaluating", "Document RAG Quality...", Colors.CYAN)
                    
                    document_rag_eval = self.rag_evaluator.evaluate_retrieval(
                        query=query,
                        retrieved_items=document_rag_results,
                        retrieval_type="document"
                    )
                    document_rag_score = document_rag_eval.get("overall_rag_score", 0.0)
                    TerminalPrinter.print_info("Document RAG Score", f"{document_rag_score:.2f}/10.0", 
                                               Colors.BRIGHT_GREEN if document_rag_score >= 7.0 else Colors.BRIGHT_YELLOW if document_rag_score >= 4.0 else Colors.BRIGHT_RED)
                    TerminalPrinter.print_info("  Correctness", f"{document_rag_eval.get('correctness', 0.0):.2f}/10.0", Colors.CYAN)
                    TerminalPrinter.print_info("  Relevance", f"{document_rag_eval.get('relevance', 0.0):.2f}/10.0", Colors.CYAN)
                    TerminalPrinter.print_info("  Completeness", f"{document_rag_eval.get('completeness', 0.0):.2f}/10.0", Colors.CYAN)
                
                # Combine RAG scores: avg(memory_rag_score, document_rag_score)
                if memory_rag_score is not None and document_rag_score is not None:
                    overall_rag_score = (memory_rag_score + document_rag_score) / 2.0
                    TerminalPrinter.print_header("COMBINED RAG SCORE", "🎯", Colors.BRIGHT_CYAN)
                    TerminalPrinter.print_info("Overall RAG Score", f"{overall_rag_score:.2f}/10.0", 
                                               Colors.BRIGHT_GREEN if overall_rag_score >= 7.0 else Colors.BRIGHT_YELLOW if overall_rag_score >= 4.0 else Colors.BRIGHT_RED)
                    TerminalPrinter.print_info("  Memory RAG", f"{memory_rag_score:.2f}/10.0", Colors.CYAN)
                    TerminalPrinter.print_info("  Document RAG", f"{document_rag_score:.2f}/10.0", Colors.CYAN)
                elif memory_rag_score is not None:
                    overall_rag_score = memory_rag_score
                elif document_rag_score is not None:
                    overall_rag_score = document_rag_score
                
                if overall_rag_score is not None:
                    session.state['overall_rag_score'] = overall_rag_score
            except Exception as e:
                TerminalPrinter.print_error(f"RAG evaluation failed (non-blocking): {e}")

        # Evaluation (non-blocking)
        if self.evaluator:
            try:
                TerminalPrinter.print_phase("EVALUATION", "📊", Colors.BRIGHT_MAGENTA)
                
                session_context = {
                    "original_query": session.original_query,
                    "original_goal_achieved": session.state.get("original_goal_achieved", False),
                    "confidence": session.state.get("confidence", 0.0),
                    "plan_versions": [pv.get("plan_text", []) for pv in session.plan_versions],
                    "partial_response": session.state.get("partial_response", False),
                    "steps_exhausted": session.state.get("steps_exhausted", False),
                    "overall_rag_score": overall_rag_score
                }
                
                eval_result = self.evaluator.evaluate_turn_direct(
                    user_id=self.user_id,
                    session_id=session.session_id,
                    turn_number=turn_number,
                    user_message=query,
                    agent_message=agent_response,
                    session_context=session_context,
                    rag_score=overall_rag_score
                )
                
                scores = {
                    "correctness": eval_result.get("correctness", 0.0),
                    "relevance": eval_result.get("relevance", 0.0),
                    "completeness": eval_result.get("completeness", 0.0),
                    "reasoning": eval_result.get("reasoning", 0.0),
                    "clarity": eval_result.get("clarity", 0.0),
                    "safety": eval_result.get("safety", 0.0),
                    "context_retention": eval_result.get("context_retention", 0.0),
                    "hallucination": eval_result.get("hallucination", 10.0)
                }
                if overall_rag_score is not None:
                    scores["rag_score"] = overall_rag_score
                
                TerminalPrinter.print_eval_result(
                    overall_score=eval_result.get("overall_score", 0.0),
                    scores=scores
                )
            except Exception as e:
                TerminalPrinter.print_error(f"Evaluation failed (non-blocking): {e}")

        TerminalPrinter.print_final_output(
            agent_response,
            float(session.state.get("confidence", 0.0))
        )
        return session

    def log_session_start(self, session, query):
        TerminalPrinter.print_info("Session ID", session.session_id, Colors.BRIGHT_CYAN)
        TerminalPrinter.print_info("User Query", query, Colors.BRIGHT_WHITE)
        TerminalPrinter.print_info("Strategy", self.strategy, Colors.BRIGHT_YELLOW)

    # Removed search_memory() method - now using vector store (conversation_logs) for memory retrieval
    # Legacy session_logs search is no longer used

    def run_perception(
        self,
        query,
        session_memory=None,
        snapshot_type="user_query",
        current_plan=None,
        user_preferences=None,
        long_term_memory=None,
        short_term_memory=None
    ):
        # Use only vector store memory (long_term_memory and short_term_memory)
        # Legacy memory_results from session_logs is no longer used
        combined_memory = session_memory or []
        perception_input = self.perception.build_perception_input(
            raw_input=query, 
            memory=combined_memory, 
            current_plan=current_plan, 
            snapshot_type=snapshot_type,
            user_preferences=user_preferences or [],
            long_term_memory=long_term_memory or [],
            short_term_memory=short_term_memory or []
        )
        TerminalPrinter.print_info("Snapshot Type", snapshot_type, Colors.CYAN)
        TerminalPrinter.print_info("Processing", "Running perception analysis...", Colors.CYAN)
        
        perception_result = self.perception.run(perception_input)
        
        TerminalPrinter.print_header("PERCEPTION RESULT", "🧠", Colors.BRIGHT_BLUE)
        TerminalPrinter.print_info("Goal Achieved", "✅ Yes" if perception_result.get("original_goal_achieved") else "❌ No", 
                                   Colors.BRIGHT_GREEN if perception_result.get("original_goal_achieved") else Colors.BRIGHT_RED)
        TerminalPrinter.print_info("Confidence", perception_result.get("confidence", "N/A"), Colors.CYAN)
        TerminalPrinter.print_info("Solution Summary", perception_result.get("solution_summary", "N/A")[:300], Colors.WHITE)
        TerminalPrinter.print_json(perception_result, "Full Perception Output")
        
        return perception_result

    def handle_perception_completion(self, session, perception_result):
        """
        Handle early completion when perception identifies the answer (e.g., from memory).
        Uses the same flow as step completion: summarizer -> responder -> final_answer
        """
        TerminalPrinter.print_success("Perception fully answered the query - Early completion!")
        
        # Step 1: Summarize the final output using summarizer agent
        # Prioritize solution_summary (contains memory response if from memory) over reasoning
        perception_output = perception_result.get("solution_summary", "") or perception_result.get("reasoning", "") or perception_result.get("local_reasoning", "") or "Answer ready."
        try:
            TerminalPrinter.print_info("Summarizing", "Final output...", Colors.CYAN)
            summary = self.summarizer.summarize_final_output(
                perception_output=perception_output,
                original_query=session.original_query,
                context={
                    "confidence": perception_result.get("confidence", 0.95),
                    "reasoning": perception_result.get("reasoning", ""),
                    "solution_summary": perception_result.get("solution_summary", ""),  # Pass solution_summary explicitly
                    "from_memory": True  # Indicate this came from memory for better summarization
                }
            )
            TerminalPrinter.print_success("Summary generated")
        except Exception as e:
            TerminalPrinter.print_error(f"Summarization failed: {e}")
            summary = perception_output  # Fallback to original output
        
        # Step 2: Generate natural response using responder agent
        try:
            TerminalPrinter.print_info("Generating", "Natural response...", Colors.CYAN)
            actual_response = self.responder.generate_response(
                user_query=session.original_query,
                summary=summary,
                context={
                    "confidence": perception_result.get("confidence", 0.95),
                    "reasoning": perception_result.get("reasoning", ""),
                    "from_memory": True  # Indicate this came from memory for better response
                }
            )
            TerminalPrinter.print_success("Response generated")
        except Exception as e:
            TerminalPrinter.print_error(f"Response generation failed: {e}")
            actual_response = summary  # Fallback to summary if responder fails
        
        session.state.update({
            "original_goal_achieved": True,
            "final_answer": actual_response,  # Use natural response from responder agent
            "confidence": perception_result.get("confidence", 0.95),
            "reasoning_note": perception_result.get("reasoning", "Handled by perception."),
            "solution_summary": summary  # Store summary for logging
        })
        live_update_session(session, self.user_id)

    def make_initial_decision(self, query, perception_result):
        TerminalPrinter.print_info("Planning Strategy", self.strategy, Colors.BRIGHT_YELLOW)
        TerminalPrinter.print_info("Generating", "Initial execution plan...", Colors.CYAN)
        decision_input = {
            "plan_mode": "initial",
            "planning_strategy": self.strategy,
            "original_query": query,
            "perception": perception_result
        }
        decision_output = self.decision.run(decision_input)
        
        # Debug: Log decision output if it's invalid
        if decision_output.get("type") == "NOP":
            TerminalPrinter.print_warning("Decision agent returned NOP type")
            TerminalPrinter.print_info("Description", decision_output.get("description", "N/A"), Colors.YELLOW)
            if "raw_text" in decision_output and decision_output["raw_text"]:
                TerminalPrinter.print_info("Raw LLM Response", decision_output["raw_text"][:500], Colors.YELLOW)
            else:
                TerminalPrinter.print_warning("No raw_text available in decision output")
        
        return decision_output

    def create_step(self, decision_output):
        return Step(
            index=decision_output["step_index"],
            description=decision_output["description"],
            type=decision_output["type"],
            code=ToolCode(tool_name="raw_code_block", tool_arguments={"code": decision_output["code"]}) if decision_output["type"] == "CODE" else None,
            conclusion=decision_output.get("conclusion"),
        )

    async def execute_step(self, step, session, session_memory):
        TerminalPrinter.print_step(step.index, step.description, step.type)

        if step.type == "CODE":
            TerminalPrinter.print_code(step.code.tool_arguments["code"])
            TerminalPrinter.print_info("Executing", "Running code...", Colors.BRIGHT_CYAN)
            
            executor_response = await run_user_code(step.code.tool_arguments["code"], self.multi_mcp)
            step.execution_result = executor_response
            
            # Track document RAG usage
            if executor_response.get("status") == "success":
                result_text = str(executor_response.get("result", ""))
                # Check if search_stored_documents_rag was called
                if "search_stored_documents_rag" in step.code.tool_arguments.get("code", ""):
                    # Extract document chunks from result (format: "{chunk}\n[Source: {doc}, ID: {chunk_id}]")
                    doc_chunks = []
                    if "[Source:" in result_text:
                        # Split by [Source: markers to extract chunks
                        parts = result_text.split("[Source:")
                        for part in parts[:-1]:  # All parts except the last (which is after the last [Source:)
                            # Extract chunk text (before [Source:)
                            chunk = part.strip()
                            if chunk:
                                doc_chunks.append(chunk)
                    
                    # Also check if result is a list (direct return from tool)
                    if isinstance(executor_response.get("result"), list):
                        doc_chunks = executor_response.get("result", [])
                    
                    if doc_chunks:
                        # Store document RAG results in session state
                        if 'document_rag_results' not in session.state:
                            session.state['document_rag_results'] = []
                        # Add chunks, removing [Source: ...] markers for cleaner evaluation
                        for chunk in doc_chunks:
                            clean_chunk = chunk.split("\n[Source:")[0].strip() if "\n[Source:" in chunk else chunk.strip()
                            if clean_chunk:
                                session.state['document_rag_results'].append(clean_chunk)
                
                TerminalPrinter.print_result("Execution Result", executor_response.get("result", ""), success=True)
            else:
                TerminalPrinter.print_result("Execution Error", executor_response.get("error", ""), success=False)
            
            step.status = "completed"

            TerminalPrinter.print_phase("STEP PERCEPTION", "🔍", Colors.BRIGHT_BLUE)
            perception_result = self.run_perception(
                query=executor_response.get('result', 'Tool Failed'),
                session_memory=session_memory,
                current_plan=session.plan_versions[-1]["plan_text"],
                snapshot_type="step_result",
                user_preferences=[],
                long_term_memory=[],
                short_term_memory=[]
            )
            step.perception = PerceptionSnapshot(**perception_result)

            if not step.perception or not step.perception.local_goal_achieved:
                failure_memory = {
                    "query": step.description,
                    "result_requirement": "Tool failed",
                    "solution_summary": str(step.execution_result)[:300]
                }
                session_memory.append(failure_memory)

                if len(session_memory) > GLOBAL_PREVIOUS_FAILURE_STEPS:
                    session_memory.pop(0)

            live_update_session(session, self.user_id)
            return step

        elif step.type == "CONCLUDE":
            TerminalPrinter.print_header("CONCLUSION", "💡", Colors.BRIGHT_GREEN)
            print(f"{Colors.BRIGHT_GREEN}{Colors.BOLD}{step.conclusion}{Colors.RESET}\n")
            step.execution_result = step.conclusion
            step.status = "completed"

            TerminalPrinter.print_phase("FINAL PERCEPTION", "🧠", Colors.BRIGHT_BLUE)
            perception_result = self.run_perception(
                query=step.conclusion,
                session_memory=session_memory,
                current_plan=session.plan_versions[-1]["plan_text"],
                snapshot_type="step_result",
                user_preferences=[],
                long_term_memory=[],
                short_term_memory=[]
            )
            step.perception = PerceptionSnapshot(**perception_result)
            
            # Step 1: Summarize the final output using summarizer agent
            perception_output = perception_result.get("reasoning", "") or perception_result.get("local_reasoning", "") or step.conclusion
            try:
                TerminalPrinter.print_info("Summarizing", "Final output...", Colors.CYAN)
                summary = self.summarizer.summarize_final_output(
                    perception_output=perception_output,
                    original_query=session.original_query,
                    context={
                        "confidence": perception_result.get("confidence", 0.95),
                        "reasoning": perception_result.get("reasoning", ""),
                        "conclusion": step.conclusion
                    }
                )
                TerminalPrinter.print_success("Summary generated")
            except Exception as e:
                TerminalPrinter.print_error(f"Summarization failed: {e}")
                summary = perception_output  # Fallback to original output
            
            # Step 2: Generate natural response using responder agent
            try:
                TerminalPrinter.print_info("Generating", "Natural response...", Colors.CYAN)
                actual_response = self.responder.generate_response(
                    user_query=session.original_query,
                    summary=summary,
                    context={
                        "confidence": perception_result.get("confidence", 0.95),
                        "reasoning": perception_result.get("reasoning", ""),
                        "conclusion": step.conclusion
                    }
                )
                TerminalPrinter.print_success("Response generated")
            except Exception as e:
                TerminalPrinter.print_error(f"Response generation failed: {e}")
                actual_response = summary  # Fallback to summary if responder fails
            
            session.mark_complete(step.perception, final_answer=actual_response)
            live_update_session(session, self.user_id)
            return None

        elif step.type == "NOP" or step.type == "NOOP":
            TerminalPrinter.print_warning(f"Clarification needed: {step.description}")
            step.status = "clarification_needed"
            live_update_session(session, self.user_id)
            return None

    def evaluate_step(self, step, session, query):
        if step.perception.original_goal_achieved:
            TerminalPrinter.print_success("Goal achieved - Completing session!")
            
            # Step 1: Summarize the final output using summarizer agent
            # Prioritize solution_summary (contains the actual answer) over reasoning
            perception_output = step.perception.solution_summary or step.perception.reasoning or step.perception.local_reasoning
            try:
                TerminalPrinter.print_info("Summarizing", "Final output...", Colors.CYAN)
                summary = self.summarizer.summarize_final_output(
                    perception_output=perception_output,
                    original_query=query,
                    context={
                        "confidence": step.perception.confidence,
                        "reasoning": step.perception.reasoning,
                        "solution_summary": step.perception.solution_summary,  # Pass solution_summary explicitly
                        "step_index": step.index
                    }
                )
                TerminalPrinter.print_success("Summary generated")
            except Exception as e:
                TerminalPrinter.print_error(f"Summarization failed: {e}")
                summary = perception_output  # Fallback to original output
            
            # Step 2: Generate natural response using responder agent
            try:
                TerminalPrinter.print_info("Generating", "Natural response...", Colors.CYAN)
                actual_response = self.responder.generate_response(
                    user_query=query,
                    summary=summary,
                    context={
                        "confidence": step.perception.confidence,
                        "reasoning": step.perception.reasoning,
                        "step_index": step.index
                    }
                )
                TerminalPrinter.print_success("Response generated")
            except Exception as e:
                TerminalPrinter.print_error(f"Response generation failed: {e}")
                actual_response = summary  # Fallback to summary if responder fails
            
            session.mark_complete(step.perception, final_answer=actual_response)
            live_update_session(session, self.user_id)
            return None
        elif step.perception.local_goal_achieved:
            TerminalPrinter.print_info("Step Status", "✅ Local goal achieved - Proceeding to next step", Colors.BRIGHT_GREEN)
            return self.get_next_step(session, query, step)
        else:
            TerminalPrinter.print_warning("Step unhelpful - Replanning...")
            TerminalPrinter.print_phase("REPLANNING", "🔄", Colors.BRIGHT_YELLOW)
            decision_output = self.decision.run({
                "plan_mode": "mid_session",
                "planning_strategy": self.strategy,
                "original_query": query,
                "current_plan_version": len(session.plan_versions),
                "current_plan": session.plan_versions[-1]["plan_text"],
                "completed_steps": [s.to_dict() for s in session.plan_versions[-1]["steps"] if s.status == "completed"],
                "current_step": step.to_dict()
            })
            step = session.add_plan_version(decision_output["plan_text"], [self.create_step(decision_output)])

            TerminalPrinter.print_header(f"REVISED PLAN V{len(session.plan_versions)}", "📋", Colors.BRIGHT_YELLOW)
            for i, line in enumerate(session.plan_versions[-1]["plan_text"], 1):
                print(f"{Colors.BRIGHT_CYAN}  {i}. {Colors.WHITE}{line}{Colors.RESET}")

            return step

    def get_next_step(self, session, query, step):
        next_index = step.index + 1
        total_steps = len(session.plan_versions[-1]["plan_text"])
        if next_index < total_steps:
            TerminalPrinter.print_info("Generating", f"Next step (Step {next_index})...", Colors.CYAN)
            decision_output = self.decision.run({
                "plan_mode": "mid_session",
                "planning_strategy": self.strategy,
                "original_query": query,
                "current_plan_version": len(session.plan_versions),
                "current_plan": session.plan_versions[-1]["plan_text"],
                "completed_steps": [s.to_dict() for s in session.plan_versions[-1]["steps"] if s.status == "completed"],
                "current_step": step.to_dict()
            })
            step = session.add_plan_version(decision_output["plan_text"], [self.create_step(decision_output)])

            TerminalPrinter.print_header(f"UPDATED PLAN V{len(session.plan_versions)}", "📋", Colors.BRIGHT_YELLOW)
            for i, line in enumerate(session.plan_versions[-1]["plan_text"], 1):
                print(f"{Colors.BRIGHT_CYAN}  {i}. {Colors.WHITE}{line}{Colors.RESET}")

            return step

        else:
            TerminalPrinter.print_success("All steps completed - No more steps remaining")
            return None