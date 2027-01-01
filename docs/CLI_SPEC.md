# CLI specification

`agnara-cli` creates projects and apps, reads compiled applications and
checks a project's metadata. It gives a "create project, create app" workflow
like Django's while generating architecture for modular systems, and it hides
none of the resulting code. [Scaffolding](SCAFFOLDING.md) explains the
generated layouts and the `agnara.toml` manifest.

Everything on this page is installed with 1.1.0 except the
[proposed commands](#proposed-commands). `agnara --help` and each subcommand's
`--help` are authoritative for the version you have.

| Command | Purpose |
| --- | --- |
| [`agnara project create`](#project-creation) | Generate a project. |
| [`agnara app create`](#app-creation) and its `app-api`, `app-mcp`, `app-agent` and `app-worker` shorthands | Generate a bounded context inside a project. |
| [`agnara apps`](#agnara-apps) | List the apps a manifest declares. |
| [`agnara inspect`](#agnara-inspect) | Show a compiled application's capabilities. |
| [`agnara graph`](#agnara-graph) | Show capabilities, dependencies and providers. |
| [`agnara context`](#agnara-context) | Write the visible capabilities as context for a model. |
| [`agnara schema openapi`](#agnara-schema-openapi) | Export the OpenAPI document a composition produced. |
| [`agnara doctor`](#agnara-doctor) | Check project metadata and, on request, a runtime composition. |

`python -m agnara_cli <command>` is equivalent to the console script.

## Shared behavior

- **Exit codes.** `0` means the command produced its answer, including
  "nothing is visible". `1` means the CLI refused or could not use its input:
  a conflict, an invalid name or manifest, an unusable target or a failed
  check. `2` means an invalid command line.
- **Streams.** Results go to stdout and diagnostics to stderr,
  without a traceback. Python stdout written by an imported target or schema
  producer is redirected to stderr. Output carries no ANSI decoration.
- **Automation.** No command prompts. `--json` emits a deterministic document
  where the command offers it, and reading commands carry an explicit format
  version.
- **Trust.** `inspect`, `graph`, `context`, `schema openapi` and
  `doctor --runtime` import the target, which executes the module that defines
  it. The other commands run no project code.

## Project creation

```bash
agnara project create commerce
agnara project create commerce --directory ../workspace
agnara project create commerce --dry-run
agnara project create commerce --json
agnara project create commerce --overwrite
```

```text
commerce/
├── AGENTS.md
├── README.md
├── agnara.toml
├── pyproject.toml
├── src/commerce/
│   ├── __init__.py
│   ├── bootstrap.py
│   ├── settings.py
│   └── apps/
│       └── __init__.py
└── tests/
    ├── __init__.py
    ├── test_architecture.py
    └── test_bootstrap.py
```

Generation has two phases: a plan built without touching the filesystem, then
a step that writes it. `--dry-run` renders the plan and creates nothing, not
even the project directory. `--json` emits the same plan.

A run with conflicts found during planning refuses before writing anything and
names every conflicting path. Generated files use exclusive creation unless
`--overwrite` is supplied. If a conflict appears while writing, files already
written may remain. Identical inputs produce byte-identical output with `\n`
line endings on every platform.

The name must be a single lower-case Python identifier: it becomes a package
directory, an import path and `[project] name` in the manifest.

`bootstrap.py` is the composition root and exposes `app` and `dependencies`,
so the reading commands work on a new project:

```bash
agnara inspect commerce.bootstrap:app --path src --dependencies dependencies
```

See ADR 0060.

## App creation

```bash
agnara app create payments
agnara app create payments --with http,mcp
agnara app create health --architecture minimal
agnara app create payments --project path/to/project --dry-run --json
```

The command generates the app and appends `[apps.<name>]` to `agnara.toml`,
preserving the comments and ordering already in that file. The manifest is
reported as an intended `UPDATE` and is written after the scaffold files. An
app that is already declared, an invalid or missing manifest and a file the
generator meant to create are all refused before anything is written.

The generated app is a working example that registers, compiles and passes its
tests. The command does **not** edit `bootstrap.py`: changing a user's
composition root would need its own decision. It prints the lines to add:

```python
from commerce.apps.payments import module as payments_module

payments_module.register(app, dependencies)
```

`--architecture` accepts `modular-hexagonal` and `minimal`, and defaults to
the project's `[defaults] architecture`. `vertical` is a reserved name without
a generator. A minimal app has no adapters package, so it refuses any exposure
requested through `--with` or a profile.
See ADR 0061 and [scaffolding](SCAFFOLDING.md).

### Profiles and shorthands

Profiles choose the initial exposures for a generated app. The CLI takes the
profile's exposures first, then appends new entries from `--with` in the order
given, skipping duplicates. For example, `--profile api --with http,mcp`
produces `["http", "mcp"]`. The manifest records only the resulting exposures.
The profile has no effect on the app's runtime type.

| Profile | Shorthand | Initial exposures |
| --- | --- | --- |
| `core` (default) | | none |
| `api` | `agnara app-api` | HTTP |
| `mcp` | `agnara app-mcp` | MCP |
| `agentic` | `agnara app-agent` | MCP and A2A |
| `worker` | `agnara app-worker` | Tasks and Events |
| `full` | | HTTP, MCP, A2A, Events and Tasks |

`agnara app-mcp tools` behaves exactly like
`agnara app create tools --profile mcp`. A shorthand must never create a
separate code path or framework type.

`agentic`, `worker` and `full` declare A2A, Events or Tasks, which
[`agnara doctor`](#agnara-doctor) does not know how to check yet, so a project
that uses them fails its report. Tasks has no runtime at all.

## agnara apps

```bash
agnara apps
agnara apps --project path/to/project --json
```

Reads `agnara.toml` from the given directory or its ancestors and lists each
app with its architecture and exposures. It imports nothing, so it reports the
composition a project *declares*. `--json` emits a versioned document with
POSIX paths on every platform. See ADR 0059.

## agnara inspect

```bash
agnara inspect billing.bootstrap:app
agnara inspect billing.bootstrap:app --dependencies registry --json
agnara inspect billing.bootstrap:app --visibility agent --as-scope billing:write
agnara inspect billing.bootstrap:app --path src --hide billing.reconcile
```

Shows capability metadata, policies and dependencies from the
[filtered introspection snapshot](#filtered-capability-discovery). Text and
JSON render one snapshot under one visibility decision. Neither derives
anything from OpenAPI, which would lose non-HTTP exposures and capability
semantics. Exposures are absent, because the CLI imports an application rather
than composing a server. See ADR 0047.

### Naming a target

The target is `module:attribute`, and the attribute may be a dotted path into
a container, a settings object or a factory result:

```bash
agnara inspect billing.bootstrap:container.app --dependencies container.registry
```

Each segment must be an identifier. A malformed target is rejected before any
import, and a missing segment is named in the error. The manifest does not
resolve a target. The target is compiled before it is read, which closes
registration and includes capabilities added to mounted apps before
compilation. `--path` entries stay available for deferred imports and the
previous search path is restored when the command exits. A `SystemExit` raised
by target code produces a diagnostic and exit 1, even when the target asked
for exit 0.

`--dependencies` names a `DIRegistry` in the same module. Without it the
application compiles against an empty registry, so a capability that declares
a dependency fails with the reason and a suggestion to pass the option.

### Choosing what is visible

`--visibility` publishes `full` (the default, for source the operator can
already read), `agent` (what a caller needs to choose and call a capability)
or `identity` (names only). `--as-scope` simulates a viewer holding those
scopes under the same rule a transport applies, and `--hide` removes named
capabilities. The text output names any withheld fields under the header, so a
partial view reads as one.

## agnara graph

```bash
agnara graph billing.bootstrap:app --dependencies registry
agnara graph billing.bootstrap:app --visibility agent --as-scope billing:write
```

Takes the same target and visibility arguments as `agnara inspect` and reads
the same snapshot. It draws each visible capability, its dependency
parameters, and the provider each resolves to with that provider's scope, kind
and requirements. When a relationship source is withheld the command names it
instead of drawing an empty tree. Providers that no visible capability reaches
are listed separately. See ADR 0048.

## agnara context

```bash
agnara context billing.bootstrap:app --visibility agent
agnara context billing.bootstrap:app --output CAPABILITIES.md
```

Renders the same filtered snapshot as Markdown for a model to read, with the
same target and visibility arguments. Every rendering states that seeing a
capability is not permission to invoke it. A withheld field is named under a
"This view is partial" line rather than printed as its default, because a
model told `risk: low` about a withheld risk is misled about what matters most.

`--output` refuses to replace a file without `--overwrite`. The result is not
`llms.txt`, canonical discovery or authorization, whatever filename is chosen.
See ADR 0051 and ADR 0053.

## agnara schema openapi

```bash
agnara schema openapi billing.bootstrap:served
agnara schema openapi billing.bootstrap:document --output openapi.json
agnara schema openapi billing.bootstrap:build --pretty
```

Exports the OpenAPI 3.2 document the composition produced. `agnara-cli` must
not import a sibling adapter, so it does not project one. That is also the
safer design, because a second projection could disagree with the one a server
serves.

The attribute may be the serialized bytes an HTTP surface would serve, the
mapping they came from, or a zero-argument callable returning either. Bytes
are emitted unchanged. A mapping is serialized with the arguments the HTTP
projection uses. Bytes must contain valid UTF-8 JSON. Non-JSON constants such
as `NaN`, duplicate member names and unpaired surrogates are rejected, and a
validation or serialization failure exits 1 before any document is written.

`--output` writes the file, prints nothing and refuses to replace an existing
file without `--overwrite`. `--pretty` indents for a reader and is no longer
byte-identical to the served document. See ADR 0050.

## agnara doctor

```bash
agnara doctor
agnara doctor --project path/to/project --json
agnara doctor --runtime commerce.bootstrap:app --path src --dependencies dependencies --json
```

**Static mode** imports no project or adapter code, writes nothing, installs
nothing and repairs nothing. It finds `agnara.toml` like `agnara apps`, uses
the same strict reader, verifies that declared app directories resolve inside
the project and checks the executing interpreter against Python >=3.14. It
compares the installed `agnara`, `agnara-cli` and declared HTTP and MCP adapter
versions with the installed kernel.

Declared A2A, Events and Tasks exposures always produce a failing
`exposure:<kind>` check. For A2A and Events the doctor lacks the adapter
metadata check, although both ship provisional runtimes. For Tasks there is no
runtime. Installing a distribution does not change the result.

**Runtime mode** needs an explicit trusted `--runtime` target, which it
imports and compiles with the resolver `agnara inspect` uses. The report adds
`runtime:target`, one `app:<name>:registration` check per declared app and an
`app:<name>:module` check that compares a registered app's descriptor module
with the manifest. Additional registered apps are allowed. An omitted
descriptor module or an absent app is listed as unchecked. Handlers, provider
instances and transports are never started. `--path` and `--dependencies`
require `--runtime`.

Every report names each performed check and lists the unchecked boundaries:
the project's free-form Python constraint, application imports, runtime
registration, dependency cycles, protocol configuration, architecture rules
and transitive dependencies. A passing report establishes only the checks it
lists. It does not establish that an application starts.

JSON has `format: agnara.doctor`, `format_version: 1`, `project`, `checks`,
`status` and `unchecked`. Each check has `id`, `status` and `message`. ADR 0096
proposes this boundary.

## Proposed commands

These forms are **not installed**. They are design notes, and the
[roadmap](../ROADMAP.md) decides whether and when one is built. Until then,
add capabilities and adapters in Python with the
[implementation guide](AGENT_GUIDE.md).

| Proposal | Intent | Constraint |
| --- | --- | --- |
| `agnara app expose payments http mcp` | Add adapter scaffolding and metadata to an existing app. | No change to domain or application code. |
| `agnara app unexpose payments mcp` | Remove an exposure. | Fail safely. Never delete user modifications silently. |
| `agnara capability create payments refund` | Add application code and tests for a capability. | No invented business logic. |
| `agnara expose payments.refund --http "POST /refunds"` | Expose one capability of an app. | Same composition rules as Python. |
| `agnara dev` | Serve the development composition. | Must add framework-specific value over an ASGI server command. |
| `agnara schema asyncapi` | Export the document `agnara-events` projects. | Export, never project a second time. |
| `agnara docs` | Open the configured documentation provider. | No second route or provider settings, and no silent production publication. |
| Third-party generators | Let external adapters register templates. | No arbitrary template code without a trust boundary. |

A command is justified only when it adds framework-specific value. Agnara
should not wrap every existing ecosystem command.

## Filtered capability discovery

Build a protocol-neutral snapshot from compiled capabilities and exposures,
then decide what each viewer may discover before serializing it. Discovery
visibility and invocation authorization are independent decisions.

### Run the example

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/introspection.py
```

The complete [example](../examples/introspection.py) uses the workspace packages,
including HTTP and MCP for exposure compilation. It starts no server, makes no
network calls and requires no credentials. Its output is:

```text
anonymous: ['catalog.health']; transports=['http']
reader: ['catalog.health', 'catalog.lookup']; transports=['http', 'mcp']
identity_only: ['catalog.health', 'catalog.lookup']; transports=withheld
disabled: []; transports=withheld
listed_without_authority: ['catalog.health', 'catalog.lookup', 'catalog.refresh']; transports=['http', 'mcp']
denied: forbidden
hidden: refreshed
allowed: Item A-1
discovery_effects: []
denied_effects: []
effects: ['resource.open', 'refresh', 'resource.close', 'resource.open', 'lookup:A-1', 'resource.close']
```

### Describe compiled truth

`health` has an HTTP exposure. `lookup` and `refresh` have MCP exposures;
`lookup` declares `catalog:read`. The composition root freezes capabilities,
compiles their plans and obtains neutral exposure records from the adapter
compilers. It supplies that one frozen exposure registry to `describe_app`:

```python
from agnara.exposure import compile_exposures
from agnara.introspection import describe_app, snapshot

asgi = http.compile(capabilities, dependencies=dependencies)
exposures = compile_exposures(capabilities, [asgi.exposures, mcp.compile_surface()])
source = snapshot([describe_app(app, plans, dependencies=dependencies, exposures=exposures)])
```

The application, plans, dependency registry and adapter builders are defined
explicitly in the example. This path derives exposures from the compiled
adapter artifacts. A handwritten mapping can become stale and remains only a
transitional interface.

`source` holds immutable descriptors: declared inputs, dependency types,
provider structure, policy type names and exposure metadata. It contains no
handler, resource instance or credential. Building it does not instantiate
`Ledger` or execute a capability. It is still an **unfiltered** model intended
for trusted composition, not a ready-to-serve publication.

### Filter each viewer before serialization

The application selects an explicit visibility rule and publication profile:

```python
from agnara.introspection import DiscoveryVisibility, Hiding, ScopeVisible, filter_snapshot

visibility = DiscoveryVisibility.agent_safe(Hiding({"catalog.refresh"}, ScopeVisible()))
published = filter_snapshot(source, visibility, principal)
document = published.json_data()
```

`Hiding` excludes `refresh` for every viewer. `ScopeVisible` requires the
viewer to hold all declared scopes, so anonymous discovery excludes `lookup`.
The reader fixture holds `catalog:read` and sees it. Each view is derived from
the original snapshot. In the current checkout, `filter_snapshot` raises
`IntrospectionError` if passed a filtered view. A second scope check would
otherwise evaluate a requirement that might already have been removed.
When called directly, `ScopeVisible` also refuses descriptors with withheld
scopes, even if the stored tuple is empty.

`agent_safe` publishes descriptions, effects, declared scopes, safety metadata,
inputs and exposure names. It suppresses dependency/provider structure, policy
names, type modules and exposure detail such as deployment surface names.

The anonymous view reports only `http`: transport availability is derived from
surviving exposures, so a hidden MCP capability leaves no MCP availability in
that view. `identity_only` publishes capability identity while suppressing
metadata and exposures. `NoCapabilityVisible` removes all capabilities and
also their containing application and project disclosure.

The `filtered` flag records that a decision was applied. It does not certify
that the decision is appropriate. `agent_safe` is a starting profile: review
every published description, schema, effect and exposure name yourself. A
secret deliberately placed in a publishable description or schema is not
automatically scrubbed. `unrestricted` is for trusted local inspection.

Serialize only the filtered model. Deleting entries from serialized JSON can
leave derived transports or other references behind. `json_data()` returns
detached containers; changing them does not mutate either the source or a
filtered view. Store any published response per viewer and publication policy;
this example implements no response cache.

### Reading snapshot version 2

The current checkout emits `agnara-introspection` version `"2"`. The Python
model, `agnara inspect --json` and HTTP discovery share one contract.
`withheld_fields` is a sorted list of the `DiscoveryField` values the policy
withheld, even when no capability is visible. It says nothing about which
values actually exist. A filtered view can publish all groups and have an
empty list. CLI text, generated context and Explorer name withheld groups.

Check the format and version before reading a document. Version 1, shipped
with 1.1.0, cannot distinguish a suppressed value from a default. Regenerate
restricted documents from the original application. Treat missing or
unverified safety data as unavailable and never infer permission to execute.

| Withheld group | Keys omitted from version 2 JSON |
| --- | --- |
| `safety` | `risk`, `confirmation` and `idempotency` together |
| `description`, `effects`, `scopes`, `inputs`, `dependencies`, `policies` | The corresponding capability key |
| `apps`, `providers` | The corresponding application key |
| `exposures` | Capability `exposures` and all derived `transports` keys |
| `exposure_detail` | Each exposure's `detail` |
| `type_modules` | The `module` of dependency and provider type references |

For example, an identity-only view of a critical operation contains
`{"id": "payments.refund"}` for that capability and lists `safety` among
the withheld groups. A published default carries the actual values
`"low"`, `"never"` and `"unknown"`. A type reference with no known module
publishes `"module": null` when the group is visible and omits the key
when the group is withheld.

In Python, the snapshot, application and capability descriptors share an
immutable `withheld_fields` tuple. Check membership before interpreting an
empty collection or a missing description. Withheld safety values are
`None`. The nested descriptors carry `module_withheld` or `detail_withheld`
so a detached reference or exposure retains that distinction.

### Keep authorization independent

The example also explicitly lists every capability for an anonymous fixture
using `AllCapabilitiesVisible`. That viewer still receives `forbidden` when
calling scoped `lookup`: the compiled execution plan re-evaluates scope policy
before dependency creation or handler effects.

Conversely, `refresh` stays registered and callable even though the ordinary
discovery rule hides it. Its unscoped demonstration plan succeeds. If an
operation needs protection, declare and enforce its authorization policy;
discovery hiding cannot provide it.

`Principal("demo-reader", scopes={"catalog:read"})` is a trusted local fixture.
In a deployment, the host authenticates callers and assigns verified scopes.
Caller input, a displayed scope label or a discovery document never grants
those scopes. The example implements no identity verification.

### Own execution and state

Each permitted invocation opens an invocation-owned provider and closes it
after the handler. Denial creates no dependency and produces no effect. The
application closes its direct-invocation `DIContainer` in `finally`, and an
overall timeout bounds the demonstration. Compiling the HTTP artifact here
does not start its lifespan or execute HTTP requests.

The [behavioral tests](../tests/docs/test_introspection_example.py) verify
viewer filtering, detached JSON, preservation of source descriptors, no
discovery/denial effects, provider cleanup, no surviving tasks and execution
from outside the checkout.

This tutorial exercises compiled exposure descriptions and direct execution.
It does not serve a discovery endpoint, OpenAPI document, Explorer UI or MCP
session. It adds no network, browser, authentication or thread-safety evidence.
The [HTTP guide](HTTP_COMPOSITION.md), [MCP guide](MCP_TOOLS.md) and
[maturity matrix](MATURITY.md) describe their separate supported boundaries.
