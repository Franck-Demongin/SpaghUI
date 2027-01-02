"""ToolsHitlMixin for nexAgent AgentRuntime (PRD-041)."""
from __future__ import annotations

import copy
import inspect
import json
import math
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from ..providers import (
    ChatError,
    ChatMessage,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    default_settings_path,
    load_providers_config,
    resolve_local,
    thinking_to_dict,
)
from ..providers import resources as provider_resources
from .. import context as context_usage
from .. import context_projection
from .. import compaction as compaction_engine
from ..providers.context_window import build_context_capacity
from ..images import normalize_asset
from ..attachments import (
    attachment_context_text,
    attachment_factory,
    context_text_blocks,
)
from ..sessions import SessionStore, agent_root
from ..version import VERSION
from ..ateliers import DEFAULT_ATELIER, get_atelier, list_ateliers_payload, normalize_atelier
from ..tools import ToolError, ToolRegistry, build_filesystem_registry
from ..runtime_support import (
    MAX_MESSAGE_CHARS,
    SANDBOX_PROJECT_MARKER,
    _PROJECT_NAME,
    MAX_INPUT_CHARS,
    TURN_TTL_S,
    RELEASE_CANCEL_TIMEOUT_S,
    serialize_stats,
    context_call_record,
    validate_attachments,
    bounded_input,
)


