# Contributing

## Community and accessibility

Participation follows the [Code of Conduct](CODE_OF_CONDUCT.md). Conduct
concerns can be reported privately to
[contacto@blandskron.com](mailto:contacto@blandskron.com).

The [accessibility statement](#accessibility-statement) at the end of this page
records evidence, limitations and reporting options. Documentation and UI
contributions should
use clear headings and descriptive links, provide text alternatives and keep
interactive features usable with a keyboard. For UI changes, run the relevant
browser checks in [QUALITY_GATES.md](QUALITY_GATES.md), describe any manual
checks performed and identify untested assistive-technology combinations.
Do not claim conformance beyond the recorded evidence.

## Before coding

Read:

1. [Vision and principles](PRINCIPLES.md)
2. [Architecture](ARCHITECTURE.md)
3. relevant [RFCs](docs/rfc/README.md) and [ADRs](docs/adr/README.md)
4. [Roadmap](ROADMAP.md)

## Architecture rule

A pull request that works but breaks dependency direction is not acceptable.

## Workflow

1. choose an open Issue, or create one for a [roadmap](ROADMAP.md) item;
2. identify the affected package boundary;
3. add or update tests first where practical;
4. implement the smallest coherent change;
5. run the [quality gates](QUALITY_GATES.md);
6. update documentation, and ADRs when a decision changed;
7. open a Pull Request to `develop` that links the Issue and shows the evidence.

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
package versions remain synchronized, and `0.0.0` must not be published.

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

## Git workflow and attribution

All contributors, human or agent, follow [GIT_WORKFLOW.md](GIT_WORKFLOW.md):
one Issue, one short-lived branch and one Pull Request to `develop`, with
Conventional Commits. Do not push feature work directly to `main` or
`develop`. Blandskron maintains Agnara individually, reviews the final diff
and merges after current CI passes under [Profile A](GIT_WORKFLOW.md#pull-request-review-model).
No external approval is required, and agents leave their Pull Requests
unmerged.

For agent-written work the implementing agent is the commit author, with the
exact `git_name` and `email` registered in
`.github/ai-agent-identities.toml`. Do not make Blandskron the author or a
co-author of agent-written commits, do not add automatic `Co-authored-by`
trailers and do not credit an agent that did not participate. Verify the
result before pushing:

```bash
git log -1 --format=fuller
git log -1 --format=%B
```

[ADR 0092](docs/adr/0092-agent-authorship-and-human-review.md) owns this policy
and its platform limitations.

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
screen-reader test. We will update this statement when verified evidence,
known limitations or reporting channels change.

This statement follows the structure recommended by the
[Open Source accessibility guide](https://opensource.guide/accessibility-best-practices-for-your-project/)
and [W3C guidance on accessibility statements](https://www.w3.org/WAI/planning/statements/).
