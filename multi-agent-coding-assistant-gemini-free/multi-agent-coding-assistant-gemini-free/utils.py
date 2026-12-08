import os
import json
import re
import time
import threading
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load .env automatically (works on Windows, macOS, and Linux).
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

# Stable Gemini models that currently have a free tier in Google AI Studio.
FLASH_LITE = "gemini-3.5-flash-lite"
FLASH = "gemini-3.5-flash"
MAX_GEMINI_ATTEMPTS = 5

# Kept as explicit role aliases so each agent can be changed independently later.
CLASSIFIER_MODEL = FLASH_LITE
PLANNER_MODEL = FLASH
ARCHITECT_MODEL = FLASH
ANALYSIS_MODEL = FLASH
DESIGN_MODEL = FLASH
CODER_MODEL = FLASH
REVIEWER_MODEL = FLASH_LITE
TESTING_MODEL = FLASH_LITE
DEVELOPMENT_MODEL = FLASH
PROJECT_MANAGER_MODEL = FLASH_LITE
CHAT_MODEL = FLASH

# This converted build is intended for Gemini's free tier, so the local cost
# display stays at $0.00. Google may still enforce request/token rate limits.
_PRICE: dict[str, dict[str, float]] = {
    FLASH_LITE: {"input": 0.0, "output": 0.0},
    FLASH: {"input": 0.0, "output": 0.0},
}

# Thread-local metrics accumulator
_tl = threading.local()


def start_metrics_collection() -> None:
    _tl.data = {}


def get_collected_metrics() -> dict:
    return getattr(_tl, "data", {})


def _record(agent: str, model: str, input_tok: int, output_tok: int, elapsed: float) -> None:
    data = getattr(_tl, "data", None)
    if data is None:
        return
    price = _PRICE.get(model, {"input": 0.0, "output": 0.0})
    cost = (input_tok * price["input"] + output_tok * price["output"]) / 1_000_000
    if agent not in data:
        data[agent] = {
            "input_tokens": 0,
            "output_tokens": 0,
            "cost": 0.0,
            "elapsed": 0.0,
            "calls": 0,
            "model": model,
        }
    data[agent]["input_tokens"] += input_tok
    data[agent]["output_tokens"] += output_tok
    data[agent]["cost"] += cost
    data[agent]["elapsed"] += elapsed
    data[agent]["calls"] += 1


def chat(
    system: str,
    user: str,
    max_tokens: int = 4096,
    model: str = FLASH_LITE,
    prefill: str = "",
    _agent: str = "unknown",
    json_mode: bool = False,
) -> str:
    """Send one prompt to Gemini and return plain text.

    The original project used Anthropic. This wrapper preserves the same
    function signature so the rest of the multi-agent pipeline stays intact.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY environment variable not set. "
            "Create a .env file in the project root with GEMINI_API_KEY=your_key"
        )

    client = genai.Client(api_key=api_key)

    # Gemini does not use Anthropic-style assistant prefilling. No current
    # project call needs it, but this keeps backwards compatibility if added.
    contents = user
    if prefill:
        contents += f"\n\nStart your answer exactly with this text:\n{prefill}"

    t0 = time.time()
    config_kwargs = {
        "system_instruction": system,
        "max_output_tokens": max_tokens,
    }
    if json_mode:
        config_kwargs["response_mime_type"] = "application/json"

    response = None
    for attempt in range(MAX_GEMINI_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(**config_kwargs),
            )
            break
        except Exception as exc:
            message = str(exc)
            upper_message = message.upper()
            is_transient = (
                "429" in message
                or "RESOURCE_EXHAUSTED" in upper_message
                or "503" in message
                or "UNAVAILABLE" in upper_message
            )
            if is_transient and attempt < MAX_GEMINI_ATTEMPTS - 1:
                time.sleep(2 ** attempt)
                continue
            if "429" in message or "RESOURCE_EXHAUSTED" in upper_message:
                if model != FLASH_LITE:
                    print(f"[Gemini] {model} quota exhausted; retrying with {FLASH_LITE}.")
                    return chat(
                        system,
                        user,
                        max_tokens=max_tokens,
                        model=FLASH_LITE,
                        prefill=prefill,
                        _agent=_agent,
                        json_mode=json_mode,
                    )
                raise RuntimeError(
                    f"Gemini free-tier rate limit reached after {MAX_GEMINI_ATTEMPTS} attempts. "
                    "The daily model quota may be exhausted. Try again tomorrow or use another Gemini project. "
                    "Original error: " + message
                ) from exc
            if "503" in message or "UNAVAILABLE" in upper_message:
                raise RuntimeError(
                    f"Gemini is temporarily unavailable after {MAX_GEMINI_ATTEMPTS} attempts. "
                    "Please try again in a moment. Original error: " + message
                ) from exc
            if "API_KEY" in upper_message or "API KEY" in upper_message or "401" in message or "403" in message:
                raise RuntimeError(
                    "Gemini API key was rejected. Check GEMINI_API_KEY in your .env file. "
                    "Original error: " + message
                ) from exc
            raise

    elapsed = time.time() - t0

    usage = getattr(response, "usage_metadata", None)
    input_tok = int(getattr(usage, "prompt_token_count", 0) or 0) if usage else 0
    output_tok = int(getattr(usage, "candidates_token_count", 0) or 0) if usage else 0
    _record(_agent, model, input_tok, output_tok, elapsed)

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise RuntimeError(
            f"Gemini returned an empty response using model {model}. "
            "Try the request again or shorten the prompt."
        )

    return prefill + text if prefill else text


def _recover_partial_json(text: str) -> dict:
    result = {}
    pattern = re.compile(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"', re.DOTALL)
    for m in pattern.finditer(text):
        key = m.group(1).encode().decode("unicode_escape", errors="replace")
        val = m.group(2).encode().decode("unicode_escape", errors="replace")
        result[key] = val
    return result


def extract_json(text: str) -> dict:
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    candidate = fenced.group(1).strip() if fenced else text.strip()

    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass

    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end != -1:
        try:
            return json.loads(candidate[start : end + 1])
        except json.JSONDecodeError:
            pass

    blob = candidate[start:] if start != -1 else candidate
    recovered = _recover_partial_json(blob)
    if recovered:
        print(f"[utils] Recovered {len(recovered)} file(s) from truncated JSON.")
        return recovered

    raise ValueError(f"No valid JSON object found in response:\n{text[:500]}")


def write_output_files(code_files: dict) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for filename, content in code_files.items():
        filepath = os.path.join(OUTPUT_DIR, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  [wrote] {filepath}")
