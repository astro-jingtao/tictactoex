import math
import copy

from core.game import GameResult

class MinimaxAI:
    def __init__(self, evaluator, depth=3):
        self.depth = depth
        self.evaluator = evaluator

    def get_move(self, game):
        root_player = game.current_player
        best_score = -math.inf
        best_move = None

        for move in game.legal_moves():
            sim = self._clone_game(game)
            sim.play(*move)
            score = self._minimax(sim, self.depth - 1, False, root_player)

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def _minimax(self, game, depth, maximizing, root_player):
        state = game.get_state()

        if depth == 0 or state.result != GameResult.ONGOING:
            return self.evaluator.evaluate(state, root_player)

        moves = game.legal_moves()
        if not moves:
            return 0

        if maximizing:
            value = -math.inf
            for move in moves:
                sim = self._clone_game(game)
                sim.play(*move)
                value = max(
                    value,
                    self._minimax(sim, depth - 1, False, root_player),
                )
            return value
        else:
            value = math.inf
            for move in moves:
                sim = self._clone_game(game)
                sim.play(*move)
                value = min(
                    value,
                    self._minimax(sim, depth - 1, True, root_player),
                )
            return value

    def _clone_game(self, game):
        new = copy.copy(game)
        new.board = game.board.clone()
        new.pieces = {
            1: game.pieces[1].copy(),
            -1: game.pieces[-1].copy(),
        }
        return new
