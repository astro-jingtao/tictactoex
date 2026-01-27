class GameState:
    """
    只读状态视图
    给 AI / ML / GUI 用
    """

    def __init__(self, board, current_player, pieces, result):
        self.board = board
        self.current_player = current_player
        self.pieces = pieces
        self.result = result
