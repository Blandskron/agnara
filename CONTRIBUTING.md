# Contributing

## Community and accessibility

Participation follows the [Code of Conduct](CODE_OF_CONDUCT.md). Conduct
concerns can be reported privately to
[contacto@blandskron.com](mailto:contacto@blandskron.com).

Read the [Accessibility Statement](#accessibility-statement) for current evidence,
limitations and reporting options. Documentation and UI contributions should
use clear headings and descriptive links, provide text alternatives and keep
interactive features usable with a keyboard. For UI changes, run the relevant
browser checks in [QUALITY_GATES.md](QUALITY_GATES.md), describe any manual
checks performed and identify untested assistive-technology combinations.
Do not claim conformance beyond the recorded evidence.

## Before coding

Read:

1. `VISION.md`
2. `PRINCIPLES.md`
3. `ARCHITECTURE.md`
4. relevant RFCs and ADRs
5. `BACKLOG.md`

## Architecture rule

A pull request that works but breaks dependency direction is not acceptable.

## Workflow

1. choose or create a backlog item;
2. mark it in progress;
3. identify affected package boundary;
4. add or update tests first where practical;
5. implement the smallest coherent change;
6. run quality gates;
7. update docs/ADRs when behavior changed;
8. mark backlog item complete only after acceptance passes.

## API changes

Public API additions require at least one example in `docs/API_DESIGN.md` or a dedicated RFC.

## New dependencies

Every runtime dependency added to `agnara-core` requires explicit justification.

Questions to answer:

- Why standard library is insufficient?
- Can this live in an adapter?
- What is the maintenance risk?
- Does it support Python 3.14?
- Does it support free-threaded Python?
- What happens if it becomes unmaintained?

## Commit scope

Commits should be coherent and reviewable.

Do not mix architecture cleanup, formatting, unrelated refactors and feature behavior unless necessary.

## Documentation

Documentation is part of the implementation.

When actual behavior differs from an RFC or ADR, update the decision record rather than leaving contradictory documentation.

## Changelog

Every PR makes an explicit changelog decision.

Add one concise outcome-oriented entry under `CHANGELOG.md` `[Unreleased]`
when the change affects public API/behavior, configuration, CLI output,
schemas/protocols, dependencies, security, performance claims,
deprecations/removals, migrations or the contributor workflow.

Tests, internal refactors or editorial corrections may omit an entry when they
do not change an observable contract. Select the corresponding PR-template
option and explain why; do not add noise merely to tick a box.

Release maintainers follow ADR 0095 and `GIT_WORKFLOW.md`. All first-party
package versions remain synchronized during v0.x, and `0.0.0` must not be
published.

## Scaffolding changes

Project/app generator changes are public API changes.

Before editing templates, read:

- `docs/APPLICATION_MODEL.md`;
- `docs/CLI_SPEC.md`;
- `docs/SCAFFOLDING.md`.

Template changes require:

- golden-file test updates;
- migration impact review;
- confirmation that generated application/domain layers remain transport-neutral;
- no silent overwrite or deletion behavior.

## Issue-driven Git workflow

All contributors — human or agent — follow `GIT_WORKFLOW.md`.

Default:

```text
Issue
→ short-lived branch
→ implementation / tests
→ commit
→ attribution verification
→ push
→ PR to develop
→ review/checks
→ merge
```

One Issue per PR is preferred.

Do not push feature work directly to `main` or `develop`.

Use Conventional Commit style.

Every PR must link its Issue and describe validation evidence.

## AI / agent attribution

Git history is the source of truth for accepted authorship. PRs and reviews
provide the complementary record of roles, contributions and verification
limitations.

For agent-written work, the materially implementing agent is the primary
commit author. Before committing, read `.github/ai-agent-identities.toml` and
use only its exact registered `git_name` and `email`; do not infer or invent an
identity. Examples presently registered are `Codex <codex@openai.com>`,
`Claude <noreply@anthropic.com>` and
`gemini-cli <218195315+gemini-cli@users.noreply.github.com>`.

Do not make Blandskron the author or a co-author of agent-written commits, and
do not add automatic `Co-authored-by` trailers. If multiple agents make
materially distinct changes, prefer separate commits authored by each verified
agent. Never credit an agent that did not participate, create empty commits or
split trivial work for contribution statistics.

### Blandskron GitFlow profile A

Blandskron maintains Agnara individually. A single account can submit a PR,
inspect the final diff and merge after current CI passes and all conversations
are resolved. No external approval is required. Agents leave their PRs unmerged.
Before publishing critical changes, obtain external review or record explicit
maintainer acceptance of residual risk. Follow the [review procedure](GIT_WORKFLOW.md#pull-request-review-model).

Before push, verify the result with:

```bash
git log -1 --format=fuller
git log -1 --format=%B
```

The author must be the implementing agent and Blandskron must be absent from
the author and co-author trailers unless he materially implemented part of
that exact commit and explicitly requested credit. Before merge, the
maintainer chooses a method that preserves the verified implementation author;
do not rewrite historical commits solely to apply this current policy.

See `GIT_WORKFLOW.md` and ADR 0092 for the complete workflow and platform
limitations.

## Licensing of Contributions

By submitting a pull request, you agree that your contributions will be licensed under the Apache License 2.0 (see [LICENSE](LICENSE)). No additional Contributor License Agreement (CLA) or Developer Certificate of Origin (DCO) is required at this time.

## Accessibility statement

Last reviewed: 2026-10-04.

### Commitment and scope

We want people with disabilities to be able to read Agnara's documentation,
use its developer tools and participate in the project. Accessibility barriers
are product and contributor-workflow defects, and we welcome reports from
people using assistive technology.

For web interfaces maintained by Agnara, our improvement goal is
[Web Content Accessibility Guidelines (WCAG) 2.2 Level AA](https://www.w3.org/TR/WCAG22/).
This is a goal, not a claim that Agnara currently conforms to every criterion.
The statement covers repository documentation, the CLI, Agnara Explorer and
the integration of optional HTTP documentation interfaces. Applications built
with Agnara remain responsible for their own interfaces and content.

### Environments and evidence

The framework requires Python 3.14 or newer. The ordinary CI suite runs on
Linux, macOS and Windows; those results establish framework test evidence,
not accessibility validation for every operating system or terminal.

The dedicated browser CI job uses pinned Playwright with Chromium. Explorer
checks cover heading structure, page language, named links and landmarks,
the browser accessibility tree, keyboard navigation, direct links and reloads.
Representative views are checked at widths of 390 and 1280 CSS pixels and a
height of 844 pixels. These are bounded regression fixtures, not a complete
mobile, browser or assistive-technology support matrix.

See the [Explorer browser tests](tests/http/test_explorer_browser.py),
[documentation browser tests](tests/http/test_documentation_browser.py) and
[quality gates](QUALITY_GATES.md) for the exact checks. Tests skipped during a
normal local run are not evidence that browser checks passed; the dedicated
CI job runs them explicitly.

### Known limitations and alternatives

- Browser accessibility-tree checks are not sessions with a screen reader.
  No complete audit with NVDA, JAWS, VoiceOver or other assistive technology
  is recorded, and no project-wide WCAG certification is claimed.
- Firefox, Safari, browser zoom combinations, alternative input devices and
  terminal/screen-reader combinations do not have comprehensive accessibility
  coverage in the current CI matrix.
- Swagger UI, Scalar and ReDoc are optional third-party renderers. Integration
  checks do not establish the accessibility of every upstream interaction,
  including forms, authentication flows or complex generated schemas.
- CLI commands offer text output, and selected commands support `--json`.
  These can be useful alternatives to browser interfaces; the options and
  limitations are documented in the [CLI specification](docs/CLI_SPEC.md).
- Where a deployment permits it, an authorized OpenAPI document or a filtered
  introspection snapshot can be consumed by other tools. Documentation HTML
  can be disabled independently. These alternatives retain the deployment's
  visibility and authorization requirements; see
  [HTTP composition](docs/HTTP_COMPOSITION.md) and
  [introspection](docs/CLI_SPEC.md#filtered-capability-discovery).

GitHub hosts the repository's community interfaces and controls their
accessibility separately. Agnara does not claim to certify GitHub or a user's
editor, terminal or deployment.

### Report an accessibility barrier

Use the [accessibility issue form](https://github.com/Blandskron/agnara/issues/new?template=accessibility.yml).
If that form is a barrier, if you prefer a private report or if personal
details are involved, email
[contacto@blandskron.com](mailto:contacto@blandskron.com). A short description
of the task you could not complete is enough to begin; a screenshot or video
is not required, and you do not need to disclose a diagnosis or disability.

When available, include the page or command, expected and observed behavior,
reproduction steps, Agnara version, operating system, browser or terminal,
assistive technology and any workaround. Do not include secrets, credentials
or unnecessary personal information in public reports. Vulnerabilities should
use the private channel in [SECURITY.md](SECURITY.md).

The maintainer will prioritize barriers that prevent completing a task,
request clarification when needed and track fixes or workarounds in the
repository. We welcome voluntary feedback on whether a proposed fix resolves
the barrier. Response and resolution times depend on maintainer capacity;
there is no guaranteed service deadline.

### Improving accessibility

Changes to documentation and interfaces should preserve descriptive links,
logical headings, meaningful text alternatives and keyboard usability. Status
and errors should be understandable without relying only on color. New visual
media should include suitable descriptions, captions or transcripts.

Contributors should run the relevant existing browser checks for UI changes,
record any manual keyboard or assistive-technology checks they performed and
state remaining coverage gaps. Do not describe an automated check as a manual
screen-reader test. The [contributing guide](CONTRIBUTING.md) explains the
normal review process. We will update this statement when verified evidence,
known limitations or reporting channels change.

This statement follows the structure recommended by the
[Open Source accessibility guide](https://opensource.guide/accessibility-best-practices-for-your-project/)
and [W3C guidance on accessibility statements](https://www.w3.org/WAI/planning/statements/).
