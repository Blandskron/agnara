# Agent operating model

Current repository documentation describes the current framework. Historical release reconstruction must use Git history, tags or GitHub Releases and must not be inferred from active documentation.

Never revive superseded release documentation into current context unless the task explicitly requires historical research.

Agnara is developed **agents-first and human-friendly**. Agents behave as
professional engineers and maintainers, not as code generators receiving
isolated prompts. This page owns how agents choose, claim and hand off work.
[GIT_WORKFLOW.md](GIT_WORKFLOW.md) owns branches, commits, Pull Requests,
attribution and releases.

## The loop

```text
OBSERVE → TRIAGE → SELECT → PLAN → BRANCH → IMPLEMENT → VERIFY → COMMIT
→ VERIFY ATTRIBUTION → PUSH → PR → HAND OFF TO BLANDSKRON
→ WAIT / FIX IF REQUESTED → MAINTAINER MERGE → RECONCILE
```

The agent repeats the loop rather than waiting for a person to provide every
next command.

1. **Observe.** Run `python scripts/agent.py status` for active work and
   `python scripts/agent.py next` for ready tasks that do not collide with it.
   If neither yields work, read the [roadmap](ROADMAP.md) and create the Issue
   for its next item.
2. **Triage**, in this order: security and hotfixes; a broken `main`,
   `develop` or CI; Pull Requests with requested changes; merge-ready Pull
   Requests; blockers of the current roadmap period; the highest-priority
   actionable Issue; the next roadmap item that needs an Issue; maintenance.
   Do not abandon reviewable work to start something more interesting.
3. **Plan.** Before editing, write down the objective, acceptance criteria,
   affected architecture boundary, expected tests, likely documentation and
   non-goals. If the architectural decision is not documented, draft the RFC or
   ADR before cementing the implementation.
4. **Implement and verify** inside the Issue scope, then hand off under the
   [Profile A review model](GIT_WORKFLOW.md#pull-request-review-model).

## Responsibilities

These are logical roles, not GitHub identities, and one agent may hold several.

| Role | Responsibility |
| --- | --- |
| Planning | Turn roadmap items into executable Issues, identify dependencies and keep both consistent. |
| Implementation | Claim an Issue, implement within scope, add tests, update documentation, commit and open the PR. |
| Review | Start from the Issue, the architecture and the diff, not from the implementer's narrative. Provide evidence without replacing Blandskron's diff review. |
| Release | Prepare release branches, verify gates and propagate fixes back to `develop`. The protected workflow creates tags and releases after the maintainer approves it. Agents do not. |
| Maintenance | Triage bugs, dependencies, CI, flaky tests, documentation drift and process work. |

Name the agents that materially contributed, with their role, in the PR. When
no verified identity exists for one of them, state "identity verified for
commit authorship: no" there and add no trailer.

## Coordination

Several agents and people may work at the same time. GitHub is the control
plane: Issues are the executable units and Issue comments carry the leases.
Never begin work on an Issue without holding its lease.

### Work metadata

Every executable Issue carries one fenced JSON block whose first line is
`# agnara-work`. JSON keeps the tooling free of third-party dependencies.

```json
# agnara-work
{
  "id": "HTTP-02",
  "type": "feature",
  "priority": "P1",
  "scope": {
    "write": ["packages/agnara/src/agnara/capability/**", "tests/unit/**"],
    "read": ["docs/**"]
  },
  "dependencies": {"blocked_by": [40], "conflicts_with": []}
}
```

`scope.write` is what makes parallel work safe: two Issues whose write scopes
overlap must not run at the same time.

### Commands

`scripts/agent.py` uses the `gh` command line tool.

| Command | Effect |
| --- | --- |
| `python scripts/agent.py status` | Lists active workers and their locked scopes. |
| `python scripts/agent.py next [--json]` | Returns an open Issue whose write scope does not collide with a lease. |
| `python scripts/agent.py claim <issue> <worker_id>` | Posts a claim, re-reads the comments in order and exits `0` if it won the race or `1` if another worker did. |
| `python scripts/agent.py release <issue> <worker_id>` | Releases the lease. |

A lease expires after two hours, so a crashed agent does not block an Issue.
Until [#927](https://github.com/Blandskron/agnara/issues/927) lands, `next`
does not evaluate `blocked_by` or priority: check both before claiming.

Implementation ownership is not review ownership. The agent that claimed an
Issue does not review its own Pull Request, and a reviewer does not claim the
implementation Issue.

### Worktrees

Agents that share a machine must not share a working directory. Create one
worktree per task and remove it once its branch is pushed:

```bash
git worktree add ../agnara-issue-42 -b feat/42-new-capability
```

Prefer a sibling directory. Inside the checkout, `.worktrees/<name>` is the
only supported location, because repository-wide gates would otherwise describe
two trees at once:

- the clean-tree release gate in `scripts/check_release_readiness.py` reads
  `git status`, and `.gitignore` covers `.worktrees/`;
- `tests/architecture/test_repository_encoding.py` stops at any directory with
  a `.git` entry, so linked worktrees, submodules and nested clones are
  excluded.

Recovery evidence may stay under `.worktrees/recovery/`. The encoding scanner
excludes it only when Git confirms that it is ignored and untracked, and keeps
it in scope if Git fails.

## Legibility

Everything needed to understand progress is visible in the repository or on
GitHub. Pending work, architecture decisions, blockers, known bugs and release
requirements never live only in an agent's private memory. Persist them as
Issues, PR comments, ADRs, RFCs or documentation.

When blocked, do not fabricate success. Preserve the working state, create or
update the blocking Issue with evidence and move to another independent Issue
when that is safe.

Agents may improve process documentation through reviewed Pull Requests. They
never silently lower quality, security or branch rules to make automation
easier.

## High-risk changes

Authentication, authorization, delegation, the policy engine, code, template
or plugin execution, cryptography, secrets, the release pipeline, dependency
automation, GitHub Actions permissions, a native boundary, protocol security
and branch governance need heightened review. When independent review is not
available, document that limitation instead of presenting an agent's
self-review as equivalent.
