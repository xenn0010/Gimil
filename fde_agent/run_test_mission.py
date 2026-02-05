import os
import sys
from dotenv import load_dotenv

# Add project root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from src.core.agent import FDEAgent

def main():
    print("--- FDE Agent: Live Mission Test ---")
    
    agent = FDEAgent()
    objective = "Create a python script named fib.py that prints the first 10 fibonacci numbers, and then run it inside the sandbox."
    
    print(f"Goal: {objective}")
    print("Agent is thinking...")
    
    try:
        result = agent.run(objective)
        
        print("\n--- MISSION COMPLETE ---")
        print(f"Final Answer: {result['final_answer']}")
        print("\n--- Logs ---")
        for log in result['logs']:
            print(f"- {log}")
            
    except Exception as e:
        print(f"\n--- MISSION FAILED ---")
        print(f"Error: {e}")

if __name__ == "__main__":
    load_dotenv()
    main()
