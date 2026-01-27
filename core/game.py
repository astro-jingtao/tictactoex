from typing import Dict
from core.board import Board
from core.pieces import Piece
from core.rules import can_place
from core.state import GameState


class PlayResult:
    OK = "ok"
    INVALID_PIECE = "invalid_piece"
    ILLEGAL_MOVE = "illegal_move"
    GAME_OVER = "game_over"

class GameResult:
    ONGOING = "ongoing"
    WIN_P1 = "win_p1"
    WIN_P2 = "win_p2"
    DRAW = "draw"


class Game:

    def __init__(self):
        self.board = Board()
        self.current_player = 1
        self.pieces: Dict[int, set[int]] = {
            1: set(range(1, 10)),
            -1: set(range(1, 10)),
        }

    def get_state(self):
        return GameState(
            board=self.board,
            current_player=self.current_player,
            pieces={
                1: self.pieces[1].copy(),
                -1: self.pieces[-1].copy(),
            },
            result=self.result(),
        )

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
        if self.result() != GameResult.ONGOING:
            return PlayResult.GAME_OVER

        if value not in self.pieces[self.current_player]:
            return PlayResult.INVALID_PIECE

        piece = Piece(self.current_player, value)

        if not can_place(self.board, r, c, piece):
            return PlayResult.ILLEGAL_MOVE

        self.board.place(r, c, piece)
        self.pieces[self.current_player].remove(value)
        self.current_player *= -1
        return PlayResult.OK

    def winner(self):
        return self.board.check_winner()

    def result(self):
        winner = self.winner()
        if winner == 1:
            return GameResult.WIN_P1
        if winner == -1:
            return GameResult.WIN_P2

        # 无赢家，但无合法落子 → 平局
        if not self.legal_moves():
            return GameResult.DRAW

        return GameResult.ONGOING

    def apply_move(self, r, c, value):
        """
        返回撤销所需的信息
        """
        prev_piece = self.board.get(r, c)
        piece = Piece(self.current_player, value)

        self.board.place(r, c, piece)
        self.pieces[self.current_player].remove(value)
        self.current_player *= -1

        return prev_piece, value


    def undo_move(self, r, c, prev_piece, value):
        self.current_player *= -1
        self.board.place(r, c, prev_piece)
        self.pieces[self.current_player].add(value)