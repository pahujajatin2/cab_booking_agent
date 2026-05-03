import os
import json
from mcp_server import render_dashboard

def main():
    print("Generating dashboard...")
    app = render_dashboard()
    html_content = app.html()
    
    output_file = "dashboard.html"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"Dashboard saved to {os.path.abspath(output_file)}")
    print("You can now open this file in your browser.")

if __name__ == "__main__":
    main()
