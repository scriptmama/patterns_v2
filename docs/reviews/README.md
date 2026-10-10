# Independent pre-publish review

A fresh Codex review found two blockers in the initial portable handoff: standalone
commands bypassed protected-output checks, and optimized Python could disable
assertion-based integrity checks.

A separate fix context added shared runtime/path validation, protected-directory
and symlink checks for every writable command, selected Blender base/output collision
refusal, and explicit optimized-execution refusal. Accepted composition, geometry,
type-grouping, mesh/material/camera and verification algorithm bodies were retained.
Six added regression tests bring the unittest suite to 30 passing tests. The parent
also reran all five real Blender contract tests after the fix.

A subsequent fresh independent review found no remaining blockers or suggestions.
Its actual machine-readable verdict is [independent-review.json](independent-review.json).
See [the recorded execution results](../VERIFICATION.md) for what was run and the
platform/version limits. A passing code review is not manufacturing or client approval.
