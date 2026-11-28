# P0 spec: green baseline and a clean repo

Covers audit findings A1, A14, A15. Small, runs first, on `main`, because every other plan branches from the result.

## Requirements

- **B1** `uv run ruff check .` reports no errors. The one error today is a comment longer than 160 characters at `jigsaw/voice/stt.py:40`; wrap the comment, change no code.
- **B2** The polish package (this folder) is committed under `docs/jigsaw/polish/`.
- **B3** `git worktree list` shows only the main checkout. The 13 entries are already marked prunable and every one of their branches is merged into `main`; prune the entries and delete the merged local branches. A branch that `git branch --merged main` does not list is kept and reported.
- **B4** Untracked work is sorted, not lost: `presentation/` and `docs/jigsaw/MEGA_PROMPT.md` are committed. `print/contrado/` is committed only if the remote branch `feat/contrado-edition` does not already hold it; otherwise it stays untracked and the handoff says so. `LICENSE` is not touched (TJ decides, README question 2).
- **B5** Leftover reproduction clones under `results/_repro/` and `.worktrees/*/results/_repro/` are listed with their sizes. They are deleted only if TJ has allowed deletion in this session; otherwise the list goes in the handoff.
- **B6** `START_HERE.md` and `docs/jigsaw/README.md` status tables match `docs/jigsaw/VERIFICATION_REPORT.md`: S0 to S8 built and merged, physical session pending, and a pointer to `docs/jigsaw/polish/README.md`.
- **B7** Baseline recorded in `docs/jigsaw/handoff/HANDOFF_P0.md`: the test count (expected `403 passed, 3 skipped`), the ruff result, the CI run status after the push.

## Out of scope

Any change to behaviour. Rewriting git history. The paper outline mismatch (A16).

## Done when

CI is green on `main` for the pushed commit, and `git status --short` shows nothing except `LICENSE` and whatever B4 and B5 deliberately left.
