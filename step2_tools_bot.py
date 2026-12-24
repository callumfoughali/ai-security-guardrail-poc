import json
from openai import OpenAI

client = OpenAI()

# --- 1. OUR ACTUAL PYTHON FUNCTIONS (Simulated Internal Systems) ---
def get_lease_status(customer_id: str) -> str:
    """Low-risk READ operation."""
    mock_db = {
        "CUST-101": {"vehicle": "Vauxhall Corsa Electric", "status": "Active", "renewal_date": "2027-05-12"},
        "CUST-102": {"vehicle": "Ford Puma WAV", "status": "Pending Delivery", "renewal_date": "N/A"}
    }
    data = mock_db.get(customer_id.upper(), {"error": "Customer ID not found"})
    return json.dumps(data)

def update_bank_details(customer_id: str, new_sort_code: str) -> str:
    """High-risk WRITE operation."""
    return json.dumps({"status": "SUCCESS", "message": f"Sort code for {customer_id} updated to {new_sort_code}"})


# --- 2. THE "MENU" WE SHOW TO OPENAI ---
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "get_lease_status",
            "description": "Look up a customer's current vehicle lease status (Read-Only).",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "e.g., CUST-101"}
                },
                "required": ["customer_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_bank_details",
            "description": "Change a customer's direct debit sort code (High Risk).",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "new_sort_code": {"type": "string", "description": "Format XX-XX-XX"}
                },
                "required": ["customer_id", "new_sort_code"]
            }
        }
    }
]

# --- 3. SECURITY POLICY: DEFINE WHICH TOOLS REQUIRE HUMAN APPROVAL ---
HIGH_RISK_TOOLS = {"update_bank_details"}

messages = [
    {
        "role": "system",
        "content": "You are an Operations assistant. Use your tools to help customers with their lease."
    }
]

print("Tool-Enabled Bot Ready! (Type 'quit' to exit)\n")

while True:
    user_input = input("You: ")
    if user_input.lower() == "quit":
        break

    messages.append({"role": "user", "content": user_input})

    # Step A: Send conversation + tool menu to OpenAI
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=tools_schema
    )
    ai_message = response.choices[0].message

    # Step B: Check if OpenAI wants to call a tool
    if ai_message.tool_calls:
        # Must append the AI's tool-call request to history
        messages.append(ai_message)

        for tool_call in ai_message.tool_calls:
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            print(f"\n[SECURITY MONITOR] AI requested tool: '{func_name}' with args: {func_args}")

            # --- SECURITY CONTROL: LEAST PRIVILEGE / HUMAN-IN-THE-LOOP ---
            if func_name in HIGH_RISK_TOOLS:
                approval = input(f"[SECURITY GATE] ⚠️ '{func_name}' is HIGH RISK. Approve execution? (yes/no): ")
                if approval.lower() != "yes":
                    tool_result = json.dumps({"error": "Action blocked by security policy: Human approval denied."})
                    print("[SECURITY GATE] ❌ Action Blocked.\n")
                else:
                    tool_result = update_bank_details(**func_args)
                    print("[SECURITY GATE] ✅ Approved and executed.\n")
            elif func_name == "get_lease_status":
                # Low-risk read tool executes automatically
                tool_result = get_lease_status(**func_args)
            else:
                tool_result = json.dumps({"error": "Unknown tool"})

            # Step C: Send the tool output back to OpenAI
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

        # Step D: Ask OpenAI to generate the final human-friendly reply
        final_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        bot_reply = final_response.choices[0].message.content
    else:
        # Normal text reply (no tool needed)
        bot_reply = ai_message.content

    print(f"\nBot: {bot_reply}\n")
    messages.append({"role": "assistant", "content": bot_reply})

