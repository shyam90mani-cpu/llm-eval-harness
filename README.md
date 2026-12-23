# llm-eval-harness

Decide model/provider swaps with numbers, not vibes.

- Streams `/chat/completions` from any **OpenAI-compatible** endpoint (vLLM,
  Ollama, llama.cpp servers, hosted APIs).
- Measures **TTFT** (time to first token), total latency, output volume.
- Emits `results.json` + a `verdict.md` comparison table per endpoint x model x prompt.

```bash
python3 eval_harness.py \
  --endpoints http://box-a:8000/v1 http://box-b:8000/v1 \
  --models qwen-4b llama-8b --prompts prompts.json --out results/
```

`stub_server.py` is a fake streaming endpoint for offline tests. Stdlib only.
Used to audition replacement models for an always-on agent on an NVIDIA DGX
Spark (GB10). MIT license.
