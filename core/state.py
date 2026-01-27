class GameState:

    def __init__(self, board, current_player, pieces, result):
        self.board = board
        self.current_player = current_player
        self.pieces = pieces
        self.result = result

        self._features = None  # lazy cache

    def features(self):
        if self._features is None:
            self._features = self._extract_features()
        return self._features

    def _extract_features(self):
        score_sum = 0
        center = self.board.get(1, 1)

        for r in range(3):
            for c in range(3):
                cell = self.board.get(r, c)
                if cell:
                    score_sum += cell.owner * cell.value

        return {
            "material": score_sum,
            "center_owner": center.owner if center else 0,
        }
