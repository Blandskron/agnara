# Agnara Git workflow

GitHub is the execution ledger of the project, not only a remote. Every
meaningful change is traceable, for people and for autonomous agents, through:

```text
Roadmap → Issue → Branch → Implementation → Quality gates → Commit
→ Attribution verification → Push → Pull Request → Review → Merge
→ Issue closure → Branch cleanup
```

## Sources of truth

| Artifact | Owns |
| --- | --- |
| [ROADMAP.md](ROADMAP.md) | Direction, priorities, dates and acceptance of planned work. |
| GitHub Issues | Executable units of work, their state and discovered defects. |
| Branches | Isolated implementation state. |
| Pull Requests and reviews | Integration, evidence, roles and contributions. |
| ADR and RFC | Architectural decisions and open questions. |
| [CHANGELOG.md](CHANGELOG.md) | Curated outcomes visible to users and contributors. |
| CI | Objective quality evidence. |
| Git history | The immutable record of accepted change. |

Do not use one of them as an accidental replacement for another.

## Agent authorship and human review

ADR 0092 governs current work. Git authorship, implementation and review are
related but not interchangeable. When an agent materially implements a commit,
the agent is its primary author and uses the exact registered `git_name` and
`email` from `.github/ai-agent-identities.toml`. Do not infer an identity from
a model or provider label, invent an email, or credit an agent that did not
participate.

Blandskron is repository owner, maintainer, architecture and governance
decision maker, reviewer and merge authority. Do not credit the maintainer for
code solely because of a review, and add no automatic co-author trailers.
Prefer separate commits for separate implementers.

