"""Gemini AI helper layer for UrjaMitra (reports, vision, letter polish, and Q&A)."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import re
import time
from typing import Any

import streamlit as st

AUTO = "Auto (Best Free/Fast)"
DEFAULT_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
]

_BLOCKED_SUBSTRINGS = (
    "embedding",
    "imagen",
    "image",
    "tts",
    "live",
    "transcribe",
    "audio",
    "veo",
    "omni",
    "nano-banana",
    "gemini-1.",
    "gemini-2.0",
    "gemini-2.5",
    "pro-preview",
    "argon",
    "carbon",
    "neon",
)

QUOTE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "quoted_total_inr": {
            "type": "NUMBER",
            "description": (
                "Total pre-subsidy / gross quotation or material+installation amount in INR. "
                "Prefer gross/total project cost before deducting subsidy; only use net payable if gross total is absent (0 if not clearly visible)."
            ),
        },
        "amount_basis": {
            "type": "STRING",
            "description": "Whether quoted_total_inr came from 'gross_or_total_quote', 'net_payable_after_subsidy', or 'unclear'.",
        },
        "system_size_value": {
            "type": "NUMBER",
            "description": "System capacity in kW or HP (0 if not clearly visible).",
        },
        "system_size_unit": {
            "type": "STRING",
            "description": "Unit of capacity: 'kW', 'HP', or 'UNKNOWN'.",
        },
        "panel_brand_and_spec": {
            "type": "STRING",
            "description": "Solar module brand, wattage, and count if listed, else 'Not specified'.",
        },
        "is_dcr_mentioned": {
            "type": "BOOLEAN",
            "description": "True only if DCR or Domestic Content Requirement is explicitly written.",
        },
        "is_almm_mentioned": {
            "type": "BOOLEAN",
            "description": "True only if ALMM is explicitly written.",
        },
        "inverter_or_pump_spec": {
            "type": "STRING",
            "description": "Inverter or solar pump brand/rating if listed, else 'Not specified'.",
        },
        "earthing_and_spd_included": {
            "type": "BOOLEAN",
            "description": "True if AC/DC earthing or surge protection (SPD) is listed in BoM.",
        },
        "unreadable_or_missing_notes": {
            "type": "STRING",
            "description": "Brief note on any key item missing, ambiguous, or blurry in the document.",
        },
    },
    "required": [
        "quoted_total_inr",
        "amount_basis",
        "system_size_value",
        "system_size_unit",
        "panel_brand_and_spec",
        "is_dcr_mentioned",
        "is_almm_mentioned",
        "inverter_or_pump_spec",
        "earthing_and_spd_included",
        "unreadable_or_missing_notes",
    ],
}

_DEVANAGARI_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")


def get_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return ""


@st.cache_resource(show_spinner=False)
def _get_genai_client(api_key_hash: str, _api_key: str):
    """Pool a single google-genai Client per API key hash instead of recreating per request."""
    _ = api_key_hash
    key = _api_key or get_api_key()
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY.")
    from google import genai  # type: ignore

    return genai.Client(api_key=key)


@st.cache_data(show_spinner=False, ttl=1800, max_entries=8)
def _cached_list_models(api_key_hash: str, _api_key: str) -> list[str]:
    key = _api_key or get_api_key()
    if not key:
        return list(DEFAULT_MODELS)
    try:
        client = _get_genai_client(api_key_hash, key)
        available: list[str] = []
        for m in client.models.list():
            n = getattr(m, "name", "") or ""
            short = n.split("/")[-1]
            low = short.lower()
            if "gemini" not in low:
                continue
            if any(bad in low for bad in _BLOCKED_SUBSTRINGS):
                continue
            if short not in available:
                available.append(short)

        prioritized = [m for m in DEFAULT_MODELS if m in available]
        extras = [m for m in available if m not in prioritized and "flash" in m.lower()]
        combined = prioritized + extras
        return combined[:4] if combined else list(DEFAULT_MODELS)
    except Exception:
        return list(DEFAULT_MODELS)


def list_models(api_key: str) -> list[str]:
    if not api_key:
        return list(DEFAULT_MODELS)
    key_digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    return _cached_list_models(key_digest, api_key)


def prepare_image(uploaded_file) -> dict[str, Any] | None:
    """Convert Streamlit UploadedFile into mime_type, bytes, and sha256 digest."""
    if uploaded_file is None:
        return None
    raw = uploaded_file.getvalue()
    if not raw:
        return None
    mime = getattr(uploaded_file, "type", None) or "image/jpeg"
    digest = hashlib.sha256(raw).hexdigest()[:24]
    return {"mime_type": mime, "data": raw, "sha256": digest}


def _order_models(api_key: str, choice: str, has_image: bool) -> list[str]:
    available = list_models(api_key)
    is_auto = (not choice) or (choice == AUTO) or choice.strip().lower().startswith("auto")
    if not is_auto:
        candidates = [choice] + [m for m in available if m != choice]
    else:
        candidates = available

    if has_image:
        non_lite = [m for m in candidates if "lite" not in m.lower()]
        lite = [m for m in candidates if "lite" in m.lower()]
        candidates = non_lite + lite
    return candidates[:3]


def _extract_usage_metrics(
    resp: Any,
    model_name: str,
    latency: float,
    fallback_in_text: str,
    fallback_out_text: str,
    has_image: bool = False,
) -> dict[str, Any]:
    """Read actual token counts from Gemini API usage_metadata (no heuristic baseline)."""
    usage = getattr(resp, "usage_metadata", None)
    in_tok = getattr(usage, "prompt_token_count", None) if usage is not None else None
    out_tok = getattr(usage, "candidates_token_count", None) if usage is not None else None
    thoughts_tok = getattr(usage, "thoughts_token_count", None) if usage is not None else None
    tot_tok = getattr(usage, "total_token_count", None) if usage is not None else None

    if in_tok is not None and out_tok is not None:
        in_val = int(in_tok)
        out_val = int(out_tok)
        thoughts_val = int(thoughts_tok or 0)
        tot_val = int(tot_tok) if tot_tok is not None else (in_val + out_val + thoughts_val)
        return {
            "model": model_name,
            "latency": latency,
            "api_latency": latency,
            "in_tok": in_val,
            "out_tok": out_val,
            "thoughts_tok": thoughts_val,
            "tot_tok": tot_val,
            "telemetry_source": "gemini_api",
            "cached": False,
        }

    est_in = max(1, len(fallback_in_text) // 4) + (258 if has_image else 0)
    est_out = max(1, len(fallback_out_text) // 4)
    return {
        "model": model_name,
        "latency": latency,
        "api_latency": latency,
        "in_tok": est_in,
        "out_tok": est_out,
        "thoughts_tok": 0,
        "tot_tok": est_in + est_out,
        "telemetry_source": "estimated",
        "cached": False,
    }


def _is_fatal_auth_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(tok in msg for tok in ("api_key_invalid", "invalid api key", "permission_denied", "403", "401"))


def _invoke_single_model(
    api_key: str,
    api_key_hash: str,
    model_name: str,
    sys_prompt: str,
    user_prompt: str,
    image_part: dict[str, Any] | None,
    max_tokens: int,
) -> tuple[str, Any]:
    effective_tokens = max(max_tokens, 2048)
    try:
        from google.genai import types  # type: ignore

        client = _get_genai_client(api_key_hash, api_key)
        contents: list[Any] = []
        if image_part:
            contents.append(
                types.Part.from_bytes(
                    data=image_part["data"],
                    mime_type=image_part["mime_type"],
                )
            )
        contents.append(user_prompt)

        cfg = types.GenerateContentConfig(
            system_instruction=sys_prompt,
            max_output_tokens=effective_tokens,
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=cfg,
        )
        text = getattr(resp, "text", None)
        if text and text.strip():
            return text.strip(), resp
        raise RuntimeError("Empty response from Gemini model.")
    except ImportError:
        import google.generativeai as genai_legacy  # type: ignore

        genai_legacy.configure(api_key=api_key)
        model = genai_legacy.GenerativeModel(
            model_name=model_name,
            system_instruction=sys_prompt,
        )
        parts: list[Any] = []
        if image_part:
            parts.append({"mime_type": image_part["mime_type"], "data": image_part["data"]})
        parts.append(user_prompt)
        resp = model.generate_content(
            parts,
            generation_config={"max_output_tokens": effective_tokens},
        )
        text = getattr(resp, "text", None)
        if text and text.strip():
            return text.strip(), resp
        raise RuntimeError("Empty response from Gemini legacy SDK.")


@st.cache_data(show_spinner=False, ttl=1800, max_entries=24)
def _cached_llm_call(
    api_key_hash: str,
    model_choice: str,
    sys_prompt: str,
    user_prompt: str,
    image_sha256: str,
    image_mime: str | None,
    _image_bytes: bytes | None,
    max_tokens: int,
    _call_state: dict[str, bool] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Cache keyed on image SHA-256 (not raw bytes) with bounded max_entries."""
    _ = image_sha256
    if _call_state is not None:
        _call_state["live"] = True

    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY.")

    img_part = {"mime_type": image_mime or "image/jpeg", "data": _image_bytes} if _image_bytes else None
    models = _order_models(api_key, model_choice, has_image=img_part is not None)

    last_err: Exception | None = None
    t0 = time.perf_counter()
    for m_name in models:
        try:
            out_text, resp = _invoke_single_model(
                api_key, api_key_hash, m_name, sys_prompt, user_prompt, img_part, max_tokens
            )
            latency = round(time.perf_counter() - t0, 2)
            metrics = _extract_usage_metrics(
                resp=resp,
                model_name=m_name,
                latency=latency,
                fallback_in_text=sys_prompt + user_prompt,
                fallback_out_text=out_text,
                has_image=img_part is not None,
            )
            return out_text, metrics
        except Exception as exc:
            print(f"GEMINI_ERROR ({m_name}): {repr(exc)}", flush=True)
            last_err = exc
            if _is_fatal_auth_error(exc):
                break

    raise RuntimeError(f"All Gemini attempts failed: {last_err}")


