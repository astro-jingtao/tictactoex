class GameState:

    def __init__(self, board, current_player, pieces, result):
        self.board = board
        self.current_player = current_player
        self.pieces = pieces
        self.result = result

        self._features = None  # lazy cache
        self._hash = None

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

    # ======================================================
    # Transposition Table key
    # ======================================================
    def hash(self):
        """
        Return a hashable key representing the full game state.

        This key is used by Transposition Table and MUST uniquely
        identify a position:
        - board configuration
        - current player
        - remaining pieces of both players
        """
        if self._hash is None:
            self._hash = self._compute_hash()
        return self._hash

    def _compute_hash(self):
        # --------- board encoding ----------
        board_repr = []

        for r in range(3):
            for c in range(3):
                cell = self.board.get(r, c)
                if cell is None:
                    board_repr.append((0, 0))
                else:
                    board_repr.append((cell.owner, cell.value))

        board_repr = tuple(board_repr)

        # --------- remaining pieces ----------
        # 必须排序，保证确定性
        p1_pieces = tuple(sorted(self.pieces[1]))
        p2_pieces = tuple(sorted(self.pieces[-1]))

        # --------- full state ----------
        return (
            board_repr,
            self.current_player,
            p1_pieces,
            p2_pieces,
        )
