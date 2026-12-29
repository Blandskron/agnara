# agnara-cli

The `agnara` command creates Agnara projects and apps, inspects compiled
applications and diagnoses an environment. It performs no network access and
installs nothing.

```bash
pip install "agnara-cli==1.1.0"
agnara --help
```

- Import package: `agnara_cli`, with the governed exports listed in the
  [API reference](https://github.com/Blandskron/agnara/blob/main/docs/API_REFERENCE.md)
- Depends on: the exact synchronized `agnara` version
- Must not import: sibling adapter packages

## Commands

| Command | What it does |
| --- | --- |
| `agnara project create <name>` | Writes a new project with a manifest, composition root and tests. |
| `agnara app create <name>` | Adds a bounded-context app. `app-api`, `app-mcp`, `app-agent` and `app-worker` are shorthands for a profile. |
| `agnara apps` | Lists the apps the manifest declares. |
| `agnara doctor` | Checks the interpreter, manifest, app paths and installed versions. `--runtime` also imports and compiles a trusted target. |
| `agnara inspect <target>` | Shows the filtered capability snapshot, as text or JSON. |
| `agnara graph <target>` | Draws capabilities, dependencies and providers from the same snapshot. |
| `agnara context <target>` | Renders that snapshot as Markdown for a model to read. |
| `agnara schema openapi <target>` | Exports the OpenAPI document the application already produced. |

```bash
agnara project create commerce --dry-run
agnara project create commerce
cd commerce
agnara app create payments
agnara apps
agnara doctor
```

`agnara apps` reads the manifest. To make the generated capabilities visible
to `agnara inspect`, add the registration printed by `app create` to the end
of `src/commerce/bootstrap.py`.

```python
from commerce.apps.payments import module as payments_module

payments_module.register(app, dependencies)
```

Run the following command from `commerce` to see `payments.get_record` and
`payments.list_records`.

```bash
agnara inspect commerce.bootstrap:app --path src --dependencies dependencies
```

The [CLI specification](https://github.com/Blandskron/agnara/blob/main/docs/CLI_SPEC.md) owns options, output formats and
exit codes, and lists the commands that are only proposed.
[Scaffolding](https://github.com/Blandskron/agnara/blob/main/docs/SCAFFOLDING.md) describes the generated files and the
`agnara.toml` manifest.

## Behavior to rely on

- Generation is deterministic, supports `--dry-run` and refuses to replace an
  existing file unless you pass `--overwrite`.
- `inspect`, `graph`, `context`, `schema` and `doctor --runtime` import the
  module you name, so point them only at code you trust. A malformed target is
  rejected before any import.
- Seeing a capability is not permission to invoke it. `--visibility`,
  `--as-scope` and `--hide` reproduce what a viewer may discover, and a withheld
  field is named instead of shown as its default in text output.
- Exit code `0` means success, `1` a command that could not complete and `2` an
  invalid command line.
- `doctor` fails for projects that declare the A2A, events or tasks exposures,
  because it has no diagnostic coverage for them. A passing report is not proof
  that the application is ready to run.
