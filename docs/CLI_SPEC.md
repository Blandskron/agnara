# CLI Specification

## Goal

Agnara should provide a Django-like "create project / create app" experience while generating architecture suitable for modern modular systems.

The CLI should eliminate repetitive setup without hiding the resulting code.

## Invocation

Preferred installed command:

```bash
agnara <command>
```

Equivalent module invocation:

```bash
python -m agnara_cli <command>
```

`python agnara ...` is not the canonical form because `agnara` is a package/console command, not a local script.

## Project creation

```bash
agnara project create commerce
```

Short alias may be considered:

```bash
agnara new commerce
```

Default output:

```text
commerce/
├── pyproject.toml
├── agnara.toml
├── src/
│   └── commerce/
│       ├── __init__.py
│       ├── bootstrap.py
│       ├── settings.py
│       └── apps/
├── tests/
├── AGENTS.md
└── README.md
```

The generator must create only meaningful files.

#### Implemented form

```bash
agnara project create commerce
agnara project create commerce --directory ../workspace
agnara project create commerce --dry-run
agnara project create commerce --json
agnara project create commerce --overwrite
```

Generation is two phases: a plan built without touching the filesystem, then
an apply step that writes it. `--dry-run` renders the plan and creates
nothing, not even the project directory. `--json` emits the same plan, so a
preview cannot disagree with the result.

A run with conflicts found during planning refuses before writing anything
and names every conflicting path. Generated files use exclusive creation
unless `--overwrite` is supplied. If a conflict appears during application,
files already written may remain. App creation applies its manifest update
after writing the scaffold files. The command never prompts.
Identical inputs produce byte-identical
output, and generated files use `
` endings on every platform.

The project name must be a single lower-case Python identifier: it becomes a
package directory, an import path and `[project] name` in the manifest.

`bootstrap.py` is the composition root and exposes `app`, so the tooling reads
a freshly generated project:

```bash
agnara inspect commerce.bootstrap:app --path src --dependencies dependencies
```

See ADR 0060.

## App creation

Canonical:

```bash
agnara app create payments
```

Default architecture:

```text
modular-hexagonal
```

Examples:

```bash
agnara app create users
agnara app create catalog --with http
agnara app create tools --with mcp
agnara app create payments --with http,mcp,tasks
agnara app create agents --with mcp,a2a
```

#### Implemented form

```bash
agnara app create payments
agnara app create payments --project path/to/project
agnara app create payments --dry-run
agnara app create payments --json
```

Generates the modular-hexagonal layout below and appends `[apps.<name>]` to
`agnara.toml`, preserving the comments and ordering already in that file.
An already-declared app is refused, and so is an invalid or missing manifest,
before anything is written.

`--dry-run`, `--json`, `--overwrite` and the never-prompt guarantee are the
same code `agnara project create` uses. The manifest is reported as an
intended `UPDATE`, not a conflict; a file the generator meant to create and
found already there is still a conflict and is still refused.

The generated app is a working example: its capabilities register, compile and
invoke against the generated outbound adapter. The command does **not** edit
`bootstrap.py` — modifying a user's composition root needs its own decision —
so it prints the two lines to add:

```python
from commerce.apps.payments import module as payments_module

payments_module.register(app, dependencies)
```

See ADR 0061.

## Profiles

Profiles are scaffolding conveniences, NOT new runtime app types.

```bash
agnara app create catalog --profile api
agnara app create tools --profile mcp
agnara app create assistants --profile agentic
agnara app create jobs --profile worker
agnara app create platform --profile full
```

Proposed mappings:

| Profile | Initial exposures |
|---|---|
| `core` | none |
| `api` | HTTP |
| `mcp` | MCP |
| `agentic` | MCP + A2A |
| `worker` | Tasks + Events |
| `full` | HTTP + MCP + A2A + Events + Tasks |

Default profile: `core`.

Profiles can be combined/overridden with `--with`.

## Convenience aliases

For discoverability and speed, optional aliases may map to the canonical command:

```bash
agnara app-api catalog
agnara app-mcp tools
agnara app-agent assistants
agnara app-worker jobs
```

These MUST behave as aliases only.

For example:

```text
agnara app-mcp tools
```

is semantically equivalent to:

```text
agnara app create tools --profile mcp
```

The implementation must not create separate code paths or framework types for these aliases.

## Architecture options

Canonical:

```bash
agnara app create payments --architecture modular-hexagonal
```

Initial supported architectures:

### `modular-hexagonal`

Recommended default.

Provides explicit domain/application/adapter boundaries without forcing microservices.

