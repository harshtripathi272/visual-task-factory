"""Model adapters. `openai` works with any OpenAI-compatible vision chat endpoint.
The `mock-*` adapters exist only to test the harness; never report them as model results."""
from __future__ import annotations
import base64, json, os, random, urllib.request

class Oracle:           # harness smoke test only: reads answers from the private file
    name = "mock-oracle"
    def __init__(self, answers): self.a = answers
    def ask(self, task, image_path): return self.a[task["task_id"]]

class Random:           # chance-level reference for the answer formats
    name = "mock-random"
    def __init__(self, seed=0): self.r = random.Random(seed)
    def ask(self, task, image_path):
        q, at = task["question"], task["answer_type"]
        if at == "bool": return self.r.choice(["yes", "no"])
        if at == "int": return str(self.r.randint(0, 60))
        if at == "time": return f"{self.r.randint(1, 12)}:{self.r.randrange(0, 60, 5):02d}"
        if task.get("params", {}).get("letter"): return self.r.choice("ABCDEFGH")
        return self.r.choice(["red", "blue", "green", "yellow", "purple", "orange", "teal", "pink"])

class OpenAICompat:
    def __init__(self, model, base_url=None, api_key=None):
        self.name = model
        self.url = (base_url or os.environ.get("VTF_BASE_URL", "https://api.openai.com/v1")).rstrip("/") + "/chat/completions"
        self.key = api_key or os.environ["VTF_API_KEY"]
        self.model = model
    def ask(self, task, image_path):
        b64 = base64.b64encode(open(image_path, "rb").read()).decode()
        max_tokens = int(os.environ.get("VTF_MAX_TOKENS", "1024"))  # reasoning models spend tokens before answering
        body = {"model": self.model, "temperature": 0, "max_tokens": max_tokens, "messages": [{"role": "user", "content": [
            {"type": "text", "text": task["question"] + "\nReply with only the answer, no explanation."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]}]}
        req = urllib.request.Request(self.url, json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            msg = json.load(r)["choices"][0]["message"]
            return msg.get("content") or ""
