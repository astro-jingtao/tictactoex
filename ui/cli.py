def render(board):
    print("\n  0 1 2")
    for i, row in enumerate(board.grid):
        line = []
        for cell in row:
            if cell is None:
                line.append(".")
            else:
                mark = "X" if cell.owner == 1 else "O"
                line.append(f"{mark}{cell.value}")
        print(f"{i} " + " ".join(f"{x:>2}" for x in line))
    print()
