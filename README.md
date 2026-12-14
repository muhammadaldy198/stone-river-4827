# 64-Maze Blitz: Fastest Python Solver Wins

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/muhammadaldy198/stone-river-4827/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/muhammadaldy198/stone-river-4827/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the bounty at https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142

`main.py` reads every `/input/<id>.in` and writes `/output/<id>.out`: one line per maze with the
fewest 4-directional steps from `S` to `E`, or `-1` if `E` can't be reached. Python 3 stdlib only.

## How it works

- The whole file is translated once with `bytes.translate` (`.SE` → `1`, `#` and newline → `0`).
  Each maze is then a contiguous slice whose newlines act as wall separators, so rows can't wrap.
- BFS is layered and uses the fact that a grid is bipartite: the next layer is
  `neighbours(frontier) − previous layer`, so no full visited set is needed.
- **Scalar mode** (frontier ≤ 4 cells) runs a plain BFS over a byte grid. When every frontier
  cell sits in a straight 1-wide corridor, the run is skipped in one C-level `find`, so
  serpentine and spiral corridors cost a few steps per straight segment instead of one per cell.
- **Bit-parallel mode** (larger frontiers) keeps the frontier as one Python int:
  `x = (f<<1 | f>>1 | f<<W | f>>W) & open; f, prev = x & ~prev, f`. That is one set of C big-int
  operations per layer, however wide the frontier is. The maze is oriented so the BFS source
  is a low bit, which keeps the ints short early on.

## Tests

```
python3 test_entry.py
```

The tests run `main.py` as a subprocess on temporary directories. `MAZE_INPUT_DIR` and
`MAZE_OUTPUT_DIR` override the defaults (`/input`, `/output`) for testing only.

## License

MIT, see [LICENSE](LICENSE).
