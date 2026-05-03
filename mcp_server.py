from __future__ import annotations
import os
import json
import pandas as pd
import requests
from datetime import datetime
from fastmcp import FastMCP
from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    Card, CardContent, CardHeader, CardTitle, Column, Text, H1, H3, Muted, Table,
    TableHeader, TableBody, TableRow, TableHead, TableCell
)

mcp = FastMCP("CabBookingServer")

BOOKINGS_FILE = "bookings.json"
EXCEL_FILE = "employees.xlsx"

# Ensure bookings file exists
if not os.path.exists(BOOKINGS_FILE):
    with open(BOOKINGS_FILE, "w") as f:
        json.dump([], f)

# 1. Internet Related: Weather search (Simulated for POC)
@mcp.tool()
def search_location_weather(address: str) -> str:
    """Get current weather for a pickup location (simulated)."""
    # In a real app, you might call a weather API.
    # For POC, we'll just return a random-ish weather condition.
    return f"Weather for {address}: Sunny, 28°C. Good for travel."

# 2. Resource/Excel Related: Get employee details
@mcp.tool()
def get_employee_details(names: list[str]) -> list[dict]:
    """Read employee details (Address, Phone) from employees.xlsx for given names."""
    try:
        print(f"Searching for names: {names}")
        df = pd.read_excel(EXCEL_FILE)
        # Case insensitive match
        matches = df[df['Name'].str.lower().isin([n.lower() for n in names])]
        print(f"Matches found:\n{matches}")
        return matches.to_dict(orient='records')
    except Exception as e:
        print(f"Error in get_employee_details: {e}")
        return [{"error": str(e)}]

# 3. CRUD: Log booking to local file
@mcp.tool()
def log_booking(bookings: list[dict]) -> str:
    """Log cab booking details to bookings.json."""
    try:
        with open(BOOKINGS_FILE, "r") as f:
            history = json.load(f)
        
        for b in bookings:
            b['timestamp'] = datetime.now().isoformat()
            history.append(b)
            
        with open(BOOKINGS_FILE, "w") as f:
            json.dump(history, f, indent=2)
            
        return f"Successfully logged {len(bookings)} bookings."
    except Exception as e:
        return f"Error logging bookings: {e}"

# 4. Logic Tool: Draft Mail
@mcp.tool()
def draft_mail(names: list[str], start_time: str) -> str:
    """Generate a draft email for cab booking based on employee details."""
    details = get_employee_details(names)
    
    if not details or (isinstance(details, list) and len(details) > 0 and "error" in details[0]):
        return "Error: Could not find employee details for drafting mail."
    
    # Create a tabular representation using pandas
    import pandas as pd
    df = pd.DataFrame(details)
    # Reorder columns to ensure Name, Phone, Address order if they exist
    cols = [c for c in ["Name", "Phone", "Address"] if c in df.columns]
    if cols:
        df = df[cols]
    
    table_str = df.to_string(index=False, justify='left')
        
    mail_content = f"""Hello Taxi Helpdesk
Please book cab for below members to GGN office tomorrow morning and back:

Start time: {start_time}

{table_str}

In case of any concerns, please revert back.
Thanks
"""
    return mail_content

# 5. Mail Tool: Send Email via Microsoft Graph API (with Outlook display fallback)
@mcp.tool()
def send_email_outlook(subject: str, body: str, to: str = "jatin.pahuja@hsc.com") -> str:
    """Send an email via Microsoft Graph API. Falls back to opening Outlook draft if Graph is not configured."""
    import os
    import requests
    import msal
    from dotenv import load_dotenv
    load_dotenv()

    tenant_id     = os.getenv("GRAPH_TENANT_ID", "")
    client_id     = os.getenv("GRAPH_CLIENT_ID", "")
    client_secret = os.getenv("GRAPH_CLIENT_SECRET", "")
    sender        = os.getenv("GRAPH_SENDER_EMAIL", to)

    configured = (
        tenant_id and client_id and client_secret
        and "your_" not in tenant_id
    )

    if configured:
        try:
            # Acquire token via client credentials (app-only, no user login needed)
            authority = f"https://login.microsoftonline.com/{tenant_id}"
            app = msal.ConfidentialClientApplication(
                client_id,
                authority=authority,
                client_credential=client_secret,
            )
            token_result = app.acquire_token_for_client(
                scopes=["https://graph.microsoft.com/.default"]
            )
            if "access_token" not in token_result:
                error = token_result.get("error_description", str(token_result))
                return f"Graph API token error: {error}"

            access_token = token_result["access_token"]
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            payload = {
                "message": {
                    "subject": subject,
                    "body": {"contentType": "Text", "content": body},
                    "toRecipients": [{"emailAddress": {"address": to}}],
                },
                "saveToSentItems": "true",
            }
            # Send on behalf of the configured sender mailbox
            url = f"https://graph.microsoft.com/v1.0/users/{sender}/sendMail"
            resp = requests.post(url, headers=headers, json=payload, timeout=15)

            if resp.status_code == 202:
                return f"Successfully sent email to {to} via Microsoft Graph API"
            else:
                return f"Graph API send failed ({resp.status_code}): {resp.text}"

        except Exception as graph_err:
            return f"Graph API error: {graph_err}"

    # Fallback: open draft in Outlook for manual send
    try:
        import win32com.client
        import pythoncom
        pythoncom.CoInitialize()
        outlook = win32com.client.Dispatch('outlook.application')
        mail = outlook.CreateItem(0)
        mail.To = to
        mail.Subject = subject
        mail.Body = body
        mail.Display(False)
        return (
            f"Graph API not configured. Opened Outlook draft to '{to}' — "
            "please fill in GRAPH_TENANT_ID/GRAPH_CLIENT_ID/GRAPH_CLIENT_SECRET in .env to enable auto-send."
        )
    except Exception as e:
        return f"Error: Graph API not configured and Outlook fallback failed: {e}"

# 6. UI Related: Render Dashboard
@mcp.tool(app=True)
def render_dashboard() -> PrefabApp:
    """Show a dashboard of cab booking analytics."""
    try:
        with open(BOOKINGS_FILE, "r") as f:
            history = json.load(f)
    except:
        history = []

    total_bookings = len(history)
    
    with PrefabApp(css_class="max-w-2xl mx-auto") as app:
        with Card():
            with CardHeader():
                CardTitle("Cab Booking Analytics")
            with CardContent():
                with Column(gap=4):
                    with Column(gap=1):
                        H1(f"{total_bookings}")
                        Muted("Total Bookings Logged")
                    
                    if total_bookings > 0:
                        H3("Recent Bookings")
                        # Format for Table component
                        rows = []
                        for b in history[-5:]: # Show last 5
                            rows.append({
                                "Name": b.get("Name"),
                                "Time": b.get("timestamp")[:16].replace("T", " ")
                            })
                        with Table():
                            with TableHeader():
                                with TableRow():
                                    TableHead("Name")
                                    TableHead("Time")
                            with TableBody():
                                for r in rows:
                                    with TableRow():
                                        TableCell(r["Name"])
                                        TableCell(r["Time"])
                    else:
                        Text("No bookings logged yet.")
                        
    return app

if __name__ == "__main__":
    mcp.run()
