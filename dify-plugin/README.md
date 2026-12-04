# Phase Router

Phase Router is one OpenAI-compatible API for 350+ models. The `auto` model sends each request to the cheapest model that can handle it, every response carries the cost of the call, and every call gets a signed receipt.

Source: https://github.com/devcells/phase-router-skills/tree/main/dify-plugin

## Setup

1. Sign in at https://router.phase.xyz/dashboard and create an API key (`phk_...`).
2. In Dify, open **Settings → Model Provider**, find **Phase Router** and click **Setup**.
3. Paste the key and save. The plugin checks it with `GET https://router.phase.xyz/v1/key`, which is free.

## Usage

Pick a Phase Router model in any LLM node, agent or chat app. Choose `auto` to let the router pick a model for each request, or pick a model by id. Tool calling and streaming work through the standard OpenAI-compatible API.

## Models

Included models:

| Model | Context | Notes |
|---|---|---|
| `auto` | 262,144 | Router picks the model per request and bills that model's price |
| `glm-5.3` | 1,048,576 | Reasoning effort low / high / max |
| `kimi-k3.1-pro` | 1,048,576 | Reasoning effort low / high / max |
| `deepseek-v4.1-flash` | 1,048,576 | Vision; reasoning effort none / low / high / max |
| `qwen3-coder-480b` | 262,144 | Coding |
| `gpt-oss-120b` | 131,072 | Reasoning effort low / medium / high |

Any other model from https://router.phase.xyz/v1/models can be added with **Add Model**: enter the model id and its `phase.context_window`.

## Pricing

Prices are per 1M tokens, as listed in `/v1/models`. With an API key you pay only for tokens; there is no per-call fee. The exact cost of each call is in the response and in the receipt.

## Connection requirements

Outbound HTTPS to `router.phase.xyz`.

## Privacy

See [PRIVACY.md](PRIVACY.md).
