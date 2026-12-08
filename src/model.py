"""Model layer: OpenRouter, any other LiteLLM model string, and a mock model for testing.

Every model is a callable (uid, messages) -> response text. Real models also keep a log of
their calls in `.calls` (tokens, reasoning tokens, cost in USD, seconds), which run.py saves
as usage.json, so cost and latency are measured, not estimated.

OpenRouter models (`model: openrouter/<id>`, e.g. openrouter/openai/gpt-6-luna) are called
directly over HTTP because OpenRouter returns the billed cost and the reasoning-token count
with every response. Settings used from the config:
    max_tokens        output cap; for reasoning models it includes the reasoning tokens
    temperature       sent only if set (reasoning models such as gpt-6-luna do not take it)
    reasoning_effort  "low", "medium", "high", ... -> {"reasoning": {"effort": ...}}
    seed              sent if set
    max_cost          stop the run once the calls so far cost more than this (USD)
    model_kwargs      any extra request fields
The API key is read from OPENROUTER_API_KEY (put it in .env).
"""
import http.client
import json
import logging
import os
import time
import urllib.error
import urllib.request

log = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1"
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529}


class BudgetExceeded(RuntimeError):
    pass


def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass


def get_model(cfg, gold_by_uid=None):
    """Return a callable (uid, messages) -> response text."""
    if cfg.get("mock"):
        return MockModel(gold_by_uid or {})
    load_env()
    if cfg["model"].startswith("openrouter/"):
        return OpenRouterModel(cfg)
    return LiteLLMModel(cfg)


class _Logged:
    def __init__(self, cfg):
        self.cfg = cfg
        self.calls = []

    @property
    def cost(self):
        return sum(c.get("cost") or 0.0 for c in self.calls)

    def _check_budget(self):
        cap = self.cfg.get("max_cost")
        if cap is not None and self.cost > cap:
            raise BudgetExceeded(f"spent ${self.cost:.4f}, over max_cost ${cap}")


