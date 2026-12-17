# Futoshiki Blitz — Fastest Inequality Grid Solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/acakacak099-creator/futoshiki-20261217-repo/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/acakacak099-creator/futoshiki-20261217-repo/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A Python 3.13 (standard library only) solver for batches of Futoshiki
puzzles: Latin-square grids with inequality clues, ranked by CPU time.

`main.py` reads the batch from `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`)
and writes the solved grids to `/output/<id>.out` (or
`$MAKEFUN_OUTPUT_DIR`).

How it stays fast:

- Each cell's possible values are a bitmask; a work queue propagates
  only what changed. A settled cell removes its value from its row and
  column, and every inequality pushes its bound through empty cells —
  the smaller side is trimmed below the larger side's maximum, the
  larger side above the smaller side's minimum.
- Static chain bounds seed the domains: a cell atop a chain of k
  smaller cells starts no lower than k + 1.
- Hidden singles are hunted only in rows and columns whose domains
  changed since the last scan.
- Search branches on the open cell with the fewest values (ties to the
  most inequality-tangled cell), trying the least-constraining value
  first, copying the small domain list per branch.

Verified with the kit's `grade-local` (100/100 on the public examples,
practice file in ~53 ms including interpreter start) and against
self-generated minimal-clue 8×8 puzzles, including a many-inequality,
few-givens batch.
