import sys
import os
sys.path.append(os.getcwd())
from mcp_server import draft_mail

def main():
    print("Generating draft email for Jatin Pahuja...")
    content = draft_mail(["Jatin Pahuja"], "7:00 AM")
    
    output_file = "draft_email.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    print("\n--- Draft Email Content ---\n")
    print(content)
    print("---------------------------\n")
    print(f"Draft saved to {os.path.abspath(output_file)}")

if __name__ == "__main__":
    main()
