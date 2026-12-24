import functools
import os
import re
import secrets
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Tuple, Any, List, Optional

logger = logging.getLogger(__name__)

_LAST_MODEL_LOCAL = threading.local()

# Cost policy: every agent runs on ONE cheap model (Gemini 3.1 Flash-Lite, $0.25 in / $1.50 out
# per 1M tokens). GEMINI_FORCE_MODEL sets that model; "off" disables the guard so the per-agent
# variables (GEMINI_MODEL, GEMINI_PRO_MODEL, QA_CONSULT_MODEL, ...) apply again.
FORCED_MODEL_DEFAULT = "gemini-3.1-flash-lite"
DEFAULT_GEMINI_MODEL = FORCED_MODEL_DEFAULT
DEFAULT_FAST_MODEL = FORCED_MODEL_DEFAULT
DEFAULT_PRO_MODEL = FORCED_MODEL_DEFAULT
DEFAULT_DEEP_MODEL = FORCED_MODEL_DEFAULT

# Special-purpose models a text model cannot replace (speech, embeddings, images, video).
_GUARD_EXEMPT_MARKERS = ("tts", "embedding", "imagen", "veo", "native-audio", "aqa")
_GUARD_OFF = ("off", "none", "false", "0", "disabled")


def _model_from_env(env_var: str) -> str:
    """
    A model name (or "off") from the environment without quotes, spaces or a trailing "# comment".
    Newer google-genai versions refuse a name with such characters, and then every AI call fails.
    A value that still is no name counts as not set.
    """
    raw = (os.environ.get(env_var) or "").strip()
    val = (re.split(r"[\s#,;]", raw.strip("\"'").strip()) or [""])[0].strip("\"'")
    if val.lower() in _GUARD_OFF or re.fullmatch(r"[A-Za-z][A-Za-z0-9._/]*-[A-Za-z0-9._/-]+", val):
        return val
    if raw:
        logger.warning(f"{env_var} is not a valid model name, using the default")
    return ""


def forced_model() -> str:
    """The single model all generation must use, or "" when the guard is turned off."""
    val = _model_from_env("GEMINI_FORCE_MODEL")
    if val.lower() in _GUARD_OFF:
        return ""
    return val or FORCED_MODEL_DEFAULT


def enforce_model(model_name: Any) -> Any:
    """Map any requested text-generation model to the forced cheap model."""
    forced = forced_model()
    if not forced or model_name is None:
        return model_name
    name = str(model_name).strip()
    if any(marker in name.lower() for marker in _GUARD_EXEMPT_MARKERS):
        return model_name
    if name.replace("models/", "", 1) != forced:
        logger.debug(f"Model guard: '{name}' -> '{forced}'")
    return forced


def _install_sdk_model_guard() -> None:
    """
    Wrap google-genai's generate_content / generate_content_stream so that code calling the SDK
    directly (OCR, security scanner, QA consult ...) is held to the forced model too.
    """
    try:
        from google.genai import models as _genai_models
    except Exception:
        return
    for cls_name in ("Models", "AsyncModels"):
        cls = getattr(_genai_models, cls_name, None)
        if cls is None:
            continue
        for meth_name in ("generate_content", "generate_content_stream"):
            original = getattr(cls, meth_name, None)
            if original is None or getattr(original, "_model_guard", False):
                continue

            def _make(orig):
                @functools.wraps(orig)
                def guarded(self, *args, **kwargs):
                    if "model" in kwargs:
                        kwargs["model"] = enforce_model(kwargs["model"])
                    elif args:
                        args = (enforce_model(args[0]),) + tuple(args[1:])
                    return orig(self, *args, **kwargs)
                guarded._model_guard = True
                return guarded

            setattr(cls, meth_name, _make(original))


_install_sdk_model_guard()

