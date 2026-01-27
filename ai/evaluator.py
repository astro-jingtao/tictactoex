from core.game import GameResult


class Evaluator:
    def __init__(self, config):
        self.cfg = config

    def evaluate(self, state, root_player):
        if state.result == GameResult.DRAW:
            return self.cfg.DRAW_SCORE

        if state.result == GameResult.WIN_P1:
            return (
                self.cfg.WIN_SCORE
                if root_player == 1
                else self.cfg.LOSE_SCORE
            )

        if state.result == GameResult.WIN_P2:
            return (
                self.cfg.WIN_SCORE
                if root_player == -1
                else self.cfg.LOSE_SCORE
            )

        return self._evaluate_mid(state, root_player)

    def _evaluate_mid(self, state, player):
        board = state.board
        score = 0.0

        for r in range(3):
            for c in range(3):
                cell = board.get(r, c)
                if cell is None:
                    continue

                val = cell.value * self.cfg.PIECE_WEIGHT
                score += val if cell.owner == player else -val

        center = board.get(1, 1)
        if center:
            score += (
                self.cfg.CENTER_BONUS
                if center.owner == player
                else -self.cfg.CENTER_BONUS
            )

        return score
