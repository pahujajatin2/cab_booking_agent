import asyncio
import os
import sys
from dotenv import load_dotenv
from google import genai
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

# Configuration
MODEL = "gemini-2.5-flash" # Changed to gemini-2.5-flash for higher rate limits
MAX_ITERATIONS = 10
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("ERROR: GEMINI_API_KEY not found in .env file.")
    sys.exit(1)

import httpx
client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options={'httpx_client': httpx.Client(verify=False, http2=False)}
)

def describe_tools(tools) -> str:
    lines = []
    for i, t in enumerate(tools, 1):
        props = (t.inputSchema or {}).get("properties", {})
        params = ", ".join(f"{n}: {p.get('type', '?')}" for n, p in props.items()) or "no params"
        lines.append(f"{i}. {t.name}({params}) — {t.description or ''}")
    return "\n".join(lines)

async def generate_with_llm(prompt: str, max_retries: int = 3):
    """Call Gemini to get the next action."""
    import httpx
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )
            return response.text
        except httpx.ConnectError as e:
            print(f"Network error (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2)
        except Exception as e:
            error_msg = str(e)
            print(f"API error (attempt {attempt + 1}/{max_retries}): {error_msg}")
            if attempt == max_retries - 1:
                raise
            
            # If rate limited, wait 30 seconds, else 2 seconds
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                print("Rate limited, sleeping for 30 seconds...")
                await asyncio.sleep(30)
            else:
                await asyncio.sleep(2)

async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Connected to CabBookingServer")

            tools = (await session.list_tools()).tools
            tools_desc = describe_tools(tools)
            
            system_prompt = f"""You are a Cab Booking Assistant. 
You help users book cabs by searching for location details, fetching employee info from Excel, logging bookings, drafting emails, and showing analytics.

Available tools:
{tools_desc}

RULES:
1. Always use 'get_employee_details' to find addresses and phone numbers for members.
2. Use 'search_location_weather' to check the weather at the pickup location.
3. Use 'log_booking' to record the final booking details (Name, Time).
4. Use 'draft_mail' to generate the final email content.
5. Use 'send_email_outlook' to send the drafted email content to jatin.pahuja@hsc.com. Use a subject like 'Cab Booking Details'.
6. Finally, use 'render_dashboard' to show the analytics.
7. Respond in this format:
   TOOL: tool_name | {{"arg1": "val1", "arg2": ["list", "of", "values"]}}
   OR
   ANSWER: Your final message to the user.

You must use ALL 3 categories of tools (Internet, CRUD, UI) in your workflow.
"""
            print("\n--- Cab Booking Request ---")
            employee_names = input("Enter employee names for cab booking (e.g., Jatin Pahuja, Jane Smith): ")
            if not employee_names.strip():
                employee_names = "Jatin Pahuja" # Fallback
                
            user_task = f"Let's book a cab for {employee_names}. Start time is 7:00 AM tomorrow."
            
            history = []
            current_prompt = f"{system_prompt}\n\nTask: {user_task}\n\nWhat is your first step?"

            for i in range(MAX_ITERATIONS):
                print(f"\n--- Iteration {i+1} ---")
                response_text = await generate_with_llm(current_prompt)
                print(f"Agent: {response_text.strip()}")

                if "TOOL:" in response_text:
                    # Parse all TOOL: lines
                    tool_lines = [l for l in response_text.splitlines() if "TOOL:" in l]
                    for line in tool_lines:
                        try:
                            # Robust parser for TOOL: name | {json_args}
                            if "|" in line:
                                parts = line.split("|", 1)
                                tool_name = parts[0].replace("TOOL:", "").strip()
                                args_json = parts[1].strip()
                                
                                import json
                                try:
                                    kwargs = json.loads(args_json)
                                except json.JSONDecodeError:
                                    # Fallback for simple k=v if LLM forgets JSON
                                    kwargs = {}
                                    for pair in args_json.split(","):
                                        if "=" in pair:
                                            k, v = pair.split("=", 1)
                                            kwargs[k.strip()] = v.strip().strip("'").strip('"')
                                
                                print(f"Calling tool: {tool_name} with {kwargs}")
                                result = await session.call_tool(tool_name, arguments=kwargs)
                                
                                # Handle result
                                if hasattr(result, 'content') and result.content:
                                    result_text = result.content[0].text if hasattr(result.content[0], 'text') else str(result.content[0])
                                else:
                                    result_text = str(result)
                                    
                                print(f"Result:\n{result_text}\n")
                                print("-" * 40)
                                
                                # Auto-refresh static dashboard if render_dashboard was called
                                if tool_name == "render_dashboard":
                                    try:
                                        import subprocess
                                        subprocess.run([sys.executable, "view_dashboard.py"], check=False)
                                        print("(Static dashboard.html has been refreshed)")
                                    except Exception as e:
                                        print(f"(Failed to refresh static dashboard: {e})")
                                
                                history.append(f"Step {i+1}: Called {tool_name} -> {result_text}")
                        except Exception as e:
                            print(f"Error parsing/calling tool: {e}")
                    
                    # Update prompt for next iteration after all tools are called
                    current_prompt = f"{system_prompt}\n\nTask: {user_task}\n\nHistory:\n" + "\n".join(history) + "\n\nNext step?"

                if "ANSWER:" in response_text:
                    print("\nTask Complete!")
                    break
                
                if "TOOL:" not in response_text and "ANSWER:" not in response_text:
                    print("No tool call or answer found in response.")
                    break

if __name__ == "__main__":
    asyncio.run(main())
