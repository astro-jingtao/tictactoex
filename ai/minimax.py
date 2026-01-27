import math
import copy

from core.game import Game, GameResult

class MinimaxAI:
    def __init__(self, evaluator, depth=3):
        self.depth = depth
        self.evaluator = evaluator

    def get_move(self, game: Game):
        root = game.current_player
        best_score = -math.inf
        best_move = None

        for move in game.legal_moves():
            undo = game.apply_move(*move)
            score = self._minimax(game, self.depth - 1, False, root)
            _r, _c, _ = move
            game.undo_move(_r, _c, *undo)

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def _minimax(self, game, depth, maximizing, root_player):
        state = game.get_state()
        if depth == 0 or state.result != GameResult.ONGOING:
            return self.evaluator.evaluate(state, root_player)

        moves = game.legal_moves()

        if maximizing:
            best = -math.inf
            for move in moves:
                undo = game.apply_move(*move)
                best = max(
                    best,
                    self._minimax(game, depth - 1, False, root_player),
                )
                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)
            return best
        else:
            best = math.inf
            for move in moves:
                undo = game.apply_move(*move)
                best = min(
                    best,
                    self._minimax(game, depth - 1, True, root_player),
                )
                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)
            return best

