from dataclasses import dataclass

@dataclass(frozen=True)
class Piece:
    owner: int   # 1 or -1
    value: int   # 1~9