"""Measure documentation access, without a model. Run as scripts.research.agent_ablation."""

from __future__ import annotations

import argparse
import asyncio
import json
import posixpath
import re
import subprocess
from collections.abc import Callable
from hashlib import sha256
from importlib import import_module
from time import perf_counter_ns

from scripts.render_agent_docs import LINK, ROOT, load_index, section
from tools.documentation_mcp.corpus import digest, load, make_lock
from tools.documentation_mcp.server import DocumentationService, schemas

CREATE = ".agents/skills/create-agnara-service/SKILL.md"
EXTEND = ".agents/skills/extend-agnara-capability/SKILL.md"
GUIDE = "docs/AGENT_GUIDE.md"
ROUTERS = (
    "llms.txt",
    "AGENTS.md",
    "docs/AGENT_SELECTION.md",
    GUIDE,
    "examples/README.md",
    CREATE,
    EXTEND,
)
EXAMPLES = (
    "minimal_capability",
    "http_service",
    "mcp_tools",
    "http_mcp",
    "dependencies",
    "confirmation",
    "invocation_telemetry",
    "schema_contracts",
)
TARGETS = frozenset(f"examples/{name}.py" for name in EXAMPLES)
COMMON = (
    "Capabilities",
    "Contracts / schemas",
    "Policies and authorization",
    "Invocation",
    "Error model",
    "Security model",
    "Lifecycle",
    "Testing",
    "Limitations",
    "Public API references",
)
TASKS = {
    "direct": (CREATE, "minimal_capability", ()),
    "shared": (CREATE, "http_mcp", ("HTTP", "MCP")),
    "policy-di": (EXTEND, "dependencies", ("Dependency injection",)),
}

type Measure = Callable[[str], dict[str, int]]


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def reach(sources: dict[str, str]) -> dict:
    """Count distinct exact example links in one hop. No link traversal or file reads."""
    edges = {
        name: TARGETS.intersection(
            posixpath.normpath(posixpath.join(posixpath.dirname(name), match[2].split("#")[0]))
            for match in LINK.finditer(contents)
        )
        for name, contents in sources.items()
    }
    all_hits = set().union(*edges.values())
    return {
        "total": len(all_hits),
        "per_source": {
            name: {
                "hits": sorted(hits),
                "lost_without": sorted(
                    hits.difference(*(v for k, v in edges.items() if k != name))
                ),
            }
            for name, hits in edges.items()
        },
    }


def packets(guide: str, name: str) -> dict[str, str]:
    """Vary only the amount of guide text after the task and version have been selected."""
    skill, example, extras = TASKS[name]
    headings = (*COMMON, *extras)
    short = "\n\n".join(f"## {h}\n\n{section(guide, h)}" for h in headings)
    preamble = guide.split("\n## ", 1)[0]
    outer = [read("llms.txt"), read(skill), read(f"examples/{example}.py")]
    return {
        "whole": "\n\n".join([*outer, guide]),
        "sections": "\n\n".join([*outer, preamble, short]),
    }


def select(candidates: list[dict], query: str) -> str | None:
    """Toy lexical selector. Abstain on ambiguity and never invoke a selected capability."""
    words = set(re.findall(r"\w+", query.casefold()))
    matches = []
    for item in candidates:
        text = item["id"] + " " + (item.get("description") or "")
        if words and words.issubset(re.findall(r"\w+", text.casefold())):
            matches.append(item["id"])
    return matches[0] if len(matches) == 1 else None


async def discovery(measure: Measure) -> dict:
    from examples.introspection import bounded_demonstration

    views = (await bounded_demonstration())["documents"]
    probes = {
        "health": "catalog.health",
        "lookup": "catalog.lookup",
        "read item": "catalog.lookup",
        "catalog item": "catalog.lookup",
        "check status": "catalog.health",
        "refresh": None,
        "delete": None,
        "catalog": None,
    }
    results = {}
    for view in ("identity_only", "reader"):
        items = views[view]["applications"][0]["capabilities"]
        results[view] = {
            "size": measure(json.dumps(views[view], separators=(",", ":"))),
            "predictions": {query: select(items, query) for query in probes},
        }
    return {"expected": probes, "views": results}


