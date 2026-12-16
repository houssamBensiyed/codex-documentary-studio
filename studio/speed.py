"""Select eligible workers using short, cached read-only timing probes."""

import hashlib
import json
import math
import os
import tempfile
import time
from pathlib import Path

from .routing import WORKERS

_VERSION = 1
_MAX_AGE = 86400
_INSTRUCTIONS = (
    "You are a timing probe. Do not use tools or access files. Follow the user request exactly."
)
_PROMPT = "Reply with exactly the single word: READY"


def eligible(catalog, effort):
    """Return supported worker model IDs from raw model/list entries."""
    return sorted(
        {
            m["model"]
            for m in catalog
            if isinstance(m, dict)
            and m.get("model") in WORKERS
            and m.get("hidden") is False
            and {"text", "image"} <= set(m.get("inputModalities") or [])
            and any(
                isinstance(e, dict) and e.get("reasoningEffort") == effort
                for e in (m.get("supportedReasoningEfforts") or [])
            )
        }
    )


def validate(selection):
    """Validate a normalized selection; return it for convenient composition."""
    if not isinstance(selection, dict) or set(selection) != {"model", "effort", "seconds"}:
        raise ValueError("Invalid speed selection")
    model, effort, seconds = selection["model"], selection["effort"], selection["seconds"]
    if effort not in ("low", "medium") or not isinstance(seconds, dict) or not seconds:
        raise ValueError("Invalid speed selection")
    if any(
        k not in WORKERS
        or isinstance(v, bool)
        or not isinstance(v, (int, float))
        or not math.isfinite(v)
        or v < 0
        for k, v in seconds.items()
    ):
        raise ValueError("Invalid speed durations")
    if len(seconds) == 1:
        if next(iter(seconds.values())) != 0:
            raise ValueError("Single worker must have zero duration")
    elif any(v <= 0 for v in seconds.values()):
        raise ValueError("Invalid speed durations")
    if model not in seconds or model != min(seconds, key=lambda k: (seconds[k], k)):
        raise ValueError("Speed winner does not match durations")
    return selection


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def select(host, root, catalog, effort):
    if effort not in ("low", "medium"):
        raise ValueError("Worker effort must be low or medium")
    ids = eligible(catalog, effort)
    if not ids:
        raise ValueError("No eligible workers for requested effort")
    if len(ids) == 1:
        return validate({"model": ids[0], "effort": effort, "seconds": {ids[0]: 0}})
    key = {"version": _VERSION, "models": ids, "effort": effort}
    path = Path(root) / "execution" / "speed" / (_digest(key) + ".json")
    now = time.time()
    if path.exists():
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            payload = record["payload"]
            if record["checksum"] != _digest(payload) or payload["key"] != key:
                raise ValueError("Speed cache integrity check failed")
            created = payload["created"]
            if (
                isinstance(created, bool)
                or not isinstance(created, (int, float))
                or not math.isfinite(created)
                or created > now
            ):
                raise ValueError("Invalid speed cache time")
            selection = validate(payload["selection"])
            if selection["effort"] != effort or sorted(selection["seconds"]) != ids:
                raise ValueError("Speed cache does not match workers")
            if now - created <= _MAX_AGE:
                return selection
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid speed cache") from exc
    seconds = {}
    for model in ids:
        result = host.run(
            model=model,
            effort=effort,
            instructions=_INSTRUCTIONS,
            prompt=_PROMPT,
            cwd=str(Path(root).resolve()),
            read_only=True,
        )
        if (
            not isinstance(result, dict)
            or result.get("model") != model
            or result.get("text") != "READY"
        ):
            raise ValueError("Speed probe returned an unexpected model or response")
        duration = result.get("elapsed_s")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (float, int))
            or not math.isfinite(duration)
            or duration <= 0
        ):
            raise ValueError("Speed probe returned an invalid duration")
        seconds[model] = float(duration)
    selection = validate(
        {"model": min(seconds, key=lambda k: (seconds[k], k)), "effort": effort, "seconds": seconds}
    )
    payload = {"key": key, "created": time.time(), "selection": selection}
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as f:
            temp = f.name
            json.dump({"payload": payload, "checksum": _digest(payload)}, f, sort_keys=True)
        os.replace(temp, path)
    finally:
        if temp and os.path.exists(temp):
            os.unlink(temp)
    return selection
