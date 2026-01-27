from core.game import GameResult

class Evaluator:
    def __init__(self, config):
        self.cfg = config

    def evaluate(self, state, root_player):
        if state.result == GameResult.DRAW:
            return self.cfg.DRAW_SCORE

        if state.result == GameResult.WIN_P1:
            return self.cfg.WIN_SCORE if root_player == 1 else self.cfg.LOSE_SCORE

        if state.result == GameResult.WIN_P2:
            return self.cfg.WIN_SCORE if root_player == -1 else self.cfg.LOSE_SCORE

        return self._evaluate_mid(state, root_player)

    def _evaluate_mid(self, state, player):
        f = state.features()

        score = (
            f["material"]
            * self.cfg.PIECE_WEIGHT
            * player
        )

        if f["center_owner"] != 0:
            score += (
                self.cfg.CENTER_BONUS
                if f["center_owner"] == player
                else -self.cfg.CENTER_BONUS
            )

        return score