### `minimal`

For very small capabilities, experiments and examples.

### `vertical`

Potential future profile for vertical-slice organization.

Do not add architecture templates casually. Each template becomes a maintained public contract.

## Add exposure to an existing app

```bash
agnara app expose payments http
agnara app expose payments mcp
agnara app expose payments a2a
agnara app expose payments tasks
agnara app expose payments events
```

Multiple:

```bash
agnara app expose payments http mcp
```

The command creates adapter scaffolding and updates project metadata without changing domain/application code.

## Remove exposure

Potential command:

```bash
agnara app unexpose payments mcp
```

Must fail safely if user code would be destroyed.

Generated code containing user modifications must never be silently deleted.

## Capability generation

```bash
agnara capability create payments refund
```

Possible options:

```bash
agnara capability create payments refund \
  --input RefundCommand \
  --output RefundReceipt \
  --risk high \
  --effects financial-write
```

The generator should create application-layer code and tests, not automatically invent business logic.

## Expose a capability

Potential advanced form:

```bash
agnara expose payments.refund --http "POST /refunds"
agnara expose payments.refund --mcp
agnara expose payments.refund --a2a
```

This is useful when an app has multiple capabilities and only some should be public on a transport.

## Introspection commands

```bash
agnara apps
agnara capabilities
agnara inspect payments
agnara graph
agnara context
agnara doctor
```

### `agnara apps`

Lists apps, architecture and exposures.

#### Implemented form

```bash
agnara apps
agnara apps --project path/to/project
agnara apps --json
```

Reads `agnara.toml`, searching the given directory and its ancestors, and
defaulting to the working directory. It imports nothing and runs no project
code, so it reports the composition a project *declares* rather than what a
compiled application registers. Use the explicit `agnara doctor --runtime`
mode to compare declared app names with a loaded composition.

`--json` emits a versioned, deterministically ordered document with POSIX
paths on every platform. A missing or invalid manifest is an operator error:
one line on stderr and a failing exit code, never a traceback. See ADR 0059.

### `agnara capabilities`

Lists capability IDs and owning apps.

### `agnara inspect`

Shows domain metadata, policies, dependencies and protocol exposures.

Text and `--json` modes consume the same filtered, protocol-neutral
introspection snapshot used by Agnara Explorer. Inspection must not infer its
model from OpenAPI because non-HTTP exposures and capability semantics would
be lost.

The target is compiled before inspection builds its plans. This closes
registration and includes capabilities added to mounted apps before
compilation, including declarations made after mounting.

The JSON representation requires an explicit format version, deterministic
ordering and no ANSI decoration. Offline inspection still applies a declared
publication/redaction policy; it is not permission to dump secrets, dependency
instances or private policy internals.

The CLI reserves stdout for its result. Python stdout from target imports
and schema producers is redirected to stderr during command execution.
Explicit `--path` entries remain available for deferred imports while
resolving the target, compiling it or calling an OpenAPI producer. The
CLI restores the previous search path when the command exits.

#### Implemented form

`agnara.toml` now exists (E0A.2, ADR 0059) but does not yet resolve a target:
naming a composed application from the manifest needs a convention for where
that application lives, which belongs with the generator that creates it
(E0A.1). Until then the application is named explicitly:

```bash
agnara inspect billing.bootstrap:app
agnara inspect billing.bootstrap:app --dependencies registry --json
agnara inspect billing.bootstrap:app --visibility agent --as-scope billing:write
agnara inspect billing.bootstrap:app --path src --hide billing.reconcile
```

Importing a target executes the module that defines it; a malformed target is
rejected before any import happens.

A `SystemExit` raised by target code during import, attribute access or
compilation produces a diagnostic and exit 1, even when the target requests
exit 0. Runtime doctor records the failure in its diagnostic report.

The attribute after `:` may be a dotted path, so an application that lives
inside a container, a settings object or a factory result is nameable without
rearranging the module to suit the CLI:

```bash
agnara inspect billing.bootstrap:container.app --dependencies container.registry
```

Each segment must be an identifier, and the whole path is validated before
anything is imported. When a segment is missing the error names which one, so
a wrong half of a dotted path does not read as a wrong whole.

`--dependencies` names a `DIRegistry` in the same module, and accepts the same
dotted paths. Without it the application compiles against an empty registry, so
a capability that declares a dependency fails with the reason rather than being
described as if it had none; because core cannot tell an unbound dependency
from an unsupported annotation, that failure also suggests `--dependencies`
when no registry was named.

