from typing import Optional, List
from core.pieces import Piece

class Board:
    SIZE = 3

    def __init__(self):
        self.grid: List[List[Optional[Piece]]] = [
            [None] * self.SIZE for _ in range(self.SIZE)
        ]

    def clone(self):
        new = Board()
        new.grid = [row[:] for row in self.grid]
        return new

    def get(self, r, c):
        return self.grid[r][c]

    def place(self, r, c, piece: Piece):
        self.grid[r][c] = piece

    def is_full(self):
        return all(all(cell is not None for cell in row) for row in self.grid)

    def check_winner(self):
        lines = []

        g = self.grid
        lines.extend(g)  # rows
        lines.extend([[g[r][c] for r in range(3)] for c in range(3)])  # cols
        lines.append([g[i][i] for i in range(3)])
        lines.append([g[i][2 - i] for i in range(3)])

        for line in lines:
            if line[0] and all(
                cell and cell.owner == line[0].owner for cell in line
            ):
                return line[0].owner
        return None
