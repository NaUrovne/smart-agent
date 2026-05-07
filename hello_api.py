import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=256,
    messages=[
        {"role": "user", "content": "What is 2 + 2? Reply in one sentence."}
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)
