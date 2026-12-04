# Privacy

This plugin connects Dify to Phase Router (https://router.phase.xyz).

**What is sent.** The messages, tool definitions and model parameters of each request you run in Dify go to `https://router.phase.xyz/v1`, together with your Phase Router API key. Phase Router forwards the request to the host of the model it routes to (for example DeepInfra or OpenRouter) and returns the answer.

**What Phase Router keeps.** For billing, each call leaves a receipt: the model, token counts, price and time. The request and answer texts are not stored by Phase Router. The model's host processes them under its own terms.

**What the plugin keeps.** Nothing. Your API key is stored by Dify as a secret credential and is sent only to `router.phase.xyz`.

**Contact.** ai@phase.xyz
