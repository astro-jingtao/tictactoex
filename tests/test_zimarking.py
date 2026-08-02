"""
solver/zimarking.py 的 pytest 测试。
所有测试 < 1 秒完成。

运行方式: pytest tests/test_zimarking.py -v
"""

import pytest
from core.game import Game, GameResult
from core.pieces import Piece
from core.board import Board
from solver.zimarking import (
    _get_p1_response,
    _make_state_key,
    _legal_moves_for_player,
    _player_has_moves,
    ZiMarkingSolver,
)


# ── helpers ──────────────────────────────────────────────────

def _g(board_cells=None, p1_pieces=None, p2_pieces=None, current=1):
    """快速构造 Game。board_cells: [(r,c,owner,value), ...]"""
    g = Game()
    g.board = Board()
    if board_cells:
        for r, c, owner, value in board_cells:
            g.board.place(r, c, Piece(owner, value))
    if p1_pieces is not None:
        g.pieces[1] = set(p1_pieces)
    if p2_pieces is not None:
        g.pieces[-1] = set(p2_pieces)
    g.current_player = current
    return g


# ═══════════════════════════════════════════════════════════════
# _get_p1_response  — 纯函数，全部瞬间
# ═══════════════════════════════════════════════════════════════

class TestGetP1Response:
    def test_dingfang_b1(self):
        piece, is_hd = _get_p1_response(
            {2,3,4,5,6,7,8,9}, {1,2,3,4,5,6,7,8,9},
            p2_just_played=1, p2_was_unmarked=False)
        assert piece == 2
        assert not is_hd

    def test_dingfang_b8(self):
        piece, is_hd = _get_p1_response(
            {2,3,4,5,6,7,8,9}, {1,2,3,4,5,6,7,8,9},
            p2_just_played=8, p2_was_unmarked=False)
        assert piece == 9
        assert not is_hd

    def test_huandang_b9(self):
        piece, is_hd = _get_p1_response(
            {2,3,4,5,6,7,8,9}, {1,2,3,4,5,6,7,8,9},
            p2_just_played=9, p2_was_unmarked=True)
        assert piece == 9
        assert is_hd

    def test_huandang_after_dingfang(self):
        # a1,a6 已用; b5,b9 已用 → b8(未盯防) 换防，P1-max=9
        piece, is_hd = _get_p1_response(
            {2,3,4,5,7,8,9}, {1,2,3,4,6,7,8},
            p2_just_played=8, p2_was_unmarked=True)
        assert piece == 9
        assert is_hd

    def test_violation_asserts(self):
        with pytest.raises(AssertionError):
            _get_p1_response(
                {3,4,5,6,7,8,9},  # a2 缺失
                {1,2,3,4,5,6,7,8,9},
                p2_just_played=1, p2_was_unmarked=False)


# ═══════════════════════════════════════════════════════════════
# _legal_moves_for_player / _player_has_moves  — 纯 API，瞬间
# ═══════════════════════════════════════════════════════════════

class TestLegalMoves:
    def test_does_not_mutate_current_player(self):
        g = _g([(1,1,1,1)], current=1)
        saved = g.current_player
        _legal_moves_for_player(g, -1)
        assert g.current_player == saved

    def test_p2_has_moves_after_a1(self):
        g = _g([(1,1,1,1)], current=1)
        assert _player_has_moves(g, -1)


# ═══════════════════════════════════════════════════════════════
# _make_state_key  — 瞬间
# ═══════════════════════════════════════════════════════════════

class TestStateKey:
    def test_same_state_same_key(self):
        g1 = _g([(1,1,1,1)], {2,3}, {1,2}, current=-1)
        g2 = _g([(1,1,1,1)], {2,3}, {1,2}, current=-1)
        assert _make_state_key(g1) == _make_state_key(g2)

    def test_different_player_different_key(self):
        assert _make_state_key(_g(current=1)) != _make_state_key(_g(current=-1))

    def test_different_board_different_key(self):
        assert _make_state_key(_g([(1,1,1,1)], current=-1)) != \
               _make_state_key(_g([(0,0,1,1)], current=-1))


# ═══════════════════════════════════════════════════════════════
# 终端检测  — 直接命中终局，瞬间
# ═══════════════════════════════════════════════════════════════