class ToolsHitlMixin:
    def _tools_for(self, atelier_spec, record: dict[str, Any] | None = None) -> tuple[ToolRegistry, Any]:
        if not atelier_spec.tool_names:
            return ToolRegistry(), None
        filesystem_tools = {
            "list_directory", "read_text_file", "search_files",
            "write_text_file", "edit_text_file",
        }
        if any(name in filesystem_tools for name in atelier_spec.tool_names):
            base_registry, filesystem = build_filesystem_registry(
                self.project_root, write_deny_prefixes=atelier_spec.write_deny_prefixes,
            )
        else:
            base_registry, filesystem = ToolRegistry(project_root=self.project_root), None
        if "read_guide" in atelier_spec.tool_names:
            from .guides import build_guide_tool

            base_registry.register(build_guide_tool(
                self.project_root, self.sandbox_root(),
                list_projects=self.list_sandbox_projects,
                allowed_tools=atelier_spec.tool_names,
            ))
        if "validate_sandbox_node" in atelier_spec.tool_names:
            from .validation import build_validation_tool

            base_registry.register(build_validation_tool(self.project_root, self.sandbox_root()))
        if "read_resource" in atelier_spec.tool_names and record is not None:
            from .resources import build_resource_tool

            base_registry.register(build_resource_tool(self.project_root, record))
        if "poc_echo" in atelier_spec.tool_names:
            from .poc import build_poc_tool

            base_registry.register(build_poc_tool())
        requested_web = self._requested_web_capabilities(atelier_spec)
        if requested_web:
            from .web import build_web_tool_spec

            context, _error = self._web_tool_context()
            if context is not None:
                for capability in requested_web:
                    status = context.capability_status(capability)
                    if status["available"]:
                        base_registry.register(build_web_tool_spec(capability, context))
        allowed = [base_registry.get(name) for name in atelier_spec.tool_names]
        tools = [tool for tool in allowed if tool is not None]
        return ToolRegistry(tools, project_root=self.project_root), filesystem

    def approve_turn(self, turn_id: str, approval_id: str, decision: str) -> dict[str, Any]:
        if decision not in {"once", "session", "reject"}:
            raise ValueError("decision must be once, session or reject.")
        with self._lock:
            turn = self._turns.get(turn_id)
            if turn is None:
                raise ValueError("Turn not found.")
            if turn.get("status") != "awaiting_confirmation":
                raise ValueError("Turn is not awaiting confirmation.")
            pending = turn.get("pending_approval")
            if not isinstance(pending, dict) or pending.get("approval_id") != approval_id:
                raise ValueError("Unknown or stale approval request.")
            options = pending.get("options") or []
            if decision not in options:
                raise ValueError(f"Decision {decision!r} is not allowed for this request.")
            self._approval_choices[approval_id] = decision
            event = self._approvals.get(approval_id)
            if event is not None:
                event.set()
            return dict(turn)

    def set_auto_approve_owned(self, session_id: str, enabled: bool, *,
                               atelier: str = "code") -> dict[str, Any]:
        """Mechanically switch a session between strict and sandbox auto-approval."""
        atelier_id = normalize_atelier(atelier)
        atelier_spec = get_atelier(atelier_id)
        if not getattr(atelier_spec, "hitl", False):
            raise ValueError(f"Atelier {atelier_id!r} does not expose HITL controls.")
        if not isinstance(enabled, bool):
            raise ValueError("auto_approve_owned must be a boolean.")
        with self._lock:
            record = self.store.require(session_id, atelier_id)
            if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
                raise ValueError("Session belongs to another atelier.")
            record["auto_approve_owned"] = enabled
            mode = "auto_session" if enabled else "strict"
            event = {
                "kind": "approval_mode", "mode": mode,
                "auto_approve_owned": enabled, "atelier": atelier_id,
            }
            self.store.append_audit(record, dict(event))
            active_records = []
            for turn_id, active in list(self._turn_records.items()):
                turn = self._turns.get(turn_id)
                if not turn or active is record:
                    continue
                if (turn.get("session_id") == session_id
                        and turn.get("atelier", DEFAULT_ATELIER) == atelier_id):
                    active["auto_approve_owned"] = enabled
                    self.store.append_audit(active, dict(event))
                    active_records.append(active)
            self.store.save(record)
            return record

    # --- turns ---

    def _needs_approval(self, registry: ToolRegistry, tool: str) -> bool:
        return registry.mutating(tool)

    def _request_approval(self, turn: dict[str, Any], record: dict[str, Any], *,
                          tool: str, args: dict[str, Any], registry: ToolRegistry,
                          filesystem: Any, cancel: threading.Event) -> tuple[str, bool]:
        """Ask the UI for approval and wait. Returns (decision, stopped)."""
        pending_path = self._tool_target_path(args, filesystem)
        inside_sandbox = self._is_sandbox_path(pending_path)
        owned_paths = record.setdefault("owned_paths", [])
        path_key = str(pending_path) if pending_path is not None else ""
        owned = bool(inside_sandbox or (path_key and path_key in owned_paths))
        if bool(record.get("auto_approve_owned")) and inside_sandbox:
            self.store.append_audit(record, {
                "kind": "approval", "tool": tool, "path": path_key or str(args.get("path") or ""),
                "decision": "auto", "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
            })
            return "once", False
        options = ["once", "session", "reject"] if owned else ["once", "reject"]
        preview = filesystem.mutation_preview(tool, args) if filesystem is not None else {
            "path": str(args.get("path") or ""), "operation": "edit", "exists": False,
        }
        approval_id = "a_" + uuid.uuid4().hex[:16]
        event = threading.Event()
        pending = {
            "approval_id": approval_id,
            "tool": tool,
            "arguments": args,
            "path": preview.get("path", ""),
            "owned": owned,
            "options": options,
            "preview": preview,
            "session_id": record.get("id", ""),
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
            "created_at": time.time(),
        }
        with self._lock:
            self._approvals[approval_id] = event
            self._approval_choices.pop(approval_id, None)
            turn["pending_approval"] = pending
            turn["status"] = "awaiting_confirmation"
            turn["phase"] = "awaiting_confirmation"
            turn["updated_at"] = time.time()
        self.store.append_audit(record, {
            "kind": "tool_request", "tool": tool, "path": pending["path"],
            "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        choice: str | None = None
        stopped = False
        try:
            while True:
                if cancel.is_set():
                    stopped = True
                    break
                if event.wait(0.2):
                    choice = self._approval_choices.get(approval_id)
                    if choice:
                        break
        finally:
            with self._lock:
                turn["pending_approval"] = None
                self._approvals.pop(approval_id, None)
                self._approval_choices.pop(approval_id, None)
                if not stopped and choice is not None:
                    turn["status"] = "running"
                    turn["phase"] = "generating"
                    turn["updated_at"] = time.time()
        if stopped or choice is None:
            return "reject", True
        if choice == "session":
            record["auto_approve_owned"] = True
        if choice in {"once", "session"} and owned and path_key and path_key not in owned_paths:
            owned_paths.append(path_key)
        self.store.append_audit(record, {
            "kind": "approval", "tool": tool, "path": pending["path"],
            "decision": choice, "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        return choice, False

    def _tool_error_text(self, tool: str, reason: str, allowed: list[str]) -> str:
        low = str(reason).lower()
        lines = [f"Tool error: {reason}"]
        if "read blacklist" in low:
            hint = ("Choose another path; the read blacklist protects secrets, .git, .venv, "
                    "caches, model weights and sessions.")
            if tool == "read_guide":
                hint = "Use read_guide with a valid topic: architecture, node-api, web-panel, routes, policies, examples, environment."
            lines.append("Hint: " + hint)
            lines.append('Guide: read_guide("policies")')
        elif "not found in the file" in low or "occurs" in low and "old_text" in low:
            lines.append("Hint: Read the file first and copy an exact unique snippet, or set replace_all=true when appropriate.")
            lines.append('Guide: read_guide("examples")')
        elif "writes under custom_packs" in low:
            lines.append("Hint: Write sandbox projects under data/custom_nodes/nex_agent_sandbox/<project>/ instead; custom_packs/ is dev-only.")
            lines.append('Guide: read_guide("policies")')
        elif "is not allowed in this atelier" in low:
            lines.append("Hint: Allowed tools here: " + (", ".join(allowed) or "(none)"))
        elif "json arguments" in low or "arguments for" in low:
            lines.append("Hint: Provide a JSON object matching the tool schema (required fields and types).")
            lines.append('Guide: read_guide("environment")')
        elif "path is required" in low:
            lines.append("Hint: Provide a path relative to the SpaghUI root or inside data/custom_nodes/nex_agent_sandbox/.")
            lines.append('Guide: read_guide("architecture")')
        elif "not a directory" in low or "not a file" in low or "not found" in low:
            lines.append("Hint: Use list_directory or search_files to check the path first.")
        elif "must be" in low or "integer" in low or "invalid" in low:
            lines.append('Hint: Check the tool schema and arguments; see read_guide("environment") for context.')
        else:
            lines.append('Hint: Fix the reported issue and retry; use read_guide("architecture") or read_guide("examples") if unsure.')
        return "\n".join(lines)

    def _execute_tool_call(self, turn: dict[str, Any], record: dict[str, Any], *,
                           call: dict[str, Any], registry: ToolRegistry,
                           filesystem: Any, cancel: threading.Event) -> tuple[str, bool]:
        """Execute one provider tool call. Returns (result_text, stopped)."""
        function = call.get("function") if isinstance(call, dict) else None
        function = function if isinstance(function, dict) else {}
        name = str(function.get("name") or call.get("name") or "").strip()
        if not name:
            return "Tool error: missing tool name.", False
        raw_arguments = function.get("arguments", call.get("arguments", "{}"))
        if isinstance(raw_arguments, dict):
            args = raw_arguments
        else:
            text = str(raw_arguments or "{}").strip() or "{}"
            try:
                parsed = json.loads(text)
            except ValueError as exc:
                return self._tool_error_text(
                    name, f"invalid JSON arguments for {name}: {exc}", registry.names()
                ), False
            if not isinstance(parsed, dict):
                return self._tool_error_text(
                    name, f"arguments for {name} must be a JSON object.", registry.names()
                ), False
            args = parsed
        self.store.append_audit(record, {
            "kind": "tool_call", "tool": name, "path": str(args.get("path") or ""),
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        if registry.get(name) is None:
            return self._tool_error_text(
                name, f"tool {name!r} is not allowed in this atelier.", registry.names()
            ), False
        stopped = False
        decision = "once"
        if self._needs_approval(registry, name):
            decision, stopped = self._request_approval(
                turn, record, tool=name, args=args, registry=registry,
                filesystem=filesystem, cancel=cancel,
            )
            if stopped:
                return "Stopped by user.", True
            if decision == "reject":
                self.store.append_audit(record, {
                    "kind": "tool_result", "tool": name, "status": "rejected",
                    "atelier": turn.get("atelier", DEFAULT_ATELIER),
                })
                return "Rejected by user; no change was made.", False
        with self._lock:
            turn["phase"] = "tool"
            turn["current_tool"] = name
            turn["updated_at"] = time.time()
        try:
            window = None
            context_info = turn.get("context")
            if isinstance(context_info, dict) and isinstance(context_info.get("window"), int):
                window = context_info["window"]
            result = registry.execute(
                name, args, window=window, project_root=self.project_root
            )
            status = "error" if isinstance(result, str) and (
                result.startswith("Tool error:") or result.startswith("FAILED:")
            ) else "ok"
        except Exception as exc:
            result = self._tool_error_text(name, str(exc), registry.names())
            status = "error"
        self.store.append_audit(record, {
            "kind": "tool_result", "tool": name, "status": status,
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        return self._tool_message_result(result), False

    def _tool_message_result(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            return str(value)

    def _tool_target_path(self, args: dict[str, Any], filesystem: Any) -> Path | None:
        raw = args.get("path")
        if not isinstance(raw, str) or not raw.strip() or filesystem is None:
            return None
        from . import canonical_path

        try:
            return canonical_path(raw, self.project_root)
        except ToolError:
            return None
