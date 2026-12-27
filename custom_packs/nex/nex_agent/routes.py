"""HTTP routes for the nexAgent node (pack-local, served by SpaghUI)."""
from __future__ import annotations

from node_extensions import Routes, web

from . import bridge, prompts
from .providers import ProviderConfigError, ProviderUnavailableError
from .runtime import AgentRuntime, default_runtime

ROUTES = Routes()

_ERRORS = (ValueError, OSError, RuntimeError, ProviderConfigError, ProviderUnavailableError,
           bridge.BridgeError)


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
        return web.json_response(get_runtime().release(provider))
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/targets")
async def agent_targets(request):
    try:
        return web.json_response(bridge.editable_targets())
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/apply")
async def agent_apply(request):
    try:
        data = await _body(request)
        profile = str(data.get("prompt_profile") or "text")
        text = prompts.validate_prompt(profile, data.get("text"))
        result = bridge.apply_prompt(
            str(data.get("node_id") or ""),
            str(data.get("param") or ""),
            text,
        )
        result["prompt_profile"] = profile
        return web.json_response(result)
    except _ERRORS as exc:
        return _error(str(exc))
