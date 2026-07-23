# ai-agent — the Boot.dev AI agent course, on a local model

The Boot.dev course calls OpenRouter with model ID `openrouter/free`. This repo
runs the same course code against a model on your own machine instead. No API
key, no network, no per-token cost, no rate limits.

The model is **Qwen3.6-35B-A3B-4bit-DWQ** (a 35B mixture-of-experts model with
~3B active parameters per token), served by `mlx_lm.server`, which speaks the
OpenAI Chat Completions protocol. Because the protocol is the same, the course
code is unchanged — only three settings differ, and they live in `.env`.

Later lessons in the course add tool calling and an agent loop. Those work here
too: `mlx_lm.server` parses the model's tool calls into standard `tool_calls`
objects, verified working with this model.

## Requirements

- Apple Silicon Mac with **at least 32 GB** of unified memory. The model is
  19 GB on disk and peaks around 22.5 GB resident.
- `mlx-lm` — `brew install mlx-lm`
- `uv` for the Python side

Measured on an M5 Max / 64 GB: ~110 tokens/sec generation, ~2.2 s to first token.

## Setup

Download the weights once (~19 GB into `~/.cache/huggingface`):

```bash
hf download mlx-community/Qwen3.6-35B-A3B-4bit-DWQ
```

Then copy the config template:

```bash
cp .env.example .env
```

## Running

This takes **two terminals**. The model server is a separate long-running
process; your Python script just makes HTTP calls to it.

**Terminal 1 — the model server:**

```bash
mlx_lm.server \
  --model mlx-community/Qwen3.6-35B-A3B-4bit-DWQ \
  --host 127.0.0.1 --port 8080
```

Leave this running. The first request loads 19 GB into memory and takes a
while; after that the model stays resident and responses are fast.

Passing `--model` preloads the weights. Without it the server waits and loads
whatever model the first request names, which makes that request look like it
has hung.

On startup the server pings huggingface.co to check for a newer revision, which
stalls on a bad classroom network even though the weights are already local.
Prefix the command with `HF_HUB_OFFLINE=1` to skip that check entirely:

```bash
HF_HUB_OFFLINE=1 mlx_lm.server --model mlx-community/Qwen3.6-35B-A3B-4bit-DWQ \
  --host 127.0.0.1 --port 8080
```

**Terminal 2 — the agent:**

```bash
uv run main.py
```

Check the server is healthy before blaming your code:

```bash
curl -s localhost:8080/health
curl -s localhost:8080/v1/models | python3 -m json.tool
```

## What changed from the hosted-OpenAI version

Three settings, in `.env`:

```
OPENAI_BASE_URL=http://127.0.0.1:8080/v1
OPENAI_API_KEY=local-no-key-needed
MODEL=mlx-community/Qwen3.6-35B-A3B-4bit-DWQ
```

`mlx_lm.server` never checks the key, but the SDK refuses to construct a client
without one, so it gets a placeholder.

## Things that differ from the hosted API

**Not every endpoint exists.** `mlx_lm.server` implements
`/v1/chat/completions`, `/v1/completions`, `/v1/models`, and `/health`. That's
all. There is **no Responses API** — `client.responses.create(...)` will 404.

**No structured outputs.** `response_format=` and `.parse(...)` are not
supported. If you need JSON out, either ask for it in the prompt and parse it
yourself, or express the schema as a tool — tool calling *is* supported, and is
the more reliable of the two.

**Thinking tokens — the one real gotcha.** Qwen3.6 reasons before answering.
The server strips the `<think>` block out of `content` and returns it in a
non-standard `reasoning` field. Left on, the model spends the entire default
512-token budget thinking, and `print(response.choices[0].message.content)`
prints `None` with `finish_reason: "length"`. The hosted models the course uses
answer directly, so switch reasoning off to match:

```python
extra_body={"chat_template_kwargs": {"enable_thinking": False}}
```

Every `create()` call in this repo passes that. If you'd rather keep the
reasoning, raise `max_tokens` well above 512 instead, and read the trace with
`getattr(msg, "reasoning", None)` — never `msg.reasoning`, since the SDK's typed
model doesn't declare that field.

**Two separate Python installs.** `mlx_lm.server` runs from Homebrew's Python;
this project runs from `.venv`. They never import each other — the only thing
between them is HTTP. Don't `uv add mlx-lm`.

**Context.** The model supports a 262k context window, but memory is allocated
on demand. Keep `max_tokens` modest unless you have headroom to spare.
