"""
Example usage of the memory system.

Demonstrates how memory classification and writing works.
"""

from memory.memory_manager import MemoryManager
from memory.memory_retrieval import MemoryRetrieval


def example_memory_processing():
    """Example: Process a conversation turn through memory system."""
    manager = MemoryManager()
    
    # Example conversation turn
    user_input = "I prefer dark mode for all applications"
    agent_output = "Noted! I'll remember your preference for dark mode."
    
    result = manager.process_turn(
        user_input=user_input,
        agent_output=agent_output,
        user_id="user123",
        session_id="session456",
        turn_number=1
    )
    
    print("\n=== Memory Processing Result ===")
    print(f"Classification: {result['classification']['memory_type']}")
    print(f"Confidence: {result['classification']['confidence']}")
    print(f"Written: {result['write_result']['written']}")
    print(f"Storage: {result['write_result']['storage_locations']}")


def example_memory_retrieval():
    """Example: Retrieve memories."""
    retrieval = MemoryRetrieval()
    
    # Retrieve long-term memory
    long_term = retrieval.retrieve_long_term_memory(
        query="What are BHK variants?",
        user_id="user123",
        top_k=3
    )
    print(f"\n=== Long-term Memory ===")
    print(f"Found {len(long_term)} entries")
    
    # Retrieve short-term buffer
    short_term = retrieval.retrieve_short_term_buffer(
        user_id="user123",
        limit=5
    )
    print(f"\n=== Short-term Buffer ===")
    print(f"Found {len(short_term)} recent entries")
    
    # Retrieve user preferences
    preferences = retrieval.retrieve_user_preferences(user_id="user123")
    print(f"\n=== User Preferences ===")
    print(f"Found {len(preferences)} preferences")


if __name__ == "__main__":
    print("=== Memory System Examples ===\n")
    
    # Example 1: Process memory
    print("Example 1: Processing memory")
    example_memory_processing()
    
    # Example 2: Retrieve memory
    print("\n\nExample 2: Retrieving memory")
    example_memory_retrieval()