def run_llm(
    api_key: str,
    model_choice: str,
    sys_prompt: str,
    user_prompt: str,
    image_part: dict[str, Any] | None = None,
    max_tokens: int = 450,
    stream: bool = False,
    render_inline: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    _ = stream
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    key_digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    img_bytes = image_part["data"] if image_part else None
    img_mime = image_part["mime_type"] if image_part else None
    img_sha = (
        image_part.get("sha256") or hashlib.sha256(img_bytes).hexdigest()[:24]
        if img_bytes
        else ""
    )

    call_state = {"live": False}
    t0 = time.perf_counter()
    text, raw_metrics = _cached_llm_call(
        key_digest,
        model_choice,
        sys_prompt,
        user_prompt,
        img_sha,
        img_mime,
        img_bytes,
        max_tokens,
        _call_state=call_state,
    )
    wall = time.perf_counter() - t0

    metrics = dict(raw_metrics)
    if call_state["live"]:
        metrics["cached"] = False
        metrics["latency"] = round(wall, 2)
    else:
        metrics["cached"] = True
        metrics["latency"] = round(wall, 3)

    if render_inline and text:
        st.markdown(text)
    return text, metrics


def extract_numeric_multiset(text: str) -> Counter[str]:
    """Extract canonical numeric tokens (ASCII & Devanagari, comma-insensitive) for integrity checks."""
    cleaned = text.translate(_DEVANAGARI_TO_ASCII)
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", cleaned)
    tokens: list[str] = []
    for raw in re.findall(r"\d+(?:\.\d+)?", cleaned):
        if "." in raw:
            raw = raw.rstrip("0").rstrip(".")
        tokens.append(raw)
    return Counter(tokens)


def verify_numbers_preserved(original_text: str, candidate_text: str) -> bool:
    """Return True only if every numeric figure in candidate_text matches original_text verbatim."""
    return extract_numeric_multiset(original_text) == extract_numeric_multiset(candidate_text)


@st.cache_data(show_spinner=False, ttl=1800, max_entries=24)
def _cached_polish_letter(
    api_key_hash: str,
    model_choice: str,
    draft_letter: str,
    lang: str,
) -> tuple[str, bool]:
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY.")

    target_lang = "Hindi (Devanagari)" if lang == "Hindi" else "English"
    sys_p = (
        f"You are an official Indian solar subsidy application editor. Polish the wording in {target_lang} "
        "so it reads formally and clearly for a DISCOM or state nodal agency. "
        "CRITICAL RULE: Preserve EVERY number, rupee figure, kW/HP capacity, date, and scheme name verbatim. "
        "Do NOT add, remove, round, or alter any numeric figure."
    )
    usr_p = f"Polish the wording of this application letter while keeping every figure unchanged:\n\n{draft_letter}"
    polished, _ = _cached_llm_call(
        api_key_hash,
        model_choice,
        sys_p,
        usr_p,
        "",
        None,
        None,
        900,
    )
    if not verify_numbers_preserved(draft_letter, polished):
        return draft_letter, False
    return polished, True


def polish_letter(api_key: str, model_choice: str, draft_letter: str, lang: str) -> tuple[str, bool]:
    """Polish letter wording and programmatically enforce exact numeric preservation."""
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing.")
    key_digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    return _cached_polish_letter(key_digest, model_choice, draft_letter, lang)


@st.cache_data(show_spinner=False, ttl=1800, max_entries=16)
def _cached_extract_quote(
    api_key_hash: str,
    model_choice: str,
    image_sha256: str,
    image_mime: str,
    _image_bytes: bytes,
    _call_state: dict[str, bool] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    _ = image_sha256
    if _call_state is not None:
        _call_state["live"] = True

    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY.")

    models = _order_models(api_key, model_choice, has_image=True)
    sys_p = (
        "You extract structured data from Indian solar rooftop or PM-KUSUM pump quotations. "
        "Extract ONLY facts explicitly visible in the image. Never guess or invent prices or certifications. "
        "When both a gross/total project cost before subsidy and a net amount payable after subsidy appear, "
        "extract the gross/total pre-subsidy cost as quoted_total_inr and set amount_basis to 'gross_or_total_quote'."
    )
    usr_p = (
        "Extract all solar quotation fields from this document, prioritizing the total pre-subsidy "
        "material/installation price before subsidy deductions."
    )

    last_err: Exception | None = None
    t0 = time.perf_counter()
    for m_name in models:
        try:
            from google.genai import types  # type: ignore

            client = _get_genai_client(api_key_hash, api_key)
            resp = client.models.generate_content(
                model=m_name,
                contents=[
                    types.Part.from_bytes(data=_image_bytes, mime_type=image_mime),
                    usr_p,
                ],
                config=types.GenerateContentConfig(
                    system_instruction=sys_p,
                    response_mime_type="application/json",
                    response_schema=QUOTE_SCHEMA,
                    max_output_tokens=2048,
                ),
            )
            raw_json = getattr(resp, "text", "") or ""
            parsed = json.loads(raw_json)
            latency = round(time.perf_counter() - t0, 2)
            metrics = _extract_usage_metrics(
                resp=resp,
                model_name=m_name,
                latency=latency,
                fallback_in_text=sys_p + usr_p,
                fallback_out_text=raw_json,
                has_image=True,
            )
            return parsed, metrics
        except Exception as exc:
            print(f"GEMINI_OCR_ERROR ({m_name}): {repr(exc)}", flush=True)
            last_err = exc
            if _is_fatal_auth_error(exc):
                break

    raise RuntimeError(f"Structured quote extraction failed: {last_err}")


def extract_quote_fields(
    api_key: str,
    model_choice: str,
    image_part: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """LLM reads quote photo into strict JSON schema; raises on error so failures aren't cached."""
    if not api_key or not image_part:
        raise RuntimeError("API key and quote image are required.")
    key_digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    img_bytes = image_part["data"]
    img_sha = image_part.get("sha256") or hashlib.sha256(img_bytes).hexdigest()[:24]

    call_state = {"live": False}
    t0 = time.perf_counter()
    parsed, raw_metrics = _cached_extract_quote(
        key_digest,
        model_choice,
        img_sha,
        image_part["mime_type"],
        img_bytes,
        _call_state=call_state,
    )
    wall = time.perf_counter() - t0

    metrics = dict(raw_metrics)
    if call_state["live"]:
        metrics["cached"] = False
        metrics["latency"] = round(wall, 2)
    else:
        metrics["cached"] = True
        metrics["latency"] = round(wall, 3)

    return parsed, metrics
