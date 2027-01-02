"""HTTP routes for the nexAgent node (pack-local, served by SpaghUI).

Session and turn routes are scoped under ``/api/nex_agent/<atelier>/...``:
each session belongs to exactly one atelier (its owner).  Global routes are
limited to provider inventory, local release and prompt validation.
"""
from __future__ import annotations

import asyncio

from node_extensions import Routes, web

from . import prompts
from .attachments import read_text_attachment
from .ateliers import list_ateliers_payload
from .providers import ProviderConfigError, ProviderUnavailableError
from .runtime import AgentRuntime, default_runtime

ROUTES = Routes()

_ERRORS = (ValueError, OSError, RuntimeError, ProviderConfigError, ProviderUnavailableError)
_ATELIER_IDS = tuple(item["id"] for item in list_ateliers_payload())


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


@ROUTES.get("/api/nex_agent/web_tools")
async def agent_web_tools(request):
    """Read-only status of web tool providers (no network probe, no secrets)."""
    try:
        runtime = get_runtime()
        payload = await asyncio.to_thread(runtime.web_tools_payload)
        return web.json_response(payload)
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/attachment")
async def agent_attachment(request):
    try:
        query = getattr(request, "query", None) or {}
        return web.json_response(read_text_attachment(str(query.get("store_key") or "")))
    except _ERRORS as exc:
        return _error(str(exc))


@ROUTES.get("/api/nex_agent/providers")
async def agent_providers(request):
    try:
        query = getattr(request, "query", None) or {}
        raw_refresh = query.get("refresh")
        refresh = str(raw_refresh or "").strip().lower() in {"1", "true", "yes", "on"}
        provider = query.get("provider") or None
        runtime = get_runtime()
        payload = await asyncio.to_thread(
            runtime.providers_payload, provider=provider, refresh=refresh,
        )
        return web.json_response(payload)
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
            query = getattr(request, "query", None) or {}
            raw_query = query.get("q") or ""
            raw_limit = query.get("limit")
            raw_offset = query.get("offset")
            limit = None
            offset = 0
            if raw_limit not in (None, ""):
                try:
                    limit = int(raw_limit)
                except (TypeError, ValueError):
                    raise ValueError("limit must be a positive integer.")
            if raw_offset not in (None, ""):
                try:
                    offset = int(raw_offset)
                except (TypeError, ValueError):
                    raise ValueError("offset must be a non-negative integer.")
            page = get_runtime().list_sessions_page(
                _atelier, query=str(raw_query), limit=limit, offset=offset,
            )
            return web.json_response(page)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.get(f"{base}/session")
    async def scoped_session(request, _atelier=atelier_id):
        session_id = request.query.get("id", "")
        try:
            return web.json_response(get_runtime().get_session(session_id, _atelier))
        except _ERRORS as exc:
            return _error(str(exc), 404)

    @ROUTES.post(f"{base}/session/config")
    async def scoped_session_config(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            record = get_runtime().update_session_config(
                str(data.get("session_id") or ""),
                atelier=_atelier,
                provider=data.get("provider") if "provider" in data else None,
                model=data.get("model") if "model" in data else None,
                thinking=data.get("thinking") if "thinking" in data else None,
                prompt_profile=data.get("prompt_profile") if "prompt_profile" in data else None,
            )
            return web.json_response(record)
        except _ERRORS as exc:
            return _error(str(exc))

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
                title=str(data.get("title") or ""),
            )
            return web.json_response(record)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/rename")
    async def scoped_session_rename(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            record = get_runtime().rename_session(
                str(data.get("session_id") or ""),
                data.get("title"),
                atelier=_atelier,
            )
            return web.json_response(record)
        except _ERRORS as exc:
            return _error(str(exc))

    @ROUTES.post(f"{base}/session/edit")
    async def scoped_session_edit(request, _atelier=atelier_id):
        try:
            data = await _body(request)
            extra = {"attachments": data.get("attachments")} if "attachments" in data else {}
            result = get_runtime().edit_user_message(
                str(data.get("session_id") or ""),
                str(data.get("entry_id") or ""),
                data.get("message"),
                atelier=_atelier,
                **extra,
            )
            return web.json_response(result)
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
