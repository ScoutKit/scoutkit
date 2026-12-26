# Handoff, December 26

This repository is public. It holds only the ScoutKit website. The bid app, its tests and the full handoff are in the private `money-engine` repository, on the branch `claude/happy-feynman-awe0ka`. Start with "Contracts: where things stand" in its `HANDOFF.md`. Never copy the app here.

## Done
- The live site is the "building in progress" page in `soon/`. It goes out when `main` changes. No website code changed in this round, and its build wasn't rerun.
- The app's work so far is saved in the private repository, and its 31 tests pass.

## Not done
- The final file check, the "Fix before you send" screen, and the Word and PDF export with the right file names. Only the research was started.

## How to run it
- Website: `python build.py` writes the site to `out/`. It needs Python 3.13 and `httpx`.
- App, in the private repository: `cd businesses/scoutkit-app && npm ci && npm test`.
