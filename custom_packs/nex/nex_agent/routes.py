"""HTTP routes for the nexAgent node (pack-local, served by SpaghUI).

Legacy Prompt routes remain under ``/api/nex_agent/...`` for backward
compatibility.  Scoped routes under ``/api/nex_agent/<atelier>/...`` isolate
session and turn state per atelier.
"""
from __future__ import annotations

from node_extensions import Routes, web

from . import prompts
from .ateliers import get_atelier
from .providers import ProviderConfigError, ProviderUnavailableError
from .runtime import AgentRuntime, default_runtime

ROUTES = Routes()

_ERRORS = (ValueError, OSError, RuntimeError, ProviderConfigError, ProviderUnavailableError)
_ATELIER_IDS = ("prompt", "code")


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


def _request_atelier(value: object = None) -> str:
    return get_atelier(value).id


@ROUTES.get("/api/nex_agent/providers")
async def agent_providers(request):
    try:
        return web.json_response(get_runtime().providers_payload())
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/sessions")
async def agent_sessions(request):
    try:
        atelier = _request_atelier(request.query.get("atelier"))
        return web.json_response({"sessions": get_runtime().list_sessions(atelier)})
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/session")
async def agent_session(request):
    session_id = request.query.get("id", "")
    try:
        atelier = _request_atelier(request.query.get("atelier"))
        return web.json_response(get_runtime().get_session(session_id, atelier))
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
            atelier=_request_atelier(data.get("atelier")),
        )
        return web.json_response(record)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/session/reset")
async def agent_session_reset(request):
    try:
        data = await _body(request)
        atelier = _request_atelier(data.get("atelier"))
        return web.json_response(get_runtime().reset_session(str(data.get("session_id") or ""), atelier))
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/session/delete")
async def agent_session_delete(request):
    try:
        data = await _body(request)
        atelier = _request_atelier(data.get("atelier"))
        deleted = get_runtime().delete_session(str(data.get("session_id") or ""), atelier)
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
            atelier=_request_atelier(data.get("atelier")),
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
        atelier = _request_atelier(request.query.get("atelier"))
        return web.json_response(get_runtime().turn_state(turn_id, atelier))
    except _ERRORS as exc:
        return _error(str(exc), 404)


@ROUTES.post("/api/nex_agent/stop")
async def agent_stop(request):
    try:
        data = await _body(request)
        result = get_runtime().stop_turn(
            turn_id=data.get("turn_id") or None,
            session_id=data.get("session_id") or None,
            atelier=_request_atelier(data.get("atelier")),
        )
        return web.json_response(result)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/compact")
