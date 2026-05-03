# 🚖 CabBookMail — AI-Powered Cab Booking Automation via MCP

An agentic AI workflow that automates cab booking for employees using a **Model Context Protocol (MCP)** server, a **Gemini LLM** orchestrator client, and **Microsoft Graph API** for sending booking confirmation emails.

---

## 📐 Implementation Design

```
┌──────────────────────────────────────────────────────────┐
│                    mcp_client.py                         │
│  ┌──────────────┐     ┌────────────────────────────────┐ │
│  │ User Input   │────▶│  Gemini LLM (gemini-2.5-flash) │ │
│  │ (Employee    │     │  Agent Loop (max 10 iters)      │ │
│  │  Names)      │     └────────────┬───────────────────┘ │
│  └──────────────┘                  │ TOOL: xxx | {...}    │
└───────────────────────────────────┼──────────────────────┘
                                    │ MCP stdio transport
┌───────────────────────────────────▼──────────────────────┐
│                    mcp_server.py (FastMCP)                │
│                                                          │
│  1. get_employee_details()  ── reads employees.xlsx      │
│  2. search_location_weather() ── simulated weather API   │
│  3. log_booking()           ── writes to bookings.json   │
│  4. draft_mail()            ── formats tabular email body│
│  5. send_email_outlook()    ── Microsoft Graph API send  │
│  6. render_dashboard()      ── PrefabUI analytics view   │
└──────────────────────────────────────────────────────────┘
```

### Key Design Decisions

| Component | Technology | Reason |
|---|---|---|
| Agent Orchestration | Google Gemini (via `google-genai`) | Free tier, multimodal, fast |
| Tool Server | FastMCP (stdio transport) | Simple, local, no network port needed |
| Employee Data | Excel (`employees.xlsx` via pandas) | Matches real-world HR data format |
| Booking Log | `bookings.json` | Lightweight local CRUD store |
| Email Delivery | Microsoft Graph API (OAuth2) | Supports M365 tenants with SMTP auth disabled |
| Dashboard UI | PrefabUI + static `dashboard.html` | Zero-dependency HTML analytics view |

---

## 🗂️ Project Structure

```
cabbookmail/
│
├── mcp_server.py        # FastMCP server — all tool definitions
├── mcp_client.py        # Gemini agent loop — orchestrates tools
├── employees.xlsx       # Employee data source (Name, Address, Phone)
├── bookings.json        # Booking history log (auto-created)
├── dashboard.html       # Static analytics dashboard (auto-generated)
├── draft_email.txt      # Last drafted email content (auto-generated)
│
├── create_excel.py      # Utility: seed employees.xlsx with sample data
├── show_draft.py        # Utility: preview the draft email in terminal
├── view_dashboard.py    # Utility: regenerate dashboard.html from bookings.json
│
├── .env                 # Secrets — NOT committed to git (see .env.example)
├── .env.example         # Template for required environment variables
├── .gitignore
└── README.md
```

---

## ⚙️ Execution Steps

### Prerequisites

- Python 3.10+
- Microsoft Outlook installed (for draft display fallback)
- A Google Gemini API key ([get one here](https://aistudio.google.com/))

### 1. Install Dependencies

```bash
pip install fastmcp google-genai pandas openpyxl python-dotenv requests msal pywin32 httpx
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your values:

```bash
copy .env.example .env
```

```env
# Required
GEMINI_API_KEY="your_gemini_api_key"

# For automated email sending via Microsoft Graph API
GRAPH_TENANT_ID="your_azure_tenant_id"
GRAPH_CLIENT_ID="your_azure_app_client_id"
GRAPH_CLIENT_SECRET="your_azure_app_client_secret"
GRAPH_SENDER_EMAIL="your_email@company.com"
```

### 3. Seed Employee Data (first run only)

```bash
python create_excel.py
```

### 4. Run the Booking Agent

```bash
python mcp_client.py
```

You will be prompted:
```
Enter employee names for cab booking (e.g., Jatin Pahuja, Jane Smith): Jatin Pahuja
```

The agent will automatically:
1. 📋 Fetch employee address from `employees.xlsx`
2. 🌤️ Check weather at the pickup location
3. 📝 Log booking to `bookings.json`
4. ✉️ Draft and send confirmation email via Graph API
5. 📊 Render the analytics dashboard to `dashboard.html`

---

## 📧 Email Setup (Microsoft Graph API)

Basic SMTP auth is typically **disabled** on corporate Microsoft 365 tenants. To enable automated email sending:

1. **Register an Azure App**: [portal.azure.com](https://portal.azure.com) → Azure Active Directory → App registrations → **New registration**
2. **Get credentials**: Copy the `Application (client) ID` and `Directory (tenant) ID`
3. **Create a secret**: Certificates & secrets → **New client secret** → copy the value
4. **Grant permission**: API permissions → Add → Microsoft Graph → Application permissions → **Mail.Send** → Grant admin consent

Fill the four values into `.env` as shown above. No Outlook account setup required.

> **Fallback**: If Graph API is not configured, the tool will automatically open an Outlook draft window for manual sending.

---

## 🚧 Future Work / Pending Items

### High Priority
- [ ] **Real weather API integration** — Replace simulated weather with OpenWeatherMap or WeatherAPI call using the employee's pickup address
- [ ] **Multi-employee batch booking** — Currently processes all employees in one agent call; add per-employee status tracking and partial failure handling
- [ ] **Two-way trip support** — Book both morning pick-up and evening drop-off in a single workflow run
- [ ] **Graph API admin consent automation** — Provide a setup script to guide IT admins through app registration

### Medium Priority
- [ ] **Persistent booking history UI** — Upgrade `dashboard.html` from a static snapshot to a live-reload or web-served view
- [ ] **Excel write-back** — After booking, mark employees as "Booked" in the Excel sheet to prevent duplicate bookings
- [ ] **Configurable recipients** — Allow sending emails to a cab helpdesk address (configurable via `.env`) in addition to the employee
- [ ] **Date/time parsing** — Let users say "this Friday 8 AM" instead of a fixed "7:00 AM tomorrow"
- [ ] **Retry on 429 / exponential backoff** — Current 30s flat sleep; upgrade to exponential backoff with jitter

### Low Priority / Nice-to-Have
- [ ] **Web UI** — Replace the terminal input prompt with a simple Flask/FastAPI web form
- [ ] **Slack / Teams notification** — Post booking confirmations to a Teams channel via webhook
- [ ] **Calendar invite** — Attach an `.ics` file or create an Outlook calendar event for the booked time slot
- [ ] **Historical analytics** — Add trend charts (bookings per day, most frequent pickup locations) to the dashboard

---

## 🔐 Security Notes

- **Never commit `.env`** — it contains your Gemini API key and Azure credentials
- The Azure app uses **application-level permissions** (`Mail.Send`), not delegated. Ensure only trusted services use these credentials
- Rotate your `GRAPH_CLIENT_SECRET` periodically (recommended: every 6 months)

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `fastmcp` | MCP server framework |
| `google-genai` | Gemini LLM client |
| `pandas` / `openpyxl` | Excel read/write |
| `msal` | Microsoft identity / OAuth2 token acquisition |
| `requests` | Graph API HTTP calls |
| `python-dotenv` | `.env` file loading |
| `pywin32` | Outlook COM automation (draft fallback) |
| `httpx` | Custom HTTP client for Gemini (SSL workaround) |
| `prefab-ui` | Dashboard UI component rendering |