`--visibility` chooses which fields are published: `full` (the default, for
local inspection of source the operator can already read), `agent` (what a
caller needs to choose and call a capability) or `identity` (names only).
`--as-scope` simulates a viewer holding those scopes, applying the same scope
rule a transport applies. `--hide` removes named capabilities. The text output
names any withheld fields under the header, so a partial view is legible as
one.

Exit codes: `0` when the command produced its answer, including "nothing is
visible"; `1` for a target or application the CLI could not use, reported as a
diagnostic on stderr rather than a traceback; `2` for an invalid command line.

Exposures are absent, because the CLI imports an application rather than
composing a server, so no adapter contributes them. See ADR 0047.

### `agnara graph`

Displays project/app/capability dependency relationships.

#### Implemented form

```bash
agnara graph billing.bootstrap:app --dependencies registry
agnara graph billing.bootstrap:app --visibility agent --as-scope billing:write
```

`agnara graph` takes the same target and visibility arguments as
`agnara inspect` and reads the same filtered snapshot, so the two cannot
disagree about what a viewer may see. It draws each visible capability, its
dependency parameters, and the provider each resolves to with that provider's
scope, kind and own requirements.

When the visibility decision withholds dependencies or providers, the command
names the withheld relationship source instead of drawing an empty tree.
Providers no visible capability reaches are listed separately, computed
transitively. See ADR 0048.

### `agnara context`

Renders the same filtered snapshot as Markdown for a model to read.

```bash
agnara context billing.bootstrap:app --visibility agent
agnara context billing.bootstrap:app --output CAPABILITIES.md
```

It takes the same target and visibility arguments as `agnara inspect`, so it
cannot describe a capability that command would hide from the same viewer.

Every rendering, including an empty one, states that seeing a capability is not
permission to invoke it. A field the visibility decision withheld is named
under a "This view is partial" line rather than printed as its declared
default, because a model told `risk: low` about a withheld risk is misled about
the thing that matters most. The snapshot's format and version appear in the
header so a stale context is identifiable.

This is not `llms.txt` and must not be presented as canonical discovery or as
authorization. See ADR 0051. The E8.12 research decision in
[ADR 0053](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0053-llms-txt-documentation-index.md) reserves optional
`llms.txt` generation for documentation publishing; it adds no CLI flag,
runtime route or output format. Choosing that filename with `--output` does
not change the meaning of the generated context.

### `agnara doctor`

The intended broader diagnostic scope includes:

- Python version;
- project manifest;
- missing adapters;
- dependency cycles;
- invalid app registration;
- protocol configuration;
- architecture rule violations.

#### Optional runtime composition check

```bash
agnara doctor --runtime commerce.bootstrap:app --path src --dependencies dependencies --json
```

Use an explicit trusted target. With a valid manifest, this mode imports the
target and compiles its capability plans using the same resolver as
`agnara inspect`. `--path` is repeatable and relative to the working
directory. `--dependencies` names a registry in the target module.
Both options require `--runtime`. Supplying either without a runtime target
is a usage error (exit 2).
Importing the target executes its module code. Python stdout from the
target is redirected to stderr so the diagnostic report stays on stdout.

The report adds `runtime:target` and, after successful compilation, one
`app:<name>:registration` check per declared app. Each declared app must
be registered by name. Additional registered apps are allowed.
An `app:<name>:module` check compares a registered app's descriptor module
with the manifest. A mismatch fails. When the descriptor omits its module
or the app is absent, the module check is listed as unchecked.
Runtime mode does not invoke handlers, resolve provider instances or start
a transport. Whole-registry cycle coverage and protocol configuration
remain unchecked. The report format and exit codes are shared with static mode.

#### Static check examples

```bash
agnara doctor
agnara doctor --project path/to/project
agnara doctor --project path/to/project --json
```

ADR 0096 proposes this first read-only boundary. It searches for `agnara.toml`
like `agnara apps`, uses the same strict reader, verifies that declared app
directories resolve inside the project, and checks the executing interpreter's
Python >=3.14 baseline. It reads installed `agnara`, `agnara-cli` and declared
HTTP/MCP adapter distribution versions and checks exact equality with the
installed kernel. Repeated exposure declarations share one metadata check.
A2A, Events and Tasks declarations produce failing `exposure:<kind>` checks.
For A2A, the message explains that adapter metadata checks are not implemented
by this diagnostic; it does not claim the provisional adapter has no runtime.
Events is identified as a reserved namespace without an implemented event
runtime; Tasks has no implemented task runtime. These checks do not read the
three distributions' metadata, and installing a distribution cannot make them
pass or change diagnostic coverage.

