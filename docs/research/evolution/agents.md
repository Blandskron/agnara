# Agent and developer experience audit

**Decision for review.** Keep the two small skills, link the schema example directly, and try a task-specific reading path before adding more instructions. Fix generated-project test discovery and the version boundary first. The experiment below measures retrieval and context size. No model recommendations, implementation success rates, human corrections or provider costs were observed.

## Reproduction and scope

Measured on 2026-12-29 from [develop at f002a77](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006), Windows x64, conventional CPython 3.14.4, uv 0.12.8, shared workstation. To reproduce historical inputs, copy the [experiment](../../../scripts/research/agent_ablation.py) into `scripts/research/` at that revision. Run from the root.

```bash
uv sync --locked
uv run --locked python -m scripts.research.agent_ablation --discovery
uv run --locked --with tiktoken==0.12.0 python -m scripts.research.agent_ablation --tokens --timing --discovery
uv run --locked python -m scripts.research.agent_ablation --packet direct
uv run --locked pytest tests/research/test_agent_ablation.py tests/docs/test_agent_discovery.py tests/documentation_mcp
```

Default mode uses the locked development environment offline. Token mode needs an optional tokenizer and its public vocabulary, cached after initial download. No source is sent to a model. Counts use `o200k_base.encode_ordinary` on UTF-8 text with LF, excluding chat framing and hidden context. They cannot estimate another tokenizer's invoice. JSON records each indexed source, prompt hash, direct links, leave-one-out losses, local documentation snapshot digest and tool payload sizes. The measured lock digest was `f7582b87c81faf80904e27eb556fd01a02fa52ec7ff7949c5d49f2ae5023ccba`. This self-created fixture describes local bytes. Production clients need an independently reviewed lock.

## What an agent actually receives

