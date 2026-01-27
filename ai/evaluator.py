class Evaluator:
    def __init__(self, config):
        self.cfg = config

    def evaluate(self, state, root_player):
        winner = state.winner()
        if winner is not None:
            if winner == root_player:
                return self.cfg.WIN_SCORE
            else:
                return self.cfg.LOSE_SCORE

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
