import uvicorn
import os
import sys

def main():
    print("==============================================================")
    print("Starting Antigravity AI Agent Procurement System Backend...")
    print("Access the gorgeous Dashboard at: http://127.0.0.1:8000")
    print("Press Ctrl+C to terminate the server.")
    print("==============================================================")
    
    # Run uvicorn server
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nServer stopped. Goodbye!")
        sys.exit(0)
