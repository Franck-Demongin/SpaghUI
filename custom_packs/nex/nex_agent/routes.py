"""HTTP routes for the nexAgent node (pack-local, served by SpaghUI)."""
from __future__ import annotations

from node_extensions import Routes, web

from . import prompts
from .providers import ProviderConfigError, ProviderUnavailableError
from .runtime import AgentRuntime, default_runtime

ROUTES = Routes()

_ERRORS = (ValueError, OSError, RuntimeError, ProviderConfigError, ProviderUnavailableError)


def get_runtime() -> AgentRuntime:
    return default_runtime()


def _error(message: str, status: int = 400):
    return web.json_response({"error": message}, status=status)


async def _body(request) -> dict:
    try:
        data = await request.json()
    except (ValueError, UnicodeError):
        raise ValueError("Invalid JSON body.")
    if not isinstance(data, dict):
        raise ValueError("JSON object expected.")
    return data


@ROUTES.get("/api/nex_agent/providers")
async def agent_providers(request):
    try:
        return web.json_response(get_runtime().providers_payload())
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/sessions")
async def agent_sessions(request):
    try:
        return web.json_response({"sessions": get_runtime().list_sessions()})
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/session")
async def agent_session(request):
    session_id = request.query.get("id", "")
    try:
        return web.json_response(get_runtime().get_session(session_id))
    except _ERRORS as exc:
        return _error(str(exc), 404)


@ROUTES.post("/api/nex_agent/session/new")
async def agent_session_new(request):
    try:
        data = await _body(request)
        record = get_runtime().new_session(
            provider=str(data.get("provider") or ""),
            model=str(data.get("model") or ""),
            thinking=str(data.get("thinking") or ""),
            prompt_profile=str(data.get("prompt_profile") or "text"),
        )
        return web.json_response(record)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/session/reset")
async def agent_session_reset(request):
    try:
        data = await _body(request)
        return web.json_response(get_runtime().reset_session(str(data.get("session_id") or "")))
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/session/delete")
async def agent_session_delete(request):
    try:
        data = await _body(request)
        deleted = get_runtime().delete_session(str(data.get("session_id") or ""))
        return web.json_response({"deleted": deleted})
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/chat")
async def agent_chat(request):
    try:
        data = await _body(request)
        result = get_runtime().start_turn(
            data.get("session_id") or None,
            data.get("message"),
            provider=data.get("provider") or None,
            model=data.get("model") or None,
            thinking=data.get("thinking"),
            prompt_profile=data.get("prompt_profile") or None,
            source_prompt=data.get("source_prompt") if isinstance(data.get("source_prompt"), str) else "",
            instructions=data.get("instructions") if isinstance(data.get("instructions"), str) else "",
            attachments=data.get("attachments"),
        )
        return web.json_response(result)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/poll")
async def agent_poll(request):
    turn_id = request.query.get("turn_id", "")
    try:
        return web.json_response(get_runtime().turn_state(turn_id))
    except _ERRORS as exc:
        return _error(str(exc), 404)


@ROUTES.post("/api/nex_agent/stop")
async def agent_stop(request):
    try:
        data = await _body(request)
        result = get_runtime().stop_turn(
            turn_id=data.get("turn_id") or None,
            session_id=data.get("session_id") or None,
        )
        return web.json_response(result)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/release")
async def agent_release(request):
    try:
        data = await _body(request)
        provider = data.get("provider") or None
        all_resources = data.get("all") is True
        return web.json_response(get_runtime().release(provider, all=all_resources))
    except _ERRORS as exc:
        return _error(str(exc))


async def _finalize_request(request):
    """Finalize an arbitrary assistant answer (deterministic clean + schema validation)."""
    try:
        data = await _body(request)
        runtime = get_runtime()
        profile = str(data.get("prompt_profile") or "text")
        profile_info = prompts.get_profile(profile)
        session_id = str(data.get("session_id") or "")
        source_prompt = data.get("source_prompt") if isinstance(data.get("source_prompt"), str) else ""
        instructions = data.get("instructions") if isinstance(data.get("instructions"), str) else ""
        text = data.get("text")
        if text is None:
            text = runtime.last_assistant(session_id)
        first = prompts.finalize_prompt(profile, text)
        if first["ok"]:
            payload = {"ok": True, "prompt": first["prompt"], "repaired": False}
            if first.get("warnings"):
                payload["warnings"] = first["warnings"]
            return web.json_response(payload)
        first_errors = first.get("errors", "Validation failed.")
        if not profile_info.get("structured") or not session_id:
            return web.json_response({
                "ok": False, "errors": first_errors, "repaired": False,
            })
        try:
            repaired = runtime.repair_prompt(
                session_id, profile, text, first_errors,
                source_prompt=source_prompt, instructions=instructions,
            )
        except Exception as exc:
            return web.json_response({
                "ok": False, "errors": first_errors,
                "repair_error": str(exc), "repaired": False,
            })
        second = prompts.finalize_prompt(profile, repaired)
        if not second["ok"]:
            return web.json_response({
                "ok": False, "errors": second.get("errors", "Validation failed."),
                "first_errors": first_errors, "repaired": True,
            })
        payload = {
            "ok": True, "prompt": second["prompt"],
            "repaired": True, "first_errors": first_errors,
        }
        if second.get("warnings"):
            payload["warnings"] = second["warnings"]
        return web.json_response(payload)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/validate")
async def agent_validate(request):
    """Validate the selected/last answer; one LLM repair on strict failure only."""
    return await _finalize_request(request)


@ROUTES.post("/api/nex_agent/finalize")
async def agent_finalize(request):
    """Finalize an explicit assistant response (T04 per-message Valider/Utiliser)."""
    return await _finalize_request(request)
