# Strict local text inference (proposal)

This opt-in profile covers **text requests through backend/core/llm_client.py only**. Existing hosted behavior stays unchanged when the flag is off. This is not a guarantee of ₹0 hosting/compute or all-feature offline operation.

1. Install Ollama on the same host. Review model weight license, pin and download an allowed model (llama3.2:3b or qwen2.5:3b) before going offline.
2. Disable Ollama cloud features in the **server environment** with OLLAMA_NO_CLOUD=1, restart it, and verify its logs say cloud is disabled. See https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features.
3. Set in backend/.env: SAATHI_LOCAL_LLM_ONLY=true, OLLAMA_BASE_URL=http://127.0.0.1:11434, OLLAMA_MODEL=qwen2.5:3b. No hosted LLM credentials needed in this mode.
4. For fully offline demonstrations, additionally set WEB_SEARCH_ENABLED=false; remote market lookups, speech and LiveKit/WhatsApp are separate pathways. Do not enable them or claim offline operation until their egress is tested. For voice, pre-cache faster-whisper/Piper models and remove hosted fallback in a separate reviewed change. Do not use actual customer details during tests.
5. The strict text profile rejects a non-loopback endpoint, disallowed model, oversized context, malformed/empty response, timeout or transport failure; the existing agents can revert to their deterministic heuristics. The hard input bound is a character guard, not a model tokenizer; retrieve and truncate evidence by actual tokens before increasing context.
6. No cross-session prompt cache in the strict path. A future cache must be scoped by user/session and evidence version, allow invalidation, and avoid raw sensitive logs. Existing usage counters are approximate and process-level. Report each request's provider, latency and cache use without storing prompt contents.

Testing: `SAATHI_LOCAL_LLM_ONLY=true python -m unittest discover -s tests -p test_strict_local_text.py -v` (7 synthetic contract tests passed on extracted exact modified source). No actual local model evaluation or API/voice/UI integration was run. Before merging, run the full repository suite, enforce no external network during text tests, verify actual offline Ollama, compare cited advisory/eligibility and Hindi/Hinglish on fresh synthetic cases. The lender remains the authority for scheme approval; stale or conflicting scheme thresholds must be reconciled separately.

Do not deploy a quantized model inside the existing public serverless frontend. Run locally or on a private host with measured CPU/RAM/concurrency; a free cloud instance might be unable to load model weights. Existing deterministic fallback is the best low-resource public demonstration until capacity is verified.
