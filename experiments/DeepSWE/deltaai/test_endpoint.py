#!/usr/bin/env python3
"""Check a running serve_vllm.sbatch endpoint from a DeltaAI login node. Standard library only.

Usage: python3 test_endpoint.py <jobid>            (reads $BASE/serve/<jobid>.endpoint and ~/.vllm_key)
       python3 test_endpoint.py --url http://127.0.0.1:28000 --name Qwen3.8-27B --key-file vllm.env

Checks:
  1. /v1/models lists the served name
  2. a chat completion with a `bash` tool comes back as a structured tool call (qwen3_coder parser),
     with the thinking split into reasoning_content (qwen3 reasoning parser)
  3. decode speed with 1 and with 2 concurrent requests (the laptop runs 2 agent tasks at once)
  4. (--long-context N, default 131072; 0 = skip) streaming at ~N prompt tokens: cold prefill time,
     prefix-cache-hit time to first token, and decode speed at that context length
"""
import argparse
import json
import os
import re
import threading
import time
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("jobid", nargs="?")
ap.add_argument("--url")
ap.add_argument("--name")
ap.add_argument("--key-file", default=os.path.expanduser("~/.vllm_key"))
ap.add_argument("--decode-tokens", type=int, default=1024)
ap.add_argument("--long-context", type=int, default=131072)
a = ap.parse_args()

if a.jobid:
    node, port, name = open(f"/work/hdd/YOUR_PROJECT/{os.environ['USER']}/serve/{a.jobid}.endpoint").read().split()
    url, name = f"http://{node}:{port}", a.name or name
else:
    url, name = a.url, a.name
raw = open(a.key_file).read()
m = re.search(r"VLLM_API_KEY\s*=\s*\"?([^\"\s]+)", raw)
key = m.group(1) if m else raw.strip()


def call(path, body=None, timeout=600):
    req = urllib.request.Request(url + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


ok = True

# 1. model list
models = [m["id"] for m in call("/v1/models")["data"]]
print(f"[1] models: {models}  max_model_len: {call('/v1/models')['data'][0].get('max_model_len')}")
ok &= name in models

# 2. tool call + reasoning split (sampling params left to the server: generation_config defaults)
tools = [{"type": "function", "function": {
    "name": "bash", "description": "Run a bash command and return its output.",
    "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}]
t0 = time.time()
r = call("/v1/chat/completions", {
    "model": name, "tools": tools, "max_tokens": 4096,
    "messages": [{"role": "system", "content": "You are a coding agent. Use the bash tool to act."},
                 {"role": "user", "content": "Count the Python files under /repo. Use the bash tool."}]})
msg = r["choices"][0]["message"]
tc = msg.get("tool_calls") or []
reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
print(f"[2] {time.time() - t0:.1f}s finish={r['choices'][0]['finish_reason']} usage={r['usage']}")
print(f"    reasoning chars={len(reasoning)}  content={(msg.get('content') or '')[:120]!r}")
for c in tc:
    print(f"    tool_call: {c['function']['name']}({c['function']['arguments']})")
args_ok = bool(tc) and tc[0]["function"]["name"] == "bash" and "command" in json.loads(tc[0]["function"]["arguments"])
print(f"    tool call parsed: {args_ok}   reasoning split: {bool(reasoning)}   "
      f"no raw <tool_call> in content: {'<tool_call>' not in (msg.get('content') or '')}")
ok &= args_ok


# 3. decode speed
def decode(out, i):
    t = time.time()
    r = call("/v1/chat/completions", {
        "model": name, "max_tokens": a.decode_tokens, "min_tokens": a.decode_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [{"role": "user", "content": "Write a long, detailed tutorial on B-trees with code."}]})
    out[i] = (r["usage"]["completion_tokens"], time.time() - t)


for n in (1, 2):
    out = [None] * n
    th = [threading.Thread(target=decode, args=(out, i)) for i in range(n)]
    [t.start() for t in th]
    [t.join() for t in th]
    per = [tok / sec for tok, sec in out]
    print(f"[3] concurrency {n}: per-request {', '.join(f'{p:.1f}' for p in per)} tok/s, "
          f"aggregate {sum(tok for tok, _ in out) / max(sec for _, sec in out):.1f} tok/s")



# 4. long context: cold prefill, prefix-cache hit, decode at length (agent prompts reach 100K-290K tokens)
def stream(body):
    body = dict(body, stream=True, stream_options={"include_usage": True})
    req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    t0, ttft, usage = time.time(), None, None
    with urllib.request.urlopen(req, timeout=1800) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            d = json.loads(line[5:])
            usage = d.get("usage") or usage
            delta = (d.get("choices") or [{}])[0].get("delta") or {}
            if ttft is None and (delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning")):
                ttft = time.time() - t0
    return ttft, time.time() - t0, usage


if a.long_context:
    code = "\n".join(f"def f_{i}(x):\n    return x * {i} + {i % 7}" for i in range(a.long_context // 20))
    for tag, q in (("cold", "What does f_123 return for x=2?"), ("cached prefix", "What does f_456 return for x=3?")):
        try:
            ttft, total, u = stream({
                "model": name, "max_tokens": 256, "min_tokens": 256,
                "chat_template_kwargs": {"enable_thinking": False},
                "messages": [{"role": "user", "content": code + "\n\n" + q + " Then explain your reasoning at length."}]})
            n_out = u["completion_tokens"]
            print(f"[4] long context, {tag}: prompt {u['prompt_tokens']} tok, time to first token {ttft:.1f}s "
                  f"(~{u['prompt_tokens'] / ttft:.0f} tok/s prefill), decode {(n_out - 1) / (total - ttft):.1f} tok/s, "
                  f"cached tokens {(u.get('prompt_tokens_details') or {}).get('cached_tokens')}")
        except Exception as e:  # report, don't fail the basic checks
            print(f"[4] long context, {tag}: ERROR {e!r}")

print("PASS" if ok else "FAIL")