The implementing agent opens or prepares a PR to `develop` and leaves it unmerged.
Follow the [Profile A review model](#pull-request-review-model). Never create
empty commits, fabricate reviews or manipulate history for statistics.

If the available GitHub client cannot create the PR as the agent's own App or
bot identity, record that limitation in the PR without falsifying its creator
or commit author. Historical commits and ADR 0019 remain historical evidence
and are not rewritten. Do not maintain a duplicate contributors ledger.

## Branches

`main` holds releasable history. It receives Pull Requests only from
`release/*` and `hotfix/*`. `develop` integrates reviewed work for the next
release, and normal task branches start from and target it.

Short-lived branches are named `<type>/<issue-number>-<short-slug>`, where the
type is `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `chore` or
`security`:

```text
feat/42-capability-registry
fix/57-provider-scope-cleanup
security/117-redact-trace-secrets
```

Releases use `release/v<version>` and urgent production fixes use
`hotfix/<issue-number>-<slug>`. Do not create personal or throwaway names such
as `agent-changes`, `temp` or `test2`.

## Issues

Every meaningful change needs an Issue before implementation, except a trivial
typo inside an already scoped PR, a mechanical correction that the current
Issue needs to pass, or an emergency repository recovery.

Include the roadmap identifier in the title, for example
`[SCHEMA-01] Validate fields before building dataclasses`. The body contains:
context and roadmap reference, goal, scope and exclusions, acceptance criteria,
architecture constraints, validation plan and dependencies, followed by the
[work metadata](AGENT_OPERATING_MODEL.md#work-metadata) block.

Work discovered during implementation goes to one of three places. If the
current Issue needs it, document it there and make the minimum related change.
If it is independent, open a new Issue and continue. If it blocks, open a
blocking Issue, link it and work on the highest-priority actionable item.

**Do not publish exploitable security details in a public Issue.** Follow
[SECURITY.md](SECURITY.md) and use the private vulnerability process.

## Starting a session

```bash
git status --short
git branch --show-current
git fetch --all --prune
gh auth status
gh pr list --state open
gh issue list --state open
```

Address open Pull Requests with failing checks, requested changes or conflicts
before taking new work. Leave a green PR that awaits Blandskron's review ready
for that review. Document external blockers and continue with the next
independent Issue. Do not accumulate abandoned Pull Requests, and do not create
a branch when unfinished work should be completed first.

## Normal flow

### 1. Synchronize

```bash
git switch develop
git pull --ff-only origin develop
```

Never destroy unknown local work. Agents that share a machine use one
[worktree](AGENT_OPERATING_MODEL.md#worktrees) per task.

### 2. Create or select the Issue

```bash
gh issue create --title "[ID] Title" --label "type:feature" --body-file issue.md
```

### 3. Create the branch

```bash
git switch -c feat/42-capability-registration
```

### 4. Implement

Work only within the Issue scope. If the change alters the plan, update the
[roadmap](ROADMAP.md) in the same Pull Request.

### 5. Validate

Run focused tests while implementing. Before the PR, run every
[quality gate](QUALITY_GATES.md) the affected area requires.

### 6. Commit

Use Conventional Commits and explain a coherent change, not every file:

```text
feat(core): add immutable capability registration
fix(cli): prevent scaffold overwrite
docs(architecture): define delegation boundary
```

### 7. Verify attribution

After the commit, inspect the author and the complete message:

```bash
git log -1 --format=fuller
git log -1 --format=%B
```

The author must be the implementing agent with its exact registered identity.
Confirm that Blandskron is absent from author and co-author metadata unless he
materially implemented part of that exact commit and explicitly requested
credit. The registry never establishes participation by itself.

### 8. Push

```bash
git push -u origin feat/42-capability-registration
```

### 9. Create the Pull Request

Target `develop`, use a Conventional Commit title and complete the
[template](.github/PULL_REQUEST_TEMPLATE.md), including the changelog decision.

`Closes #42` links the Issue. **It does not close it.** GitHub closes a linked
Issue only when the PR merges into the *default* branch, which is `main`, while
normal work merges into `develop`. See step 12.

### 10. Maintainer diff review gate

Review the complete diff, not only the final commit, with
`gh pr diff <number>` and `gh pr checks <number>`. Resolve every actionable
comment and failed check. After a fix, rerun the checks and hand the updated
diff back to Blandskron. Agents do not approve or merge their own PRs.

### 11. Maintainer merge

Only Blandskron merges an agent-authored PR after reviewing the final diff and
all required CI. A merge commit preserves the branch commit. Squash is allowed
only when the resulting author metadata is verified to remain the implementing
agent. Never use a merge method that silently turns the maintainer into the
implementation author, and never bypass failing checks.

### 12. Synchronize and close

```bash
git switch develop
git pull --ff-only origin develop
git fetch --prune
gh issue close 42 --comment "Delivered by #43, merged as <sha>."
```

The closing comment records which PR delivered the work, the merge commit and
that the acceptance criteria are met. An Issue closed without explanation
loses the evidence a later reader needs.

## Pull Request review model

Agnara uses **Blandskron GitFlow v1.0, Profile A** (BLK-ENG-001, page 5)
for approvals while Blandskron is the sole maintainer. Reassess on 2027-12-27,
or earlier if ownership, risk or review capacity changes.

1. The implementer checks the diff and records tests, impact and rollback.
2. If the PR belongs to `Blandskron`, leave it ready for his manual review.
   Do not request him as a reviewer on his own PR, use another account or
   simulate independent approval. For a different PR author, request
   Blandskron's review when available.
3. Blandskron examines the final diff, verifies attribution, resolves feedback
   and checks the latest CI before personally merging through GitHub.
   Each new push requires another look. The PR and merge record the decision.
   A formal GitHub approval is optional. Agent checks cannot replace this step.
4. Before publishing a critical change, obtain external review or have the
   maintainer document and explicitly accept the residual risk in the PR.
   Record impact, mitigation, rollback and the decision owner. This does not
   grant release authorization or waive deployment and security gates.

### Self-review before handing off

- Does the change satisfy the Issue, without unnecessary scope?
- Is core still transport-neutral, and are dependency directions correct?
- Are there hidden breaking changes? Are new dependencies justified?
- Are errors protocol-neutral where required, and concurrency assumptions safe?
- Are the tests meaningful, and security-sensitive paths covered?
- Are documents synchronized and performance claims evidenced?

If the review finds a defect, record it on the PR, correct it on the same
branch when it is in scope, rerun the gates and review again.

An authorized agent may review a PR it did not author with
`gh pr review <number>`. Approval requires an actual review, never one based
only on the PR description.

### Size and drafts

One Issue, one branch and one PR is the default. Bundle several roadmap items
only when they are technically inseparable, and list each one. Use drafts for
long-running work, early architecture review or risky refactors, not as remote
backups.

## Release flow

Read [ADR 0095](docs/adr/0095-synchronized-releases-and-curated-changelog.md)
and the [release guide](docs/releases/README.md) before preparing a release.
All seven first-party packages use one synchronized PEP 440 version and exact
adapter-to-core pins. The `0.0.0` development sentinel is never published.

1. Create `release/v<version>` from reviewed `develop`, with a tracking Issue
   that records the version and its acceptance gates.
2. Run `python scripts/set_workspace_version.py release <version>` and its
   `--check` mode. Review the seven versions, the exact pins and `uv.lock`.
3. Move the changelog entries into a dated section, refresh the comparison
   links and write `docs/releases/v<version>.md`.
4. Run full CI, public API, documentation, package build, installed-artifact,
   security, supply-chain and release-consistency gates.
5. Open a PR to `main` for maintainer review and merge through protections.

After the merge, the maintainer dispatches `release.yml` from `main` in its
`bootstrap-1`, `bootstrap-2` and `final` phases. Each phase validates the same
source commit and requires protected publication approval. The final phase
verifies all seven PyPI projects before it creates the immutable tag and the
GitHub Release, then publishes the reference container. Do not create or move a
tag manually.

Record publication evidence in the tracking Issue and propagate release-only
changes back to `develop` by PR. A prepared checklist is not a publication.

## Hotfix flow

A hotfix is only for an urgent defect in the production line. It starts from
current remote `main`, passes the same tests and review in a PR to `main`, and
is then propagated to `develop` by PR. It is never a shortcut around `develop`.

If it produces a release, it must:

- select the next compatible synchronized version and record it as
  `current_target`, then use
  `python scripts/set_workspace_version.py release <version>` to update every
  package version, core pin and `uv.lock`;
- add the fix under `[Unreleased]`, then cut the dated changelog section;
- pass the same release consistency, build, CI and attribution gates;
- let the protected workflow tag the exact accepted `main` commit;
- propagate code, version and changelog changes back to `develop` by PR.

After any release propagation, select the next target and run
`python scripts/set_workspace_version.py development <next-version>` in its own
reviewed development PR. Manual sweeps of versions or core pins are
unsupported.

## Merge conflicts

Agents may resolve conflicts autonomously. Understand both sides, inspect the
related tests, history and documentation, and preserve the intended behavior of
both when compatible. Never choose `ours` or `theirs` mechanically. Afterwards
rerun the affected tests and architecture checks, and document non-trivial
decisions in the PR.

## Branch protection

The [versioned rulesets](.github/rulesets/README.md) cover both `main` and
`develop`. Every change requires a PR, resolved threads and a passing aggregate
`CI` against an up-to-date base. Force pushes and branch deletion are blocked.
Squash and merge commits remain available subject to attribution checks.

`required_approving_review_count` is `0`. Human diff review is a maintainer
commitment, not an enforced control. Both `require_last_push_approval` and
`require_extra_approval_for_unattributed_changes` are `false`. Optional
approvals go stale on new pushes. Release tag protection remains separate.

`bypass_actors` is empty, so nobody pushes past the rules silently. An admin
can still edit or disable a ruleset for a genuine emergency, which is visible
and auditable in a way a per-push bypass is not. Never weaken protections to
get past a failing PR.

## CI ownership

An agent owns the CI failures its changes cause. A red run is work in progress,
not a reason to merge anyway. If a failure looks unrelated or flaky,
investigate, gather evidence, open or link an Issue and retry only when that is
justified. Do not disable checks silently.

## Autonomous authority

An authorized agent may inspect, create, label and assign Issues, create and
push short-lived branches, modify code, documentation and tests, commit, open
Pull Requests, leave preliminary review comments, request changes and draft
ADRs or RFCs. It creates release and hotfix branches only when separately
authorized.

It must not:

- approve its own PR, merge an agent-authored PR or present an agent review as
  Blandskron's manual review;
- fabricate a review, bypass required checks or merge known failing work;
- force-push protected branches, or push normal work directly to `main` or
  `develop`;
- silently weaken repository governance;
- publish packages, tags or GitHub Releases;
- publish secrets or exploitable vulnerability details.

Autonomy must not make the repository opaque. Every action leaves a normal
GitHub trail that a person can inspect: Issue, branch, commits, PR, review, CI,
merge and documentation.