async def agent_compact(request):
    try:
        data = await _body(request)
        atelier = _request_atelier(data.get("atelier"))
        return web.json_response(get_runtime().compact_session(
            str(data.get("session_id") or ""),
            atelier,
            str(data.get("instructions") or ""),
        ))
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.post("/api/nex_agent/approval")
async def agent_approval(request):
    try:
        data = await _body(request)
        turn_id = str(data.get("turn_id") or "")
        runtime = get_runtime()
        runtime.turn_state(turn_id, "prompt")
        result = runtime.approve_turn(
            turn_id,
            str(data.get("approval_id") or ""),
            str(data.get("decision") or ""),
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


def _register_atelier_routes(atelier_id: str) -> None:
    """Register scoped session/turn routes for one atelier."""

    base = f"/api/nex_agent/{atelier_id}"

    @ROUTES.get(f"{base}/sessions")
    async def scoped_sessions(request, _atelier=atelier_id):
        try:
            return web.json_response({"sessions": get_runtime().list_sessions(_atelier)})
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.get(f"{base}/session")
    async def scoped_session(request, _atelier=atelier_id):
        session_id = request.query.get("id", "")
        try:
            return web.json_response(get_runtime().get_session(session_id, _atelier))
        except _ERRORS as exc:
            return _error(str(exc), 404)

    @ROUTES.post(f"{base}/session/new")
    async def scoped_session_new(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            record = get_runtime().new_session(
                provider=str(data.get("provider") or ""),
                model=str(data.get("model") or ""),
                thinking=str(data.get("thinking") or ""),
                prompt_profile=str(data.get("prompt_profile") or "text"),
                atelier=_atelier,
            )
            return web.json_response(record)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/reset")
    async def scoped_session_reset(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            return web.json_response(get_runtime().reset_session(str(data.get("session_id") or ""), _atelier))
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/delete")
    async def scoped_session_delete(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            deleted = get_runtime().delete_session(str(data.get("session_id") or ""), _atelier)
            return web.json_response({"deleted": deleted})
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/hitl")
    async def scoped_session_hitl(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            if not isinstance(data.get("auto_approve_owned"), bool):
                raise ValueError("auto_approve_owned must be a boolean.")
            return web.json_response(get_runtime().set_auto_approve_owned(
                str(data.get("session_id") or ""),
                data["auto_approve_owned"],
                atelier=_atelier,
            ))
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/chat")
    async def scoped_chat(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            result = get_runtime().start_turn(
                data.get("session_id") or None,
                data.get("message"),
                atelier=_atelier,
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

    @ROUTES.get(f"{base}/poll")
    async def scoped_poll(request, _atelier=atelier_id):
        turn_id = request.query.get("turn_id", "")
        try:
            return web.json_response(get_runtime().turn_state(turn_id, _atelier))
        except _ERRORS as exc:
            return _error(str(exc), 404)

    @ROUTES.post(f"{base}/stop")
    async def scoped_stop(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            result = get_runtime().stop_turn(
                turn_id=data.get("turn_id") or None,
                session_id=data.get("session_id") or None,
                atelier=_atelier,
            )
            return web.json_response(result)
        except _ERRORS as exc:
            return _error(str(exc))

    if atelier_id == "code":
        @ROUTES.get(f"{base}/sandbox/files")
        async def scoped_sandbox_files(request, _atelier=atelier_id):
            try:
                return web.json_response({"files": get_runtime().sandbox_listing()})
            except _ERRORS as exc:
                return _error(str(exc))

        @ROUTES.get(f"{base}/sandbox/file")
        async def scoped_sandbox_file(request, _atelier=atelier_id):
            try:
                return web.json_response(get_runtime().sandbox_read(request.query.get("path", "")))
            except _ERRORS as exc:
                return _error(str(exc), 404)

        @ROUTES.get(f"{base}/projects")
        async def scoped_projects(request, _atelier=atelier_id):
            try:
                return web.json_response({"projects": get_runtime().list_sandbox_projects()})
            except _ERRORS as exc:
                return _error(str(exc))

        @ROUTES.get(f"{base}/projects/tree")
        async def scoped_project_tree(request, _atelier=atelier_id):
            try:
                return web.json_response(get_runtime().sandbox_project_tree(
                    request.query.get("project", ""), request.query.get("path", "")))
            except _ERRORS as exc:
                return _error(str(exc))

        @ROUTES.get(f"{base}/projects/file")
        async def scoped_project_file(request, _atelier=atelier_id):
            try:
                return web.json_response(get_runtime().sandbox_project_read(
                    request.query.get("project", ""), request.query.get("path", "")))
            except _ERRORS as exc:
                return _error(str(exc), 404)

        @ROUTES.post(f"{base}/validate")
        async def scoped_validate(request, _atelier=atelier_id):
            try:
                data = await _body(request)
                result = get_runtime().validate_sandbox(data.get("path"))
                return web.json_response({"ok": result.startswith("OK:"), "result": result})
            except _ERRORS as exc:
                return _error(str(exc))

    @ROUTES.post(f"{base}/session/resources/pin")
    async def scoped_resource_pin(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            pinned = data.get("pinned", True)
            if not isinstance(pinned, bool):
                raise ValueError("pinned must be a boolean.")
            record = get_runtime().set_resource_pin(
                str(data.get("session_id") or ""),
                ref_id=str(data.get("ref_id") or "") or None,
                resource=data.get("resource") if isinstance(data.get("resource"), dict) else None,
                pinned=pinned, atelier=_atelier,
            )
            return web.json_response(record)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/resources/restore")
    async def scoped_resource_restore(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            result = get_runtime().restore_resource(
                str(data.get("session_id") or ""),
                ref_id=str(data.get("ref_id") or "") or None,
                resource=data.get("resource") if isinstance(data.get("resource"), dict) else None,
                atelier=_atelier,
            )
            return web.json_response(result)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/compact")
    async def scoped_compact(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            return web.json_response(get_runtime().compact_session(
                str(data.get("session_id") or ""),
                _atelier,
                str(data.get("instructions") or ""),
            ))
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/approval")
    async def scoped_approval(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            turn_id = str(data.get("turn_id") or "")
            runtime = get_runtime()
            turn = runtime.turn_state(turn_id, _atelier)
            pending = turn.get("pending_approval") or {}
            if pending.get("atelier") not in (None, _atelier):
                raise ValueError("Approval belongs to another atelier.")
            result = runtime.approve_turn(
                turn_id,
                str(data.get("approval_id") or ""),
                str(data.get("decision") or ""),
            )
            return web.json_response(result)
        except _ERRORS as exc:
            return _error(str(exc))


for _atelier_id in _ATELIER_IDS:
    _register_atelier_routes(_atelier_id)
