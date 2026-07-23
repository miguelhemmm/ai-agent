import os
import argparse

from dotenv import load_dotenv
from openai import OpenAI

from prompts import system_prompt
from call_function import available_functions, call_function

load_dotenv()

# The course points these at OpenRouter. We point them at mlx_lm.server running
# on this machine instead -- same protocol, so the code below is unchanged.
client = OpenAI(
    base_url=os.environ["OPENAI_BASE_URL"],
    api_key=os.environ["OPENAI_API_KEY"],
)

parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("user_prompt", type=str, help="User prompt")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": args.user_prompt},
]

# Feedback loop: call the model, run any tools it asks for, feed results back,
# repeat until it produces a final text answer. Capped so it can't spin forever.
for _ in range(20):
    response = client.chat.completions.create(
        model=os.environ["MODEL"],  # course uses "openrouter/free"
        messages=messages,
        tools=available_functions,  # tool schemas the LLM may request
        temperature=0,  # deterministic output for consistent test results
        # Qwen3.6 reasons before answering. Left on, it spends the whole token
        # budget thinking and `content` comes back as None. The hosted models the
        # course uses answer directly, so switch reasoning off to match.
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )
    if args.verbose:
        print("Prompt tokens: ", response.usage.prompt_tokens)
        print("Response tokens: ", response.usage.completion_tokens)

    message = response.choices[0].message
    # Record the assistant turn (carries any tool_calls) so the next request
    # sees the full conversation.
    messages.append(message.model_dump(exclude_none=True))

    # No tool calls -> the model has a final answer. Print it and stop.
    if not message.tool_calls:
        print(message.content)
        break

    # Otherwise run each requested tool and append its result. Every tool call
    # must be answered before the next assistant turn.
    for tool_call in message.tool_calls:
        result_message = call_function(tool_call, args.verbose)
        # Every call must produce content; empty means something broke.
        if not result_message["content"]:
            raise Exception(f"Empty result from function {tool_call.function.name}")
        if args.verbose:
            print(f"-> {result_message['content']}")
        messages.append(result_message)
else:
    # Loop exhausted without a final answer.
    print("Error: agent hit the 20-iteration limit without finishing")
    raise SystemExit(1)
