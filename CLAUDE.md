# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the game (CLI, AI vs AI by default)
python main.py
```

No build step, linting, or test suite exists in this project.

## Game Rules (TicTacToe X)

This is **not** standard tic-tac-toe. Key differences:

- 3×3 board, each player owns pieces numbered **1–9**, each usable **once**.
- On your turn, place an unused piece on an empty cell, **or** overwrite an opponent's piece if your piece's value is **strictly greater** than theirs. Overwritten pieces are removed permanently.
- You may **never** overwrite your own piece.
- Standard 3-in-a-row (row, column, diagonal) wins immediately. Piece *value* does not matter for the win check — only *ownership* does.
- A player with no legal moves must pass; if both pass, it's a draw.

## Architecture

```
main.py              → Entry point: creates a Game, wires up players, runs the CLI loop
core/
  pieces.py          → Piece dataclass (owner: ±1, value: 1–9)
  board.py           → Board (3×3 grid, clone, check_winner on rows/cols/diags)
  rules.py           → can_place() — the overwrite rule: empty ok, enemy piece if value > target
  state.py           → GameState snapshot (board, current player, remaining pieces, result)
                       Also provides .hash() (deterministic tuple key for TT) and .features() (material + center for heuristics)
  game.py            → Game orchestrator: legal_moves(), play(), apply_move/undo_move (for search), result()
players/
  human_cli.py       → HumanCLI: reads "r c value" from stdin
ai/
  config.py          → EvalConfig: static scores (WIN=1000, DRAW=0, piece weight, center bonus)
  evaluator.py       → Evaluator: evaluates a GameState into a numeric score for a given root player
  minimax.py         → MinimaxAI: recursive minimax search to a fixed depth
  alphabeta.py       → AlphaBetaAI (extends MinimaxAI): alpha-beta pruning
                       IterativeDeepeningAlphaBetaAI (extends AlphaBetaAI): adds iterative deepening,
                         a per-session in-memory transposition table, a persistent SQLite global TT,
                         PV move ordering, and TT-guided move ordering
  move_ordering.py   → order_moves(): heuristic move ordering (overwrite > high value > center > corner)
                         without apply/undo — pure structural scoring, O(N)
  global_tt.py       → GlobalTranspositionTable: SQLite-backed persistent TT with an in-memory LRU cache,
                         thread-safe
ui/
  cli.py             → Terminal rendering: board grid, game result, move error messages
```

## Key Design Patterns

### Search uses mutable Game + undo, not copying

The AI search functions use `game.apply_move(r, c, v)` which mutates the board in place and returns an `undo` tuple `(prev_piece, value)`. After the recursive call, `game.undo_move(r, c, *undo)` restores the state. This avoids allocating a new Game object per node. `GameState` (via `game.get_state()`) provides an immutable snapshot only when needed (evaluation, TT key).

### Player encoding

Players are `1` (P1 / X) and `-1` (P2 / O). The current player toggles via `self.current_player *= -1`. Scoring functions multiply by the player constant to flip sign as needed.

### AI class hierarchy

```
MinimaxAI
  └─ AlphaBetaAI          (overrides _minimax with alpha-beta, adds move ordering)
       └─ IterativeDeepeningAlphaBetaAI  (overrides get_move for IDS + TT)
```

All AIs expose the same `get_move(game) → (r, c, v)` interface.

### Transposition Table

`IterativeDeepeningAlphaBetaAI` uses two TTs:
1. **In-memory** `self.tt` (dict): lives for one `get_move()` call, cache hit when `entry.depth >= current_depth`.
2. **Global SQLite** `GlobalTranspositionTable`: persists across runs in `global_tt.sqlite`. Only EXACT entries with depth ≥ 2 are written.

TT entries store `{value, depth, flag, best_move}` where flag is `EXACT`, `LOWER` (fail-soft lower bound), or `UPPER` (fail-soft upper bound).

### Move ordering

`order_moves()` scores moves heuristically without simulating them — overwrite captures (+1000), piece value (+10×), center (+50), corners (+10). MAX layers sort descending, MIN layers sort ascending. The iterative deepener additionally places the previous iteration's PV move first.
