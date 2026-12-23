#!/usr/bin/env python3
"""LLM eval harness — head-to-head comparison of OpenAI-compatible endpoints.

Measures TTFT (time to first token), total latency and tokens/s by STREAMING
each prompt, writes results.json + a verdict.md table. Use it before swapping
models or providers — decide with numbers, not vibes.

Usage:
  python3 eval_harness.py --endpoints http://host1:8000/v1 http://host2:8000/v1 \
      --models model_a model_b --prompts prompts.json --out results/
"""
import argparse, json, time, urllib.request
from pathlib import Path

def stream_chat(base_url: str, model: str, prompt: str, timeout=120, api_key=None):
    """POST /chat/completions with stream=true; return (ttft, total, chars, first_text)."""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                         "stream": True, "max_tokens": 256}).encode(),
        headers=headers)
    t0 = time.time(); ttft = None; text = ""
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"): continue
            payload = line[5:].strip()
            if payload == "[DONE]": break
            try:
                delta = json.loads(payload)["choices"][0]["delta"].get("content", "")
            except (KeyError, json.JSONDecodeError):
                continue
            if delta and ttft is None:
                ttft = time.time() - t0
            text += delta
    return ttft or (time.time() - t0), time.time() - t0, len(text), text[:280]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoints", nargs="+", required=True)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--prompts", required=True, help="JSON file: list of prompt strings")
    ap.add_argument("--api-key", default=None, help="Bearer token for all endpoints (or set EVAL_API_KEY env)")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    import os
    api_key = a.api_key or os.environ.get("EVAL_API_KEY")
    prompts = json.loads(Path(a.prompts).read_text())
    out_dir = Path(a.out); out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for ep in a.endpoints:
        for model in a.models:
            for i, p in enumerate(prompts):
                print(f"[eval] {ep} :: {model} :: prompt {i} ...")
                try:
                    ttft, total, chars, sample = stream_chat(ep, model, p, api_key=api_key)
                    results.append({"endpoint": ep, "model": model, "prompt_idx": i,
                                    "ttft_s": round(ttft, 3), "total_s": round(total, 2),
                                    "chars": chars, "sample": sample, "error": None})
                except Exception as e:
                    results.append({"endpoint": ep, "model": model, "prompt_idx": i,
                                    "error": str(e)[:200]})
    (out_dir / "results.json").write_text(json.dumps(results, indent=1))
    # verdict table
    lines = ["# Verdict\n", "| endpoint | model | prompt | TTFT (s) | total (s) | chars |",
             "|--|--|--|--|--|--|"]
    for r in results:
        if r.get("error"):
            lines.append(f"| {r['endpoint']} | {r['model']} | {r['prompt_idx']} | ERROR {r['error']} | | |")
        else:
            lines.append(f"| {r['endpoint']} | {r['model']} | {r['prompt_idx']} "
                         f"| {r['ttft_s']} | {r['total_s']} | {r['chars']} |")
    (out_dir / "verdict.md").write_text("\n".join(lines) + "\n")
    print(f"saved {out_dir}/results.json + verdict.md")

if __name__ == "__main__":
    main()
