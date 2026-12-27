"""nexAgent — minimal agentic assistant custom node (pack nex, local fork).

Chat multi-tour multi-providers, prompt profiles and strict validation live in
pack-local routes/UI; the node stores the validated prompt (`prompt` parameter,
written by the editor's Validate action) and exposes it as its single output so
workflow runs stay deterministic (no LLM call, no session dependency).
"""
from __future__ import annotations

from nodes import Node

from .runtime import release_local_resources

NODE_ID = "nex_agent"
EMPTY_PROMPT_MARKER = "NEX_AGENT_EMPTY_PROMPT"

try:
    from .prompts import profiles_payload as _profiles_payload
    PROFILES = tuple((item["id"], item["label"]) for item in _profiles_payload())
except Exception:
    PROFILES = (("text", "Text"), ("ideogram46_json", "Ideogram 4.6 JSON"), ("fibo2_vgl", "FIBO 2.0 / VGL"))


def _field(kind: str, label: str, default: str, **extra) -> dict:
    return {"kind": kind, "label": label, "default": default, **extra}


def process(params, *linked, node_context=None):
    """Return the validated prompt stored in the node (deterministic).

    An empty prompt is a hard failure when the node is evaluated by a run;
    the web panel watches failed runs carrying EMPTY_PROMPT_MARKER and opens
    the editor once (only when the prompt output is actually wired downstream).
    """
    prompt = params.get("prompt", "")
    if prompt is None:
        prompt = ""
    if not isinstance(prompt, str):
        raise ValueError("nexAgent prompt must be a string.")
    if not prompt.strip():
        raise ValueError(
            f"{EMPTY_PROMPT_MARKER}: prompt is empty — open nexAgent and click Valider before running the workflow."
        )
    if node_context is not None:
        node_context.save({"prompt": prompt[:500]})
    # The prompt is now consumed by the workflow: free local chat providers
    # (VMs/RAM) before downstream generation nodes run.
    release_local_resources()
    return {"prompt": prompt}


NODE = Node(
    "nexAgent", "◉", "nex", process,
    ports=(("source_prompt", "Prompt à améliorer"), ("instructions", "Instructions")),
    port_types={"source_prompt": "text", "instructions": "text"},
    accepted_port_types={"source_prompt": ("text", "number"), "instructions": ("text",)},
    optional_ports=frozenset({"source_prompt", "instructions"}),
    outputs=(("prompt", "Prompt"),),
    output_types={"prompt": "text"},
    fields={
        "prompt": _field("text", "Prompt", "", multiline=True, maximumLength=65536),
        "source_prompt": _field("text", "Prompt à améliorer", "", multiline=True, maximumLength=65536),
        "instructions": _field("text", "Instructions", "", multiline=True, maximumLength=65536),
        "session_id": _field("text", "Session", "", maximumLength=64),
        "provider": _field("text", "Provider", "", maximumLength=64),
        "model": _field("text", "Model", "", maximumLength=256),
        "thinking": _field("text", "Thinking", "", maximumLength=32),
        "prompt_profile": _field("select", "Prompt profile", "text",
                                 options=[list(item) for item in PROFILES]),
    },
    uses_node_context=True,
    description="Minimal agent chat node (pack nex): chat in the editor, then Validate to store "
                "the last assistant answer in the node's prompt (strict profile validation, "
                "Pydantic-style errors, one LLM reformat on failure). The single prompt output "
                "is what workflows use; an empty prompt fails the run explicitly. No LLM call or "
                "MCP injection at run. Configure providers in data/nex_agent/settings.toml.",
)
