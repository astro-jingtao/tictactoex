def render(game):
    board = game.board
    player = game.current_player
    pieces = sorted(game.pieces[player])
    opp_pieces = sorted(game.pieces[-player])

    print("\n============================")
    print(f"当前玩家: {'X' if player == 1 else 'O'}")
    print("可用棋子:", pieces)
    print("对方可用棋子：", opp_pieces)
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