class OpenRouterModel(_Logged):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.key = os.environ.get("OPENROUTER_API_KEY")
        if not self.key:
            raise RuntimeError("OPENROUTER_API_KEY is not set (put it in .env)")
        self.model_id = cfg["model"].removeprefix("openrouter/")

    def body(self, messages):
        b = {"model": self.model_id, "messages": messages, "max_tokens": self.cfg.get("max_tokens", 8000)}
        if self.cfg.get("temperature") is not None:
            b["temperature"] = self.cfg["temperature"]
        if self.cfg.get("reasoning_effort"):
            b["reasoning"] = {"effort": self.cfg["reasoning_effort"]}
        if self.cfg.get("seed") is not None:
            b["seed"] = self.cfg["seed"]
        b.update(self.cfg.get("model_kwargs") or {})
        return b

    def post(self, body, tries=5):
        data = json.dumps(body).encode("utf-8")
        for k in range(tries):
            req = urllib.request.Request(
                f"{OPENROUTER_URL}/chat/completions", data=data, method="POST",
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.cfg.get("timeout", 900)) as r:
                    out = json.loads(r.read().decode("utf-8"))
                if "error" in out and not out.get("choices"):
                    raise urllib.error.HTTPError(req.full_url, int(out["error"].get("code") or 500),
                                                 str(out["error"].get("message")), None, None)
                return out
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:500] if e.fp else str(e.msg)
                if e.code not in RETRY_STATUS or k == tries - 1:
                    raise RuntimeError(f"OpenRouter HTTP {e.code}: {msg}") from None
                log.warning("OpenRouter HTTP %s, retrying: %s", e.code, msg[:200])
            except (urllib.error.URLError, TimeoutError, ConnectionError,
                    http.client.HTTPException, json.JSONDecodeError) as e:
                # HTTPException covers a connection dropped while the body is read (IncompleteRead,
                # seen once on Dec 8); a truncated body can also fail to parse. The lost response may
                # still be billed by OpenRouter but is not in usage.json.
                if k == tries - 1:
                    raise
                log.warning("OpenRouter network error, retrying: %r", e)
            time.sleep(5 * 2 ** k)

    def __call__(self, uid, messages):
        self._check_budget()
        t0 = time.time()
        out = self.post(self.body(messages))
        choice = out["choices"][0]
        usage = out.get("usage") or {}
        call = {
            "uid": uid,
            "model": out.get("model"),
            "provider": out.get("provider"),
            "finish_reason": choice.get("finish_reason"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "cost": usage.get("cost"),
            "seconds": round(time.time() - t0, 1),
            "generation_id": out.get("id"),
        }
        self.calls.append(call)
        if call["finish_reason"] == "length":
            log.warning("%s: output hit max_tokens (%s); the answer is probably cut off",
                        uid, self.cfg.get("max_tokens"))
        log.info("%s: %s in / %s out (%s reasoning) tokens, $%.4f, %.0fs", uid, call["prompt_tokens"],
                 call["completion_tokens"], call["reasoning_tokens"], call["cost"] or 0, call["seconds"])
        return choice["message"].get("content") or ""


class LiteLLMModel(_Logged):
    def __call__(self, uid, messages):
        import litellm  # imported lazily so mock and OpenRouter runs need no LiteLLM

        self._check_budget()
        t0 = time.time()
        kw = {"temperature": self.cfg["temperature"]} if self.cfg.get("temperature") is not None else {}
        resp = litellm.completion(model=self.cfg["model"], messages=messages,
                                  max_tokens=self.cfg.get("max_tokens", 8000), **kw,
                                  **(self.cfg.get("model_kwargs") or {}))
        u = getattr(resp, "usage", None)
        self.calls.append({
            "uid": uid, "model": self.cfg["model"], "provider": None,
            "finish_reason": resp.choices[0].finish_reason,
            "prompt_tokens": getattr(u, "prompt_tokens", None),
            "completion_tokens": getattr(u, "completion_tokens", None),
            "reasoning_tokens": None,
            "cost": (getattr(resp, "_hidden_params", None) or {}).get("response_cost"),
            "seconds": round(time.time() - t0, 1),
        })
        return resp.choices[0].message.content or ""


def openrouter_prices(model_id):
    """Current OpenRouter price entry for a model (saved with each run for provenance)."""
    try:
        with urllib.request.urlopen(f"{OPENROUTER_URL}/models", timeout=60) as r:
            for m in json.loads(r.read().decode("utf-8"))["data"]:
                if m["id"] == model_id:
                    return {"id": m["id"], "name": m.get("name"), "pricing": m.get("pricing"),
                            "context_length": m.get("context_length")}
    except Exception as e:  # provenance only; never fail a run over it
        log.warning("could not fetch OpenRouter prices: %s", e)
    return None


def openrouter_credit():
    """{'usage': ..., 'limit': ..., 'limit_remaining': ...} for the API key, or None."""
    load_env()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    req = urllib.request.Request(f"{OPENROUTER_URL}/key", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8")).get("data", {})
        return {k: d.get(k) for k in ("usage", "limit", "limit_remaining")}
    except Exception as e:
        log.warning("could not read OpenRouter credit: %s", e)
        return None


class MockModel:
    """Echoes gold with one perturbation and one invented record.

    Lets you check parsing, grounding, matching, and metrics without an API key.
    """

    def __init__(self, gold_by_uid):
        self.gold = gold_by_uid
        self.calls = []
        self.cost = 0.0

    def tracker_ops(self, user):
        """Tracker mode: create operations for gold records whose first quote is in the NEW lines."""
        import re
        meeting = re.search(r"^Meeting: (\S+)", user, re.M).group(1)
        new = user.split("NEW lines:\n", 1)[1].rsplit("\n\nReturn the JSON array", 1)[0]
        squash = lambda s: re.sub(r"\W+", " ", s).lower().strip()
        ops = []
        for rec in self.gold.get(meeting, []):
            ev = rec.evidence[0].text if rec.evidence else ""
            if ev and squash(ev) in squash(new):
                r = rec.model_dump(include={"owner", "action", "object", "commitment_force", "conditions_cnf",
                                            "deadline", "status", "uncertainty"})
                r["status"] = "active" if r["status"] == "revised" else r["status"]
                ops.append({"op": "create", "record": r, "evidence": [ev]})
        return ops

    def __call__(self, uid, messages):
        self.calls.append({"uid": uid, "model": "mock", "cost": 0.0, "seconds": 0.0})
        if "JSON array of operations" in messages[0]["content"]:
            return json.dumps(self.tracker_ops(messages[-1]["content"]))
        uids = [u for u in self.gold if f"=== Meeting {u} ===" in messages[-1]["content"]] or [uid]
        out = []
        for u in uids:
            for i, rec in enumerate(self.gold.get(u, [])):
                d = rec.model_dump()
                if i == 0 and d.get("owner") and " and " in d["owner"]:
                    d["owner"] = d["owner"].split(" and ")[0]  # partial owner
                out.append(d)
        out.append({
            "uid": uids[0],
            "commitment_id": "P999",
            "owner": "staff",
            "action": "schedule",
            "object": "follow-up hearing",
            "commitment_force": "intention",
            "condition": None,
            "deadline": "next month",
            "status": "proposed",
            "evidence": {"text": "this sentence does not appear in the transcript"},
            "revision_of": None,
            "uncertainty": False,
        })
        # Wrapped in a code fence to exercise the parser.
        return "```json\n" + json.dumps(out, indent=2) + "\n```"