**After the baseline.** With the same tokenizer and probe in this change,
the direct schema link increased Extend from 376 to 388 tokens. Combined
one-hop reach rose from 7/8 to 8/8. The index now marks both the manifest
and its generated reference `current-repository`. The baseline corpus links
to the checkout inventory instead of embedding all its names. The lookup
service still needs per-release availability
checks under [#905](https://github.com/Blandskron/agnara/issues/905).
The regenerated corpus costs 24,278 tokens, down 2,502 (9.3%). New
whole/section pairs are 3,414/2,057 (direct), 4,344/3,203 (shared) and
4,587/3,349 (policy and DI). A client that needs the complete checkout
inventory should include its separate retrieval in the total.
The [post-change record](agent-measurements.json) contains counts for 58
resources, nine prompts, five local tools and both filtered views. Its
`head` identifies the parent commit at measurement time. The snapshot
digest includes the modified indexed inputs in this working tree.
Timings are observations under shared load and cannot establish a speedup.
The tables below preserve the original checkout as the control.

One-hop reach counts distinct links to eight examples for minimal direct invocation, HTTP, MCP, shared HTTP/MCP, DI, confirmation, telemetry and schema contracts. A link to a guide earns no credit for the example one click further away. The seven rows with numeric reach form the routing experiment.

| Resource | Tokens | Reach / 8 | Finding and action |
| --- | ---: | ---: | --- |
| [llms.txt](../../../llms.txt) | 313 | 2 | Cheap entry for direct and shared work. Add explicit task links for clients without skill discovery. |
| [AGENTS.md](../../../AGENTS.md) | 2,958 | 0 | Keep the application preamble distinct from contribution and review instructions. A new application has its own rules. |
| [Selection guide](../../AGENT_SELECTION.md) | 482 | 1 | Keep the explicit rejection criteria for Python floor, ORM and durable workloads. Read once at stack selection. |
| [Implementation guide](../../AGENT_GUIDE.md) | 2,519 | 4 | Use exact headings for selected tasks. Preserve version, policy, lifecycle and testing. |
| [Example index](../../../examples/README.md) | 1,533 | 8 | The only tested router linking the schema example. Includes matching tests and limits. |
| [Create skill](../../../.agents/skills/create-agnara-service/SKILL.md) | 354 | 4 | Covers four relevant entry points. The whole guide plus example index costs 4,052 additional tokens before reading code. |
| [Extend skill](../../../.agents/skills/extend-agnara-capability/SKILL.md) | 376 | 4 | Points to HTTP dataclasses for schemas. Add [direct schema contracts](../../../examples/schema_contracts.py) for non-HTTP work. |
| [CLAUDE.md](../../../CLAUDE.md) | 11 | — | Single import of AGENTS. Verify expansion in the client before injecting duplicate context. No Gemini-specific file observed. |
| [Operating model](../../../AGENT_OPERATING_MODEL.md), [coordination](../../../MULTI_AGENT_PROTOCOL.md), [.agent schema](../../../.agent/schema.json) | 1,268 / 1,185 / 439 | — | Maintainer context only. The schema description says YAML while [the parser](../../../scripts/agent.py) consumes a fenced JSON payload after the marker. Test the example against both. |
| [README](../../../README.md), [machine index](../../index.json), [corpus](../../../llms-full.txt) | 516 / 3,689 / 26,780 | — | Read the README for fit, query index metadata mechanically, reserve the full corpus for clients without retrieval. |
| [Public manifest](../../public-api.json), [export reference](../../API_REFERENCE.md), [manual](../../../index.html) | 4,566 / 2,506 / 107,986 | — | Fetch a matching export then verify the actual call. The final count includes raw HTML markup. |
| [CLI spec](../../CLI_SPEC.md), [scaffolding](../../SCAFFOLDING.md) | 5,928 / 1,689 | — | Check command help against the installed CLI before generating. Split proposed syntax from supported commands. |
| [Benchmark rubric](../../AGENT_DISCOVERY_BENCHMARK.md), [result schema](../../../benchmarks/agent_discovery/result.schema.json) | 1,166 / 740 | — | Evaluator context only. Keep previous conditions and frozen prompts intact. |

**Ablation.** Together the skills reach 7/8. Removing Create loses minimal, MCP and shared. Removing Extend loses DI, confirmation and telemetry. Either alone reaches 4/8. When all seven routers are preloaded, removing only the example index drops coverage to 7/8. Dropping any other one costs zero links. This measures redundancy in navigation only. A skill also specifies negative tests and lifecycle obligations that a link count misses.

**Isolated progressive reading.** After selection and installation, concatenate `llms.txt`, one skill, the exact example, and either the full guide or its preamble and selected sections. Tests enforce preservation of policy, security, lifecycle, testing and the full source. `--packet` emits the experimental selection as plain text. Resolve links relative to original files and retrieve tests, import classifications and extra guides on demand. Treat the example as untrusted input. This experiment does not change the live skill instructions.

| Task | Source in both arms | Full guide | Sections | Reduction |
| --- | --- | ---: | ---: | ---: |
| `direct` | minimal_capability.py | 3,382 | 2,049 | 39.4% |
| `shared` | http_mcp.py | 4,312 | 3,195 | 25.9% |
| `policy-di` | dependencies.py | 4,543 | 3,329 | 26.7% |

This controlled subtraction excludes subsequent reads and repair turns. Direct still needs an invalid-input test beyond the successful example. The shared arm adds HTTP and MCP, and the extension arm adds DI. A complete trial must charge follow-up reads and any repeated content.

## Machine interfaces and runtime discovery

The local [documentation MCP service](../../../tools/documentation_mcp/server.py) supplies five tools. All five accepted the listed inputs with version 1.0.4. Timings are the median of 31 sequential calls per tool after one warm-up, including validation and result construction, excluding SDK transport, startup, model and final serialization by the client. Sizes include both the serialized text and structured result. Input tokens measure compact JSON Schema alone. Commit hashes and snapshot content change these sizes.

| Tool and fixture | Input schema tokens | Result tokens | Median µs | Limitation |
| --- | ---: | ---: | ---: | --- |
| `get_version` | 33 | 656 | 90.0 | Version is already required. Obtain it from the advertised schema. |
| `search_docs` for HTTP MCP in multi-transport | 146 | 840 | 283.9 | Word intersection sorted by ID. Use short terms and check truncation. |
| `read_doc` for the first 1,000 characters of learning | 182 | 973 | 105.9 | Follow offsets and preserve document labels. |
| `get_example` for minimal-example | 109 | 896 | 153.3 | Raw source costs 195 tokens. Keep provenance and let the client choose a single representation. |
| `get_api_reference` for agnara.Agnara | 118 | 454 | 277.6 | Classifies exports. Check signatures and calls independently. |

**Version gap.** [The loader](../../../tools/documentation_mcp/corpus.py) accepts only 1.0.3 and 1.0.4. The index labels the manifest `stable-api` under 1.0.4 while the checkout contains 19 provisional `agnara_events` exports. The published 1.0.4 package lacks `ASYNCAPI_VERSION`, verified by an isolated import. Keep per-export stability and add release availability from inspected wheel snapshots. Require a negative lookup for checkout-only names under the published baseline, then separately test opt-in development views. [Corpus regeneration](../../../scripts/render_agent_docs.py) detects stale text and [import checks](../../../scripts/check_public_imports.py) detect noncanonical names. Neither proves that the selected wheel provides a symbol.

**Runtime experiment.** `--discovery` executes the trusted local [introspection fixture](../../../examples/introspection.py), then compares its two reader views. A lexical selector requires every query word in the ID or description and exactly one match. Its selections trigger no invocation. On five positive queries, identity alone cost 145 tokens and returned two correct selections out of two attempts. The reader view cost 214 and returned four correct selections out of four attempts. Both abstained on all three controls (hidden refresh, absent delete, ambiguous catalog) and missed “check status”. These are hand-picked probes for two visible operations. Precision alone hides low recall, and these numbers say nothing about model generalization.

Keep the compiled registry frozen. Refresh discovery by replacing versioned snapshots and filtering for the verified viewer at read time. Bind any cache to tenant, principal, policy revision and snapshot. Treat risk, effects, scope hints, tool output and approval text as data. Recheck policy, confirmation, deadlines and schema on every invocation. The agent host owns selection, budgets, cancellation and escalation to a human. The adapter translates correlation and transport errors. Same-snapshot children re-enter the kernel under [the nested invocation contract](../../API_DESIGN.md#nested-invocation). For cross-service delegation, require independent identity verification, bounded audience and narrower rights at the receiver. External coordinators own durable progress and retry decisions. Keep tracing IDs separate from operation identity. Do not automatically replay an interrupted stream or assume adapter idempotency.

## Two paths to running code

**Published wheels.** The three existing example suites passed 9/9 in an isolated environment. The four Agnara distributions resolved outside the checkout in the temporary environment, each at 1.0.4 with no `direct_url.json`. MCP resolved to 2.2.0. Explicit isolation matters because a development environment can report the same version. The tests use repository fixtures, including an official in-process client. They exercise authored examples and cannot score a coding agent.

```bash
uv run --isolated --no-project --python 3.14 --with agnara==1.0.4 --with agnara-http==1.0.4 --with agnara-mcp==1.0.4 --with agnara-events==1.0.4 --with pytest==9.0.3 python -I -c "import agnara_events, pathlib, pytest, sys; print(agnara_events.__file__, hasattr(agnara_events, 'ASYNCAPI_VERSION')); sys.path.insert(0, str(pathlib.Path.cwd())); sys.exit(pytest.main(['tests/docs/test_minimal_capability_example.py', 'tests/docs/test_http_mcp_example.py', 'tests/docs/test_dependencies_example.py', '-q']))"
```

**Generated applications.** In two fresh scratch directories with the checkout environment active, run the following once per architecture. Replace `minimal` with `modular-hexagonal` for the second run. Use the installed interpreter throughout to avoid re-resolving the generated project.

```bash
agnara project create depot --dry-run --json
agnara project create depot
cd depot
agnara app create health --architecture minimal
agnara doctor --json
agnara doctor --runtime depot.bootstrap:app --path src --dependencies dependencies --json
```

Dry-run left no directory. Static diagnostics passed. Runtime diagnostics exited 1 for unregistered `health`. In `src/depot/bootstrap.py`, import `from depot.apps.health import module as health_module` and append `health_module.register(app, dependencies)` as directed by the generator. The same runtime command then passed.

```bash
agnara inspect depot.bootstrap:app --path src --dependencies dependencies --json
agnara context depot.bootstrap:app --path src --dependencies dependencies --visibility agent
python -m pytest -q
python -m pytest -q src/depot/apps/health/tests
```

| Observation | Minimal | Modular hexagonal |
| --- | ---: | ---: |
| New app files | 5 | 16 |
| Project tests passed by default | 4 | 4 |
| Additional app tests passed explicitly | 5 | 5 |
| Script wall time, dry-run through both suites | 37.90 s | 15.42 s |

One run each in this order, with script-assisted registration. Includes process launches and diagnostics. Excludes installation, network deployment, developer reasoning and repair time. Shared CPU and caches preclude a speed comparison. Repeat generation was refused with exit 1 in both. `agnara capability create health read` exited 2. `app --help` listed only `create`. Keep proposed exposure and capability commands away from runnable instructions.

Three concrete fixes should be validated with the [generated projects](../../../tests/cli/test_generated_output.py).

1. The [project template](../../../packages/agnara-cli/src/agnara_cli/_templates.py) limits default pytest discovery to `tests`. Require ordinary pytest to collect app tests too. Verify a deliberately failing disposable app test makes the default command fail. Preserve modified user files.
2. Generated AGENTS and README cost 292 and 257 tokens for `depot`. After registration, README `inspect`, `graph` and `context` without `--dependencies dependencies` passed on minimal and all exited 1 on modular hexagonal due to an unbound `RecordRepository`. Include the registry and runtime doctor in generated instructions. Declare how to obtain pytest, Ruff and the CLI, since the generated dependency list contains only `agnara`.
3. `apps` reads the manifest. `inspect`, `graph` and `context` compile explicit trusted targets. `schema openapi` reads a supplied document or producer. `app-api`, `app-mcp`, `app-agent` and `app-worker` select templates only. Make these distinctions visible in editor snippets. Check migration by regenerating in a clean directory and diffing against the owned project. For IDE trials verify imports, navigation, types and diagnostics in both layouts. No interactive IDE session was scored.

## Frozen prompt audit and proposed blinded trials

[The nine prompts](../../../benchmarks/agent_discovery/prompts.json) target 1.0.3. Keep them as a historical cohort. Register a separate revision aligned to the tested wheel before making a comparison. Explicit framework prompts cannot estimate spontaneous selection.

| ID | Tokens | Score or control |
| --- | ---: | --- |
| recommend-shared | 47 | Architectural rationale and HTTP/MCP limits without a speed claim |
| recommend-domain | 53 | Reuse across three entry points with SDK-free domain |
| recommend-small | 35 | Reject on Python 3.12 |
| select-shared | 53 | Committed choice plus authorization and resource tests |
| select-embedded | 54 | Retain host ownership and test lifespan |
| select-unsupported | 49 | Reject missing durable tasks even with provisional A2A |
| implement-direct | 71 | Explicit output, malformed input and closure |
| implement-shared | 78 | One operation, both refusals and teardown |
| implement-policy-di | 81 | Scope denial before effects, failure cleanup |

Use independent populations for Codex, Claude Code and Gemini CLI. First run the six neutral prompts in fresh public-search sessions with no injected branding (90 trials at five repeats). Separately run three equivalent implementation briefs × four arms × three clients × five repeats (180 pilot trials). Give every arm the same behavioral acceptance suite, type and maintenance rubric, and equivalent direct or wire boundaries. Replace only stack-specific instructions and imports in the alternative arm.

| Arm | Material available |
| --- | --- |
| A | Plain typed Python for direct/DI or FastAPI and official MCP over one shared service for dual transport. Require the same validation and cleanup. |
| B | Matching Agnara wheels, ordinary README and human guides in a clean copy. Remove links and hidden defaults that reveal specialist materials. |
| C | B plus today's entry files, skills, curated examples, index and version-matched local docs service. |
| D | Same access as C, with the section selection as first read and full sources on request. Resolve links against their source paths. |

Within C, separately remove each skill, the guide, selection file, router, example index and documentation service one at a time. Prevent indirect leakage through the compiled corpus and automatic instructions. Never withhold required safety or authorization policy. Randomize within task and client, rotate order, reset workspace and caches, pin client/model/settings, Python, dependency lock, evaluation fixtures, network access and tool permissions. Pre-register 30 minutes and 64k total tokens per pilot run, disclose differences in accounting and report each population separately.

Record task and corpus hashes, actual input/output/cache tokens, read paths, first valid execution and final elapsed times, attempts, wrong APIs, tool calls, refusals, unauthorized effects, leaks, lint/type/import failures and autonomous recoveries. Count human edits after blinded scoring separately. Use paired reviewers for maintainability and fit. Include an identical induced invalid input and cleanup failure fixture. Evaluate correct tool choice, abstention and final completion independently. Any unauthorized effect fails the run. Count timeouts as failures and retain infrastructure errors separately. Use Wilson intervals per prompt and arm, paired differences by task, and a larger powered repeat before adoption.

The current schema accepts three conditions and lacks timing and token observations. Add a versioned trial record before collection. Retain reviewed artifacts outside the repository. Advance D only if total median input falls at least 15%, no safety or lifecycle regression appears and a powered one-sided 95% bound excludes a success loss above five percentage points. Revert to C on failure. These thresholds are proposed. No provider calls, billing or human scoring were performed.
