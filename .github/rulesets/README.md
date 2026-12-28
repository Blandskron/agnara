# Branch and tag rulesets

The JSON files here are the reviewed source definitions for `main`, `develop`
and `v*` release tags. They are version controlled so the intended enforced
configuration is reviewable in the repository rather than only visible in
GitHub settings. The maintainer authorizes governance changes separately.
Compare the live configuration with these definitions after applying changes.

`protect-release-tags.json` makes every `v*` tag immutable: it blocks update,
force-update and deletion. It deliberately does **not** restrict creation. The
release workflow creates the tag with the run's own `GITHUB_TOKEN` after every
gate has passed, a reviewer has approved the run and PyPI has confirmed the
publication complete (ADR 0082); a creation
rule would block that token without a bypass it cannot hold, and nothing else
in the repository creates release tags any more.

## Applying

For existing rulesets use the repository rulesets API to update the matching
ID. Compare the name, branch, enforcement, bypass list and every rule first.
Do not create an overlapping ruleset. Verify the effective rules separately:

```bash
gh api repos/Blandskron/agnara/rules/branches/develop
gh api repos/Blandskron/agnara/rules/branches/main
```

## What they enforce

Release tags (`protect-release-tags`):

| Rule | Effect |
|---|---|
| `update` | A `v*` tag, once created, cannot be moved |
| `non_fast_forward` | A `v*` tag cannot be force-updated |
| `deletion` | A `v*` tag cannot be deleted |

Both branches, identically:

| Rule | Effect |
|---|---|
| `pull_request` | Direct pushes rejected; every change arrives through a PR |
| `required_status_checks` | The aggregate `CI` check must pass, on an up-to-date branch |
| `required_review_thread_resolution` | Open review conversations block merge |
| `non_fast_forward` | Force pushes rejected |
| `deletion` | The branch cannot be deleted |

## Profile A for a sole maintainer

`required_approving_review_count` is `0`. Manual diff review is a maintainer
commitment, not an enforced control. See the [review procedure](../../GIT_WORKFLOW.md#pull-request-review-model).

| PR control | Setting |
| --- | --- |
| `require_last_push_approval` | `false` |
| `require_extra_approval_for_unattributed_changes` | `false` |
| `require_code_owner_review` | `false` |
| `required_reviewers` | `[]` |
| `dismiss_stale_reviews_on_push` | `true` |

No second account is required. Revisit the profile when another independent
maintainer becomes available or the risk profile changes.

## Why no bypass actors

`bypass_actors` is empty on purpose, so nobody silently pushes past the rules.

A repository admin can still edit or disable a ruleset in settings if a real
emergency demands it. That is a visible, auditable action, unlike a
per-push bypass that leaves no trace. It is the intended escape hatch.
