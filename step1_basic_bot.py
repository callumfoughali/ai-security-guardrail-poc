from openai import OpenAI

# Automatically reads OPENAI_API_KEY from your environment variables
client = OpenAI()

# Conversation history starts with a System Prompt (defines behavior/rules)
messages = [
    {
        "role": "system",
        "content": "You are a helpful customer support assistant."
    }
]

print("Bot Ready! (Type 'quit' to exit)\n")

while True:
    user_input = input("You: ")
    if user_input.lower() == "quit":
        break

    # 1. Add user's message to the conversation history
    messages.append({"role": "user", "content": user_input})

    # 2. Send the full conversation to OpenAI
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )

    # 3. Extract the AI's reply
    bot_reply = response.choices[0].message.content
    print(f"\nBot: {bot_reply}\n")

    # 4. Save the AI's reply so it remembers the context
    messages.append({"role": "assistant", "content": bot_reply})
