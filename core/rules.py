from core.pieces import Piece
from core.board import Board

def can_place(board: Board, r, c, piece: Piece) -> bool:
    target = board.get(r, c)

    if target is None:
        return True

    if target.owner == piece.owner:
        return False

    return piece.value > target.value