class TestTerminal:
    def test_p1_win_detected_immediately(self):
        g = _g([(0,0,1,1),(0,1,1,2),(0,2,1,3)], current=-1)
        result, _ = ZiMarkingSolver()._search_p2_turn(g)
        assert result == GameResult.WIN_P1

    def test_p2_win_detected_immediately(self):
        g = _g([(0,0,-1,1),(0,1,-1,2),(0,2,-1,3)], current=1)
        s = ZiMarkingSolver()
        result, _ = s._search_p1_response(
            g, p2_last_move=(0,2,3), p2_was_unmarked=False)
        assert result == GameResult.WIN_P2

    def test_both_no_pieces_draw(self):
        g = _g([(0,0,1,1),(0,1,-1,9),(0,2,1,2)],
               p1_pieces=set(), p2_pieces=set(), current=1)
        s = ZiMarkingSolver()
        result, _ = s._search_p1_response(
            g, p2_last_move=(0,1,9), p2_was_unmarked=False)
        assert result == GameResult.DRAW


# ═══════════════════════════════════════════════════════════════
# 盯防 — 各剩 1 子，终局即达
# ═══════════════════════════════════════════════════════════════

class TestDingfang:
    def test_dingfang_then_draw(self):
        """盯防后双方无子 → 平局"""
        g = _g([(1,1,1,1), (0,0,-1,1)],  # a1 + P2刚下b1
               p1_pieces={2}, p2_pieces=set(), current=1)
        s = ZiMarkingSolver()
        result, path = s._search_p1_response(
            g, p2_last_move=(0,0,1), p2_was_unmarked=False)
        assert result == GameResult.DRAW
        assert path[0] == (0, 0, 2)

    def test_board_restored_after_dingfang(self):
        g = _g([(1,1,1,1), (0,0,-1,5)],
               p1_pieces={6}, p2_pieces=set(), current=1)
        s = ZiMarkingSolver()
        s._search_p1_response(g, p2_last_move=(0,0,5), p2_was_unmarked=False)
        assert g.board.get(0, 0).owner == -1
        assert g.board.get(0, 0).value == 5


# ═══════════════════════════════════════════════════════════════
# 换防 — P1 剩 1 子，P2 无子，分支少
# ═══════════════════════════════════════════════════════════════

class TestHuandang:
    def test_huandang_then_draw(self):
        """换防后双方无子 → 平局"""
        g = _g([(1,1,1,1), (0,0,-1,9)],  # a1 + P2刚下b9
               p1_pieces={9}, p2_pieces=set(), current=1)
        s = ZiMarkingSolver()
        result, path = s._search_p1_response(
            g, p2_last_move=(0,0,9), p2_was_unmarked=True)
        assert result == GameResult.DRAW
        assert path[0][2] == 9  # 第一步下 a9


# ═══════════════════════════════════════════════════════════════
# Pass  — 剩 0-1 子，快速终局
# ═══════════════════════════════════════════════════════════════

class TestPass:
    def test_p1_no_pieces_passes_then_draw(self):
        """P1无子→pass, P2有1子→下完→双方无子→DRAW"""
        g = _g([(0,0,1,1), (0,1,-1,9)],
               p1_pieces=set(), p2_pieces={1}, current=1)
        s = ZiMarkingSolver()
        result, _ = s._search_p1_response(
            g, p2_last_move=(0,1,9), p2_was_unmarked=False)
        assert result == GameResult.DRAW

    def test_both_pass_draw(self):
        g = _g([(0,0,1,1)], p1_pieces=set(), p2_pieces=set(), current=1)
        s = ZiMarkingSolver()
        result, _ = s._search_p1_response(
            g, p2_last_move=(0,0,1), p2_was_unmarked=False)
        assert result == GameResult.DRAW


# ═══════════════════════════════════════════════════════════════
# P2 立即可胜  — P2 仅 1 子，瞬间
# ═══════════════════════════════════════════════════════════════

class TestP2ImmediateWin:
    def test_p2_one_move_win(self):
        """P2 一步即可三连 → WIN_P2"""
        g = _g([(0,0,-1,8), (0,1,-1,7), (1,1,1,1)],
               p1_pieces=set(), p2_pieces={9}, current=-1)
        result, _ = ZiMarkingSolver()._search_p2_turn(g)
        # P2 只有 b9，下在 (0,2) 即三连；下别处则 P1 pass → P2 pass → DRAW
        # solver 应找到获胜分支 → WIN_P2
        assert result == GameResult.WIN_P2