This command imports no project or adapter code, writes no files, installs
nothing and performs no repairs. Metadata checks do not prove adapter imports
or transitive dependency compatibility. The free-form project `python` value
is echoed without interpreting it as a version constraint.

Text and JSON reports identify every performed check and list unchecked
boundaries explicitly: project Python constraint, application imports, runtime
registration, dependency cycles, protocol configuration, architecture rules
and transitive dependencies. If the manifest cannot be read, declared paths
and adapters are unchecked too. A passing report establishes only the static
checks listed; it does not establish application startup or runtime readiness.

JSON has `format: agnara.doctor`, `format_version: 1`, `project`, `checks`,
`status` and `unchecked`; each check contains `id`, `status` and `message`.
Evaluation order is deterministic and no timestamp is emitted. Reports go to
stdout, with exit 0 for all checks passing and exit 1 for any failed check,
including a missing or malformed manifest. Invalid command-line arguments
retain exit 2 on stderr. Unexpected programming errors still propagate.

The full runtime diagnostic scope above is not implemented by this baseline.

## Development commands

Potential:

```bash
agnara dev
agnara test
agnara schema openapi
agnara schema asyncapi
agnara mcp inspect
```

Agnara should not unnecessarily wrap every existing ecosystem command. CLI commands are justified only when they add framework-specific value.

### `agnara schema openapi`

Exports the same deterministic OpenAPI 3.2 projection that `agnara-http` can
serve. It consumes compiled capabilities, HTTP exposures and schema-port
output; it does not read a manually maintained parallel schema.

The command should support stdout and an explicit output path, machine-readable
diagnostics and non-interactive operation.

#### Implemented form

```bash
agnara schema openapi billing.bootstrap:served
agnara schema openapi billing.bootstrap:document --output openapi.json
agnara schema openapi billing.bootstrap:build --pretty
```

`agnara-cli` must not import a sibling adapter, so the CLI does not project a
document: it exports the one the composition produced. That is also the safer
design, because a second projection here could disagree with the one a server
serves.

The named attribute may be the serialized bytes an HTTP surface would serve,
the mapping those bytes came from, or a zero-argument callable returning
either. Bytes are emitted unchanged, so an export is byte-identical to what is
served; a mapping is serialized with the same arguments the HTTP projection
uses.

Byte targets must contain valid UTF-8 JSON. The exporter rejects non-JSON
constants such as `NaN` and `Infinity`, duplicate member names within any
JSON object, and unpaired Unicode surrogates in member names or string values.
Both plain and `--pretty` exports report validation and serialization
failures on stderr and exit 1 before writing any document.
A `SystemExit` during document production also fails before writing.

`--output` writes the file and prints nothing, refusing to replace an existing
file without `--overwrite`. `--pretty` indents for a reader and is no longer
byte-identical to the served document. See ADR 0050.

### Documentation preview

`agnara docs` remains an evaluated command, not an accepted command. It is
justified only if it adds Agnara-specific value such as starting the configured
development composition and reporting/opening its selected provider. It must
not duplicate `agnara dev`, silently enable production documentation or own a
second set of route/provider settings.

Human documentation interfaces are optional consumers. Agents and automation
use `agnara schema openapi` and `agnara inspect --json`; neither command parses
HTML.

## Non-interactive mode

All generators must work in CI and agent environments:

```bash
agnara app create payments --profile full --no-input
```

Interactive prompts may exist for humans, but every prompt must have a flag equivalent.

## Dry run

Generators should support:

```bash
agnara app create payments --with http,mcp --dry-run
```

Output:

```text
CREATE src/commerce/apps/payments/...
UPDATE agnara.toml
UPDATE project composition
```

No files are changed.

## Machine-readable output

Important commands should support:

```bash
--json
```

Example:

```bash
agnara inspect payments --json
```

This is essential for coding agents and automation.

## Safe generation rules

The CLI MUST:

- refuse accidental overwrite by default;
- be deterministic;
- make generated provenance clear where useful;
- avoid timestamps in generated source unless required;
- support dry-run;
- produce stable paths;
- validate identifiers;
- update metadata atomically where possible;
- never delete modified user files without explicit force/confirmation.

## Exit codes

Define stable exit codes before 1.0 for automation.

At minimum distinguish:

```text
success
usage/config error
generation conflict
architecture validation failure
runtime/project error
```

## Future plugin generators

Eventually third-party adapters may register generators:

```text
agnara app expose payments kafka
```

The plugin system must not permit arbitrary template code execution without clear trust boundaries.