async def probe_docs(measure: Measure, timing: bool) -> dict:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    # A self-created lock describes local inputs only. It cannot attest an accepted snapshot.
    lock = make_lock(ROOT, head)
    corpus = load(ROOT, lock, digest(lock))
    service = DocumentationService(corpus)
    requests = {
        "get_version": {},
        "search_docs": {"query": "HTTP MCP", "topic": "multi-transport"},
        "read_doc": {"document_id": "learning", "length": 1000},
        "get_example": {"example_id": "minimal-example"},
        "get_api_reference": {"module": "agnara", "name": "Agnara"},
    }
    results = {}
    for name, args in requests.items():
        payload = {"version": corpus.version, **args}
        response = await service.call(name, payload)
        if response.is_error:
            raise ValueError(f"failed probe: {name}")
        serialized = response.model_dump_json(by_alias=True, exclude_none=True)
        result = {
            "input_schema": measure(json.dumps(schemas(corpus)[name], separators=(",", ":"))),
            "serialized_result": measure(serialized),
        }
        if timing:
            samples = []
            for _ in range(31):
                start = perf_counter_ns()
                await service.call(name, payload)
                samples.append(perf_counter_ns() - start)
            result["median_ns"] = sorted(samples)[15]
        results[name] = result
    return {"head": head, "snapshot": digest(lock), "tools": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--packet", choices=TASKS, help="print the experimental reading selection, as data"
    )
    parser.add_argument(
        "--discovery", action="store_true", help="run the local introspection example and selector"
    )
    parser.add_argument(
        "--tokens", action="store_true", help="optional tiktoken, may fetch vocabulary"
    )
    parser.add_argument(
        "--timing", action="store_true", help="also report local warm service timings"
    )
    args = parser.parse_args()
    if args.packet:
        print(packets(read(GUIDE), args.packet)["sections"])
        return
    encoding = import_module("tiktoken").get_encoding("o200k_base") if args.tokens else None

    def measure(text: str) -> dict[str, int]:
        values = {"bytes": len(text.encode())}
        if encoding is not None:
            values["o200k_base"] = len(encoding.encode_ordinary(text))
        return values

    index = load_index()
    sources = {name: read(name) for name in ROUTERS}
    resources = {
        *ROUTERS,
        "CLAUDE.md",
        "AGENT_OPERATING_MODEL.md",
        "MULTI_AGENT_PROTOCOL.md",
        ".agent/schema.json",
        "README.md",
        "llms-full.txt",
        "docs/index.json",
        "index.html",
        "docs/CLI_SPEC.md",
        "docs/SCAFFOLDING.md",
        "benchmarks/agent_discovery/result.schema.json",
        *(doc["path"] for doc in index["documents"]),
    }
    prompts = json.loads(read("benchmarks/agent_discovery/prompts.json"))
    data = {
        "guide_version": index["version"],
        "prompt_version": prompts["target_version"],
        "prompts": {
            p["id"]: {**measure(p["text"]), "sha256": sha256(p["text"].encode()).hexdigest()}
            for p in prompts["prompts"]
        },
        "resources": {name: measure(read(name)) for name in sorted(resources)},
        "routing": reach(sources),
        "skills": reach({name: sources[name] for name in (CREATE, EXTEND)}),
        "packets": {
            task: {k: measure(v) for k, v in packets(sources[GUIDE], task).items()}
            for task in TASKS
        },
        "documentation_mcp": asyncio.run(probe_docs(measure, args.timing)),
    }
    if args.discovery:
        data["discovery"] = asyncio.run(discovery(measure))
    print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
