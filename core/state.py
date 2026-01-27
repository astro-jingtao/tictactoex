class GameState:
    """
    只读状态视图
    给 AI / ML / GUI 用
    """

    def __init__(self, board, current_player, pieces):
        self.board = board
        self.current_player = current_player
        self.pieces = pieces

    def winner(self):
        return self.board.check_winner()
