import asyncio
import os
import uuid
import yaml
from mcp_servers.multiMCP import MultiMCP

from dotenv import load_dotenv
# Load environment variables first, override system env vars with .env file
load_dotenv(override=True)

# from agent.agent_loop import AgentLoop
from agent.agent_loop2 import AgentLoop
from agent.user_identifier import get_user_id_from_email
from pprint import pprint
BANNER = """
──────────────────────────────────────────────────────
🔸  Agentic Query Assistant  🔸
Type your question and press Enter.
Type 'exit' or 'quit' to leave.
──────────────────────────────────────────────────────
"""


async def interactive() -> None:
    # Verify API key is loaded
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ ERROR: OPENAI_API_KEY not found in environment!")
        print("   Please create a .env file in the project root with:")
        print("   OPENAI_API_KEY=your_api_key_here")
        print("\n   You can get your API key from: https://platform.openai.com/account/api-keys")
        return
    
    # Check if key looks valid (OpenAI keys start with 'sk-')
    if api_key.startswith("sk-") and len(api_key) < 20:
        print("⚠️  WARNING: API key seems too short. Please verify it's correct.")
    elif not api_key.startswith("sk-") and not api_key.startswith("AI"):
        print("⚠️  WARNING: API key format doesn't match OpenAI (sk-...) or Gemini (AI...) format.")
    
    print(BANNER)
    print("Loading MCP Servers...")
    with open("config/mcp_server_config.yaml", "r") as f:
        profile = yaml.safe_load(f)
        mcp_servers_list = profile.get("mcp_servers", [])
        configs = list(mcp_servers_list)

    # Initialize MCP + Dispatcher
    multi_mcp = MultiMCP(server_configs=configs)
    await multi_mcp.initialize()
    
    # Get user email and convert to user_id
    print("\n" + "="*70)
    user_id = get_user_id_from_email()
    print("="*70 + "\n")
    
    # Generate a session_id for the entire conversation
    # This will be reused for all queries until the user exits
    conversation_session_id = str(uuid.uuid4())
    print(f"📋 Conversation Session ID: {conversation_session_id}")
    print("   (All queries in this conversation will use this session ID)\n")
    
    loop = AgentLoop(
        perception_prompt_path="prompts/perception_prompt.txt",
        decision_prompt_path="prompts/decision_prompt.txt",
        multi_mcp=multi_mcp,
        strategy="exploratory",
        user_id=user_id,
        session_id=conversation_session_id  # Pass session_id to maintain across queries
    )
    while True:

        query = input("🟢  You: ").strip()
        if query.lower() in {"exit", "quit"}:
            print("👋  Goodbye!")
            break


        response = await loop.run(query)
        # The final output is already printed by TerminalPrinter.print_final_output()
        # This line shows the actual agent response (from responder agent)
        print(f"🔵 Agent: {response.state.get('final_answer', response.state.get('solution_summary', 'No response generated'))}\n")

        follow = input("\n\nContinue? (press Enter) or type 'exit': ").strip()
        if follow.lower() in {"exit", "quit"}:
            print("👋  Goodbye!")
            break

if __name__ == "__main__":
    asyncio.run(interactive())
