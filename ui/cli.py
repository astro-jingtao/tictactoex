from core.game import GameResult, PlayResult

def render(game):
    board = game.board
    player = game.current_player
    pieces = sorted(game.pieces[player])

    print("\n============================")
    print(f"当前玩家: {'X' if player == 1 else 'O'}")
    print("可用棋子:", pieces)
    print("\n  0  1  2")

    for i, row in enumerate(board.grid):
        line = []
        for cell in row:
            if cell is None:
                line.append(" . ")
            else:
                mark = "X" if cell.owner == 1 else "O"
                line.append(f"{mark}{cell.value}")
        print(f"{i} " + " ".join(f"{x:>3}" for x in line))

    print("============================\n")


def show_game_result(game):
    result = game.result()

    if result == GameResult.WIN_P1:
        print("🎉 胜者：X")
    elif result == GameResult.WIN_P2:
        print("🎉 胜者：O")
    elif result == GameResult.DRAW:
        print("🤝 平局")


def show_play_result(play_result):
    if play_result == PlayResult.INVALID_PIECE:
        print("❌ 棋子不可用，请重新选择")
    elif play_result == PlayResult.ILLEGAL_MOVE:
        print("❌ 非法落子，请重新选择")
    elif play_result == PlayResult.GAME_OVER:
        print("⚠️ 游戏已结束")
