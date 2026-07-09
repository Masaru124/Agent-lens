import os
from dotenv import load_dotenv
import google.generativeai as genai
import agentlens_sdk as sdk
from agentlens_sdk import trace, current_trace

# Load environment configuration from .env file
load_dotenv()

# 1. Initialize AgentLens SDK to monitor telemetry
sdk.init(
    api_key="al_pk_default_key",
    host="http://localhost:8340",
    project="project_default",
    auto_instrument=["gemini"]  # Enable Google GenerativeAI auto-patching
)

# 2. Configure Google GenAI with your API key
gemini_key = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY").strip("'\"")
genai.configure(api_key=gemini_key)

@trace(name="gemini_agent_workflow")
def run_agent():
    print("Starting agent...")
    current_trace().set_user("gemini_user")
    current_trace().set_session("gemini_session_1")
    current_trace().set_tags(["gemini-test"])
    
    # Load model
    model = genai.GenerativeModel("gemini-flash-latest")
    
    print("Calling Gemini model...")
    response = model.generate_content("Explain ClickHouse in one sentence.")
    
    print("\n--- Model Response ---")
    print(response.text)
    print("----------------------\n")

if __name__ == "__main__":
    if gemini_key == "YOUR_GEMINI_API_KEY":
        print("[ERROR] Please replace 'YOUR_GEMINI_API_KEY' with your actual key, or set the GEMINI_API_KEY environment variable before running.")
    else:
        print("--- Running Gemini Telemetry Verification ---")
        run_agent()
        
        # Shutdown exporter to drain queues and flush traces
        sdk._exporter.stop()
        print("Traces exported successfully! Check http://localhost:8341 to view logs.")
