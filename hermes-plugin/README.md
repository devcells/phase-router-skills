# phase-router: Hermes Agent model provider

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) model provider plugin for **Phase Router**: one OpenAI-compatible API for 350+ models, with the price of each call in the answer and a signed receipt. It registers one provider, `phase` (alias `phase-router`), and nothing else.

- Endpoint: `https://router.phase.xyz/v1`, OpenAI chat completions.
- Key: `PHASE_API_KEY` (starts with `phk_`), from the [dashboard](https://router.phase.xyz/dashboard?utm_source=hermes-plugin&utm_medium=catalog&utm_campaign=distribution). With a key you pay token prices only; a per-call fee applies only to x402 wallet payments, which this plugin does not use.
- Models: the picker lists every chat model from the public catalog, routing classes first: `auto` (the router picks a model per message), `agentic` (tool use, long multi-step work), `premium` (strongest), `eco` (cheapest). `eco` is the default model for Hermes's auxiliary tasks.
- Cost: each answer's `usage.cost` (USD) is reported to Hermes as the actual cost of the call; the receipt id is `phase.task_id`, page `https://router.phase.xyz/receipts/<task_id>`.

## What the plugin does and does not touch

- **Network:** the plugin itself makes one unauthenticated `GET https://router.phase.xyz/v1/models` per process (retried at most every 10 minutes after a failure) to read the public model list and context windows. Chat requests go through Hermes's own client to `https://router.phase.xyz/v1`. Prompts, tool schemas and the key go to Phase Router only.
- **No base URL override:** there is no `*_BASE_URL` variable, and the catalog fetch refuses any endpoint that is not https, so the key is never sent anywhere but Phase Router.
- **Credentials:** Hermes reads `PHASE_API_KEY` and attaches it; the plugin never reads it, stores it or logs it.
- **Files, processes, hooks:** reads and writes no files, starts no process or thread, registers no tools, hooks or middleware. No telemetry.
- **Dependencies:** none beyond Hermes itself (standard library only).

## Install

```bash
hermes plugins install devcells/phase-router-skills#hermes-plugin --ref <40-character commit sha>
echo 'PHASE_API_KEY=phk_...' >> ~/.hermes/.env
hermes -z "hello" --provider phase -m auto
```

Or pick **Phase Router** in `hermes model`. To use it as the default, set `model.provider: phase` and `model.default: auto` in `~/.hermes/config.yaml`.

Without the plugin, Phase Router also works as a custom OpenAI-compatible endpoint: see [`../guides/hermes-agent.md`](../guides/hermes-agent.md).

## Check and test

```bash
hermes plugins validate hermes-plugin --install-deps
pytest --import-mode=importlib hermes-plugin/tests   # inside a Hermes environment
```

The tests use a mocked catalog: no network and no charges.