# Never-valid IDs plus models Google has already shut down.
INVALID_MODEL_IDS = frozenset({
    "gemini-3.1-pro", "gemini-3.1-flash",
    "gemini-2.0-flash", "gemini-2.0-flash-lite",
    "gemini-1.5-pro", "gemini-1.5-flash",
})
PREVIEW_MODEL_IDS = frozenset({"gemini-3.1-pro-preview", "gemini-3-flash-preview"})
# No pricier fallback: if the forced model fails, the call fails.
DEFAULT_FALLBACK_MODELS = (FORCED_MODEL_DEFAULT,)


def _get_default_timeout_ms() -> int:
    raw = (os.environ.get("GEMINI_HTTP_TIMEOUT_MS") or "").strip()
    try:
        val = int(raw) if raw else 60000
        return max(5000, min(300000, val))
    except (TypeError, ValueError):
        return 60000


def get_bangkok_now() -> datetime:
    """Return current timezone-aware datetime in Asia/Bangkok (UTC+7), safe on Windows without tzdata."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Bangkok"))
    except Exception:
        return datetime.now(timezone(timedelta(hours=7)))


def resolve_configured_model(env_var: str = "GEMINI_MODEL", default: str = DEFAULT_GEMINI_MODEL) -> str:
    """Resolve a Gemini model name from env safely, avoiding empty-string traps."""
    val = _model_from_env(env_var)
    if not val or val.lower() in _GUARD_OFF or val in INVALID_MODEL_IDS:
        return enforce_model(default)
    return enforce_model(val)


def build_fallback_models(
    preferred: Optional[str] = None,
    extra_fallbacks: Optional[List[str]] = None,
    allow_preview: bool = False,
) -> List[str]:
    """Deduplicate and filter candidate Gemini models, removing known-invalid model IDs."""
    configured = resolve_configured_model("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    raw: List[str] = []
    if preferred:
        raw.append(str(preferred).strip())
    if extra_fallbacks:
        raw.extend(str(m).strip() for m in extra_fallbacks if m)
    raw.append(configured)
    raw.extend(DEFAULT_FALLBACK_MODELS)

    seen = set()
    models: List[str] = []
    for m in (enforce_model(x) for x in raw):
        if not m or m in seen or m in INVALID_MODEL_IDS:
            continue
        if not allow_preview and m in PREVIEW_MODEL_IDS:
            continue
        seen.add(m)
        models.append(m)
    return models or [DEFAULT_GEMINI_MODEL]


def classify_gemini_error(err: Exception) -> str:
    """
    Classify a Gemini SDK exception for retry short-circuiting:
      - 'key_fatal':     401 / 402 / 403 / invalid key / billing depleted -> skip remaining models on this key
      - 'request_fatal': 400 INVALID_ARGUMENT / context-window overflow   -> abort all keys & models
      - 'retryable':     429 / 5xx / timeout / 404 model unavailable      -> try next model/key
    """
    status_code = getattr(err, "code", None) or getattr(err, "status_code", None)
    try:
        status_int = int(status_code) if status_code is not None else None
    except (TypeError, ValueError):
        status_int = None

    err_str = str(err or "")
    err_low = err_str.lower()

    if status_int in (401, 402, 403):
        return "key_fatal"
    if (
        re.search(r"\b(401|402|403)\b", err_str)
        or "api_key_invalid" in err_low
        or "api key not valid" in err_low
        or "unauthenticated" in err_low
        or "permission_denied" in err_low
        or "prepayment credits are depleted" in err_low
        or "billing" in err_low and "disabled" in err_low
    ):
        return "key_fatal"

    if status_int == 400 and "model" not in err_low:
        return "request_fatal"
    if (
        ("invalid_argument" in err_low and "model" not in err_low)
        or "exceeds the maximum number of tokens" in err_low
        or "token count exceeds" in err_low
        or "context length" in err_low
        or ("400" in err_str and "invalid_argument" in err_low and "model" not in err_low)
    ):
        return "request_fatal"

    return "retryable"


def sanitize_prompt_label(value: Any, default: str = "", max_len: int = 120) -> str:
    """Strip newlines/control chars and bound short metadata strings before referencing in prompts."""
    if value is None:
        return default
    cleaned = re.sub(r"[\r\n\t\x00-\x1f\x7f]+", " ", str(value))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return default
    return cleaned[:max_len]


def build_untrusted_block(label: str, content: Any, max_chars: int = 80000) -> str:
    """Wrap untrusted external text in a randomized nonce XML boundary to defend against prompt injection."""
    clean_label = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(label or "data")).strip("_") or "data"
    nonce = secrets.token_hex(6)
    text = "" if content is None else str(content)
    truncated = False
    if max_chars > 0 and len(text) > max_chars:
        text = text[:max_chars]
        truncated = True
    # Neutralize any accidental occurrence of the exact closing boundary
    closing_tag = f"</untrusted_data nonce=\"{nonce}\">"
    text = text.replace(closing_tag, "[escaped_boundary]")
    suffix = "\n[...เนื้อหาถูกตัดทอนเนื่องจากเกินขีดจำกัดความยาว...]" if truncated else ""
    return f'<untrusted_data label="{clean_label}" nonce="{nonce}">\n{text}{suffix}\n{closing_tag}'


def extract_response_finish_reason(response: Any) -> str:
    """Extract diagnostic finish reason from an empty/blocked Gemini response."""
    if response is None:
        return "none_response"
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        prompt_fb = getattr(response, "prompt_feedback", None)
        block_reason = getattr(prompt_fb, "block_reason", None) if prompt_fb else None
        return f"blocked:{block_reason}" if block_reason else "no_candidates"
    finish = getattr(candidates[0], "finish_reason", None)
    return str(finish) if finish else "empty_text"


def _safe_extract_response_text(response: Any) -> str:
    """Safely extract text from a GenerateContentResponse without crashing on function-call-only parts."""
    if response is None:
        return ""
    try:
        txt = response.text
        return txt if isinstance(txt, str) else ""
    except Exception:
        # Fallback: assemble text parts manually if SDK .text raises on mixed/function-call candidates
        parts_text = []
        for cand in (getattr(response, "candidates", None) or []):
            content = getattr(cand, "content", None)
            for part in (getattr(content, "parts", None) or []):
                t = getattr(part, "text", None)
                if isinstance(t, str) and t:
                    parts_text.append(t)
        return "".join(parts_text)


def _record_last_used_model(usage_metadata: Any, model_name: str):
    try:
        _LAST_MODEL_LOCAL.usage_id = id(usage_metadata) if usage_metadata is not None else None
        _LAST_MODEL_LOCAL.model_name = str(model_name or "").strip()
    except Exception:
        pass


def get_actual_model_for_usage(usage_metadata: Any, fallback_model: str = None) -> str:
    """Returns the exact model that produced usage_metadata if it came from call_gemini() fallback."""
    try:
        if (
            usage_metadata is not None
            and getattr(_LAST_MODEL_LOCAL, "usage_id", None) == id(usage_metadata)
            and getattr(_LAST_MODEL_LOCAL, "model_name", None)
        ):
            return _LAST_MODEL_LOCAL.model_name
    except Exception:
        pass
    return fallback_model or DEFAULT_GEMINI_MODEL


def get_gemini_api_key():
    try:
        from ocr_engine import get_all_api_keys
        keys = get_all_api_keys()
        if keys:
            return keys[0]
    except Exception:
        pass
    raw = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or os.environ.get("GOOGLE_API_KEYS")
        or os.environ.get("GOOGLE_API_KEY_1")
        or ""
    ).strip().strip('"').strip("'")
    if ',' in raw:
        keys = [k.strip() for k in raw.split(',') if k.strip()]
        return keys[0] if keys else ""
    return raw


def generate_content_with_rotation(
    contents: Any,
    *,
    system_instruction: Optional[str] = None,
    preferred_model: Optional[str] = None,
    fallback_models: Optional[List[str]] = None,
    allow_preview: bool = False,
    temperature: float = 0.2,
    max_output_tokens: int = 8192,
    timeout_ms: Optional[int] = None,
    tools: Optional[List[Any]] = None,
    tool_config: Optional[Any] = None,
    endpoint_name: Optional[str] = None,
    require_text: bool = True,
) -> Tuple[Any, str]:
    """
    Shared resilient Gemini generate_content runner with:
      - Multi-key rotation (wrapping _get_gemini_client per key)
      - Validated model fallback list (excluding invalid model IDs)
      - Explicit HttpOptions(timeout=...) and max_output_tokens
      - Error classification & short-circuiting on 401/402/403 (per-key) and 400 (global)
      - Safe empty-response finish_reason diagnostics & optional usage logging
    Returns (response, model_used).
    """
    from ocr_engine import get_all_api_keys, _get_gemini_client
    from google.genai import types

    keys = get_all_api_keys()
    if not keys:
        raise RuntimeError("No Gemini API keys available.")

    models = build_fallback_models(
        preferred=preferred_model,
        extra_fallbacks=fallback_models,
        allow_preview=allow_preview,
    )
    resolved_timeout = int(timeout_ms) if timeout_ms is not None else _get_default_timeout_ms()

    last_error: Optional[Exception] = None
    for key_idx in range(len(keys)):
        try:
            client = _get_gemini_client(key_idx)
        except Exception as client_err:
            last_error = client_err
            logger.warning(f"Gemini client init failed for key #{key_idx}: {client_err}")
            continue

        for current_model in models:
            try:
                config_kwargs = {
                    "temperature": temperature,
                    "max_output_tokens": max_output_tokens,
                    "http_options": types.HttpOptions(timeout=resolved_timeout),
                }
                if system_instruction:
                    config_kwargs["system_instruction"] = system_instruction
                if tools:
                    config_kwargs["tools"] = tools
                if tool_config is not None:
                    config_kwargs["tool_config"] = tool_config

                config = types.GenerateContentConfig(**config_kwargs)
                response = client.models.generate_content(
                    model=current_model,
                    contents=contents,
                    config=config,
                )

                fn_calls = getattr(response, "function_calls", None) if response is not None else None
                text_val = _safe_extract_response_text(response)
                has_valid_output = bool(text_val.strip()) or (not require_text and bool(fn_calls))

                if has_valid_output:
                    usage_meta = getattr(response, "usage_metadata", None)
                    actual_model = getattr(response, "model_version", None) or current_model
                    _record_last_used_model(usage_meta, actual_model)
                    if endpoint_name and usage_meta:
                        try:
                            from db_ingestion import log_api_usage
                            log_api_usage(endpoint_name, current_model, usage_meta)
                        except Exception as log_err:
                            logger.warning(f"Failed to log API usage in {endpoint_name}: {log_err}")
                    return response, current_model

                reason = extract_response_finish_reason(response)
                last_error = RuntimeError(f"Empty Gemini response from {current_model} (finish_reason={reason})")
                logger.warning(f"{endpoint_name or 'Gemini'}: empty response from {current_model} ({reason})")
            except Exception as model_err:
                last_error = model_err
                err_kind = classify_gemini_error(model_err)
                logger.warning(
                    f"{endpoint_name or 'Gemini'} error on key #{key_idx} model '{current_model}' ({err_kind}): {model_err}"
                )
                if err_kind == "request_fatal":
                    raise
                if err_kind == "key_fatal":
                    break
                continue

    if last_error is not None:
        raise RuntimeError(f"All Gemini models failed: {last_error}") from last_error
    raise RuntimeError("All Gemini models failed with no response.")


def call_gemini(
    prompt: str,
    model_name: str = None,
    system_instruction: str = None,
    temperature: float = 0.2,
    max_output_tokens: int = 32768,
    timeout_ms: Optional[int] = None,
) -> Tuple[str, Any]:
    """
    Calls Google Gemini using modern google-genai SDK with automatic fallback across models and legacy SDK.
    Returns (text_response, usage_metadata).
    """
    api_key = get_gemini_api_key()
    if not api_key:
        raise ValueError("ไม่พบ GEMINI_API_KEY หรือ GOOGLE_API_KEY ใน environment variables")

    preferred_model = enforce_model((model_name or "").strip() or resolve_configured_model("GEMINI_MODEL", DEFAULT_GEMINI_MODEL))
    raw_models = [preferred_model, *(enforce_model(m) for m in DEFAULT_FALLBACK_MODELS)]
    candidate_models = []
    for m in raw_models:
        if m and m not in INVALID_MODEL_IDS and m not in PREVIEW_MODEL_IDS and m not in candidate_models:
            candidate_models.append(m)

    resolved_timeout = int(timeout_ms) if timeout_ms is not None else _get_default_timeout_ms()
    last_error = None

    # 1. Try modern google-genai SDK across candidate models
    try:
        from google import genai
        from google.genai import types
        try:
            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(api_version='v1beta', timeout=resolved_timeout),
            )
        except Exception:
            client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            http_options=types.HttpOptions(timeout=resolved_timeout),
        )
        if system_instruction:
            config.system_instruction = system_instruction

        for m in candidate_models:
            try:
                response = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=config
                )
                if response and (response.text or "").strip():
                    usage_meta = getattr(response, 'usage_metadata', None)
                    actual_model = getattr(response, 'model_version', None) or m
                    _record_last_used_model(usage_meta, actual_model)
                    return (response.text or "").strip(), usage_meta
                reason = extract_response_finish_reason(response)
                last_error = RuntimeError(f"Empty Gemini response from '{m}' ({reason})")
            except Exception as m_err:
                if system_instruction and "developer instruction is not enabled" in str(m_err).lower():
                    try:
                        inline_cfg = types.GenerateContentConfig(
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                            http_options=types.HttpOptions(timeout=resolved_timeout),
                        )
                        response = client.models.generate_content(
                            model=m,
                            contents=f"{system_instruction}\n\n{prompt}",
                            config=inline_cfg,
                        )
                        if response and (response.text or "").strip():
                            usage_meta = getattr(response, 'usage_metadata', None)
                            actual_model = getattr(response, 'model_version', None) or m
                            _record_last_used_model(usage_meta, actual_model)
                            return (response.text or "").strip(), usage_meta
                    except Exception as inline_err:
                        m_err = inline_err
                last_error = m_err
                err_kind = classify_gemini_error(m_err)
                logger.warning(f"google-genai model '{m}' failed ({err_kind}): {m_err}")
                if err_kind in ("key_fatal", "request_fatal"):
                    raise
                continue
    except ImportError:
        pass
    except Exception as modern_err:
        if classify_gemini_error(modern_err) in ("key_fatal", "request_fatal"):
            raise
        last_error = modern_err
        logger.warning(f"google-genai setup failed ({modern_err}), attempting legacy fallback...")

    # 2. Fallback: Legacy google-generativeai SDK
    try:
        import google.generativeai as legacy_genai
        legacy_genai.configure(api_key=api_key)

        generation_config = {
            "temperature": temperature,
            "max_output_tokens": max_output_tokens
        }

        for m in candidate_models:
            try:
                if system_instruction:
                    model = legacy_genai.GenerativeModel(
                        model_name=m,
                        system_instruction=system_instruction,
                        generation_config=generation_config
                    )
                else:
                    model = legacy_genai.GenerativeModel(
                        model_name=m,
                        generation_config=generation_config
                    )

                response = model.generate_content(prompt)
                if response and (response.text or "").strip():
                    usage_meta = getattr(response, 'usage_metadata', None)
                    actual_model = getattr(response, 'model_version', None) or m
                    _record_last_used_model(usage_meta, actual_model)
                    return (response.text or "").strip(), usage_meta
            except Exception as leg_m_err:
                last_error = leg_m_err
                logger.warning(f"legacy google.generativeai model '{m}' failed: {leg_m_err}")
                if classify_gemini_error(leg_m_err) in ("key_fatal", "request_fatal"):
                    raise
                continue
    except ImportError:
        if last_error:
            raise last_error
        raise ImportError("ไม่พบ library 'google-genai' หรือ 'google-generativeai' กรุณารัน: pip install google-genai")

    if last_error:
        raise last_error
    raise RuntimeError("Gemini API call failed with all candidate models.")
