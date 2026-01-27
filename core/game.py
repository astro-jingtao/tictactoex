from typing import Dict
from core.board import Board
from core.pieces import Piece
from core.rules import can_place

class Game:
    def __init__(self):
        self.board = Board()
        self.current_player = 1
        self.pieces: Dict[int, set[int]] = {
            1: set(range(1, 10)),
            -1: set(range(1, 10)),
        }

    def get_state(self):
        """给 AI / UI 使用"""
        return {
            "board": self.board,
            "current_player": self.current_player,
            "remaining_pieces": self.pieces[self.current_player].copy(),
        }

    def legal_moves(self):
        moves = []
        for r in range(3):
            for c in range(3):
                for v in self.pieces[self.current_player]:
                    p = Piece(self.current_player, v)
                    if can_place(self.board, r, c, p):
                        moves.append((r, c, v))
        return moves

    def play(self, r, c, value):
        if value not in self.pieces[self.current_player]:
            raise ValueError("棋子不可用")

        piece = Piece(self.current_player, value)
        if not can_place(self.board, r, c, piece):
            raise ValueError("非法落子")

        self.board.place(r, c, piece)
        self.pieces[self.current_player].remove(value)
        self.current_player *= -1

    def winner(self):
        return self.board.check_winner()
