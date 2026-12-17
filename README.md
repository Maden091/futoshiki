[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Maden091/futoshiki/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Maden091/futoshiki/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz Solver

Fast Python standard-library solver for the **Futoshiki Blitz** challenge (`4 <= N <= 8`, up to `T = 32` puzzles per test case).

## Algorithm

- **Bitmask domains**: Each cell stores its candidate values `1..N` in an 8-bit integer mask (`bit v` represents value `v + 1`). Global 256-entry lookup tables (`POPCOUNT`, `BELOW_MAX`, `ABOVE_MIN`, `SINGLE_STR`) perform bound pruning and candidate counting in O(1).
- **Fixpoint constraint propagation**:
  1. **Forward checking (naked singles)**: Assigning a cell removes its bit from all row and column peers immediately.
  2. **Inequality arc consistency & peer-pair tightening**: For every `a < b`, `dom[a]` is intersected with `BELOW_MAX[dom[b]]` and `dom[b]` with `ABOVE_MIN[dom[a]]` iteratively until fixpoint, propagating bounds across arbitrarily long inequality chains through empty cells. Same-unit valley (`b > a < c`) and peak (`b < a > c`) patterns tighten `dom[a]` one extra step via `BELOW_MAX2` / `ABOVE_MIN2` when both peer bounds match.
  3. **Dirty-unit hidden singles & completeness check**: Only rows and columns whose domains changed are scanned with bitwise accumulation (`seen_once`, `seen_twice`) to detect missing values immediately and assign any value with only one remaining candidate cell.
  4. **Queue deduplication & bound-change guard**: A 64-bit `in_q` bitmask prevents duplicate stack entries, and non-singleton inequality nodes are re-enqueued only when their `min` or `max` bound changes.
- **MRV search**: Branches on the unassigned cell with the fewest remaining candidates (`> 1`), breaking ties by highest inequality degree.
- **Fast I/O**: Reads raw bytes once, parses via `map(int, data.split())`, and writes the complete ASCII output buffer in one call.

## Usage

### Grader mode

Reads all `*.in` files from `MAKEFUN_INPUT_DIR` (if set and existing) or `/input` (if existing and containing `*.in`), and writes `<name>.out` to `MAKEFUN_OUTPUT_DIR` (or `/output`, created if missing):

```bash
MAKEFUN_INPUT_DIR=/path/to/in MAKEFUN_OUTPUT_DIR=/path/to/out python3 main.py
```

### Local mode (`stdin` -> `stdout`)

If no grader `*.in` files are found, the solver reads from `stdin` and writes to `stdout`:

```bash
python3 main.py < input.in > output.out
```

## Sample

Input:

```text
1
4 6
0 0 0 0
3 0 0 0
4 0 0 0
0 0 0 0
0 0 0 1
0 1 0 2
0 2 0 3
1 2 1 3
2 3 2 2
3 1 3 0
```

Output:

```text
1 2 3 4
3 4 1 2
4 3 2 1
2 1 4 3
```
