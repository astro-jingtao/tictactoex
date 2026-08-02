"""
子盯子策略约束下的博弈树搜索。

验证先手（P1）在 "子盯子" 策略框架下是否必不败。

策略规则（来自 .my_notes/搜索先手必不败.md）：
1. 开局：P1 下 a1（值=1）到某个位置
2. 盯防：P2 下 bi（非最大剩余子）时，P1 用 a_{i+1} 在同一格覆盖
3. 换防：P2 下 b_max（当前最大剩余子，即"未被盯防"的子）时，
   P1 下自己的最大剩余子到任意合法位置
"""

from __future__ import annotations

import json
import os
import time
from typing import Dict, Optional, Tuple, List

from core.game import Game, GameResult


def _legal_moves_for_player(game: Game, player: int) -> List[Tuple[int, int, int]]:
    """计算指定玩家的合法走法。临时切换 current_player。"""
    saved = game.current_player
    game.current_player = player
    moves = game.legal_moves()
    game.current_player = saved
    return moves


def _player_has_moves(game: Game, player: int) -> bool:
    return bool(_legal_moves_for_player(game, player))


# ============================================================
# 状态键（用于 TT）
# ============================================================

def _make_state_key(game: Game) -> tuple:
    """为当前局面构建 TT 键。包含棋盘、当前玩家、双方剩余子。"""
    board = tuple(
        (game.board.get(r, c).owner, game.board.get(r, c).value)
        if game.board.get(r, c) else (0, 0)
        for r in range(3) for c in range(3)
    )
    p1 = tuple(sorted(game.pieces[1]))
    p2 = tuple(sorted(game.pieces[-1]))
    return (board, game.current_player, p1, p2)


def _serialize_key(key: tuple) -> str:
    """将 TT key tuple 序列化为紧凑字符串，JSON 友好。"""
    board, player, p1, p2 = key
    cells = []
    for owner, value in board:
        cells.append(f"{owner}_{value}")
    board_str = ",".join(cells)
    p1_str = ",".join(str(v) for v in p1)
    p2_str = ",".join(str(v) for v in p2)
    return f"{board_str}|{player}|{p1_str}|{p2_str}"


# ============================================================
# 子盯子策略核心逻辑
# ============================================================

def _get_p1_response(
    p1_remaining: set,
    p2_remaining: set,
    p2_just_played: int,
    p2_was_unmarked: bool,
) -> Tuple[int, bool]:
    """
    根据策略确定 P1 的回应棋子。

    参数
    ----------
    p1_remaining : P1 剩余棋子（P2 走子后）
    p2_remaining : P2 剩余棋子（P2 走子后）
    p2_just_played : P2 刚下的棋子值
    p2_was_unmarked : 该棋子在下之前是否为"未被盯防"的最大子

    返回
    ----------
    (p1_piece_value, is_huanfang)
    """
    if p2_was_unmarked:
        # 换防：P1 下自己的最大剩余子
        p1_piece = max(p1_remaining)
        return p1_piece, True
    else:
        # 盯防：P1 下 v+1
        p1_piece = p2_just_played + 1
        assert p1_piece in p1_remaining, (
            f"[策略违反] P2 下了 {p2_just_played}（盯防），"
            f"P1 应用 {p1_piece} 覆盖，但 {p1_piece} 不在 P1 剩余子中。\n"
            f"  P1 剩余: {sorted(p1_remaining)}\n"
            f"  P2 剩余: {sorted(p2_remaining)}"
        )
        return p1_piece, False


# ============================================================
# P2 走法排序（子盯子策略专用）
# ============================================================

def _order_p2_moves(moves: List[Tuple[int, int, int]],
                     p2_unmarked: int) -> List[Tuple[int, int, int]]:
    """
    P2 走法排序：优先尝试对 P1 策略最有威胁的走法。

    优先级（从高到低）：
    1. 换防（unmarked piece）—— P2 的永久子，唯一能积累三连的
    2. 盯防 — 立即可被 P1 覆盖，威胁小
    每组内：位置（中心 > 角 > 边）> 大子优先
    """
    def _score(move: Tuple[int, int, int]) -> int:
        r, c, v = move
        s = 0
        # 换防最高权重
        if v == p2_unmarked:
            s += 10000
        # 位置
        if (r, c) == (1, 1):
            s += 100
        elif (r, c) in [(0, 0), (0, 2), (2, 0), (2, 2)]:
            s += 50
        # 大子略优先
        s += v
        return s

    return sorted(moves, key=_score, reverse=True)


# ============================================================
# 主求解器
# ============================================================

class ZiMarkingSolver:
    """子盯子策略求解器。"""

    def __init__(self, report_interval: int = 50_000):
        self.tt: Dict[tuple, Tuple[GameResult, Optional[Tuple],
                                    Optional[List[Tuple]]]] = {}
        # key → (result, best_move, proof_path)
        # proof_path: 从该局面到终局的完整走子序列（仅 WIN 态有效）
        self.nodes = 0
        self.paths = 0      # 完整路径（到达终局）计数
        self.tt_hits = 0
        self.start_time = 0.0
        self.report_interval = report_interval
        self._last_report = 0  # 上次报告时的 node 数

    # ----------------------------------------------------------
    # 公开入口
    # ----------------------------------------------------------

    def _report_progress(self):
        """每隔 report_interval 个节点输出一次进度。"""
        if self.nodes - self._last_report < self.report_interval:
            return
        self._last_report = self.nodes
        elapsed = time.time() - self.start_time
        rate = self.nodes / elapsed if elapsed > 0 else 0
        print(
            f"  [进度] 节点: {self.nodes:>10,}  |  "
            f"路径: {self.paths:>10,}  |  "
            f"TT: {len(self.tt):>9,}  |  "
            f"命中: {self.tt_hits:>9,}  |  "
            f"耗时: {elapsed:>7.1f}s  |  "
            f"速率: {rate:>8,.0f} n/s"
        )

    def _leaf_result(self, result: GameResult) -> Tuple[GameResult, List]:
        """记录一条到达终局的路径，返回 (result, [])。"""
        self.paths += 1
        return result, []

    # ----------------------------------------------------------
    # 公开入口
    # ----------------------------------------------------------

    def solve(self) -> Tuple[bool, Optional[List[Tuple]], dict]:
        """
        从初始空棋盘开始搜索。

        返回
        ----------
        (p1_not_losing, best_line, stats)
        - p1_not_losing : P1 是否必不败
        - best_line     : 一条不输的策略线（若存在）
        - stats         : 统计信息字典
        """
        game = Game()
        self.nodes = 0
        self.paths = 0
        self.tt_hits = 0
        self._last_report = 0
        self.start_time = time.time()

        # P1 先手第一步：a1=1 可以下在任意空位（全部 9 个位置）
        a1_moves = [
            (r, c, v) for (r, c, v) in game.legal_moves() if v == 1
        ]

        print(f"[开局] P1 a1 候选位置: {len(a1_moves)} 个")
        for r, c, _ in a1_moves:
            print(f"  → ({r}, {c})")

        best_for_p1 = GameResult.WIN_P2  # 最坏情况
        best_line = None

        for idx, move in enumerate(a1_moves):
            r, c, v = move
            print(f"\n[搜索] 尝试 a1 @ ({r},{c})  [{idx+1}/{len(a1_moves)}]")

            undo = game.apply_move(r, c, v)
            sub_nodes_before = self.nodes

            sub_result, sub_line = self._search_p2_turn(game)

            game.undo_move(r, c, *undo)

            delta = self.nodes - sub_nodes_before
            result_name = {GameResult.WIN_P1: "P1胜", GameResult.DRAW: "平局",
                           GameResult.WIN_P2: "P2胜"}[sub_result]
            print(f"  结果: {result_name}  |  新访问节点: {delta}")

            if sub_result == GameResult.WIN_P1:
                best_for_p1 = GameResult.WIN_P1
                best_line = [move] + (sub_line or [])
                break
            elif sub_result == GameResult.DRAW:
                best_for_p1 = GameResult.DRAW
                best_line = [move] + (sub_line or [])
            else:
                # P2 wins → 记录破防线，继续试其他 a1
                if best_line is None:
                    best_line = [move] + (sub_line or [])

        elapsed = time.time() - self.start_time
        stats = {
            "elapsed_sec": elapsed,
            "nodes": self.nodes,
            "paths": self.paths,
            "tt_hits": self.tt_hits,
            "tt_size": len(self.tt),
            "p1_not_losing": best_for_p1 != GameResult.WIN_P2,
            "result": best_for_p1,
        }

        # 导出 TT
        tt_path = f"results/tt_{time.strftime('%Y%m%d_%H%M%S')}.json"
        os.makedirs("results", exist_ok=True)
        self._export_tt(tt_path)

        # 从 TT 回溯完整路径
        if best_line:
            # best_line 已经有 a1，后面从 TT 补全
            full_line = list(best_line[:1])  # a1
            # 应用 a1，然后从 TT 回溯
            g2 = Game()
            a1_move = best_line[0]
            g2.apply_move(a1_move[0], a1_move[1], a1_move[2])
            rest = self._reconstruct_path(g2)
            full_line.extend(rest)
            self._save_result(full_line, best_for_p1, stats)
            best_line = full_line

        return best_for_p1 != GameResult.WIN_P2, best_line, stats

    # ----------------------------------------------------------
    # TT 导出
    # ----------------------------------------------------------

    def _export_tt(self, path: str):
        """将 TT 导出为 JSON，供交互式可视化使用。"""
        data = {}
        for key, (result, best_move, _proof) in self.tt.items():
            str_key = _serialize_key(key)
            data[str_key] = {
                "r": result,
                "m": list(best_move) if best_move else None,
            }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        print(f"[TT导出] {len(data):,} 条记录 → {path}")

    # ----------------------------------------------------------
    # 路径回溯
    # ----------------------------------------------------------

    def _reconstruct_path(self, game: Game) -> List[Tuple]:
        """沿 TT 中存储的 proof_path 回溯完整走子序列。"""
        g = Game()
        g.board = game.board.clone()
        g.pieces[1] = game.pieces[1].copy()
        g.pieces[-1] = game.pieces[-1].copy()
        g.current_player = game.current_player

        path = []
        for _ in range(36):  # 安全上限
            key = _make_state_key(g)
            if key not in self.tt:
                break
            _result, best_move, proof = self.tt[key]

            if proof:
                # WIN 态：直接用存储的 proof path
                path.extend(proof)
                break

            if best_move is None:
                break
            path.append(best_move)
            g.apply_move(*best_move)

            if g.board.check_winner() is not None:
                break
            if not g.pieces[1] and not g.pieces[-1]:
                break

        return path

    # ----------------------------------------------------------
    # 结果保存
    # ----------------------------------------------------------

    def _save_result(self, line: List[Tuple], result: GameResult,
                     stats: dict):
        """将搜索到的对局序列标注类型并保存为 JSON。"""
        os.makedirs("results", exist_ok=True)

        # 回放对局，标注每步类型
        g = Game()
        annotated = []
        p2_last_r = p2_last_c = None

        for i, (r, c, v) in enumerate(line):
            ply = i + 1
            if ply % 2 == 1:  # P1 的回合
                player = "P1"
                if ply == 1:
                    mtype = "开局"
                else:
                    # P1 是否在 P2 刚下的位置覆盖？→ 盯防，否则换防/自由
                    if r == p2_last_r and c == p2_last_c:
                        mtype = "盯防"
                    elif v == max(g.pieces[1]) and v > 1:
                        mtype = "换防"
                    else:
                        mtype = "自由"
            else:  # P2 的回合
                player = "P2"
                p2_remaining_before = g.pieces[-1] | {v}
                p2_unmarked = max(p2_remaining_before)
                mtype = "换防" if v == p2_unmarked else "盯防"
                p2_last_r, p2_last_c = r, c

            annotated.append({
                "ply": ply, "player": player, "r": r, "c": c,
                "v": v, "type": mtype,
            })

            g.apply_move(r, c, v)

        data = {
            "result": result,
            "p1_strategy": "子盯子",
            "a1_position": list(line[0][:2]) if line else None,
            "total_moves": len(line),
            "stats": stats,
            "moves": annotated,
        }

        path = f"results/result_{time.strftime('%Y%m%d_%H%M%S')}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"\n[结果] 已保存到 {path}")

    # ----------------------------------------------------------
    # P2 回合搜索（对抗性，无约束）
    # ----------------------------------------------------------

    def _search_p2_turn(self, game: Game) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """
        P2 回合：对抗性搜索所有合法走法。
        返回 (P1视角的博弈结果, 子路径)。
        """
        # 终端检测（含 winner check）
        winner = game.board.check_winner()
        if winner == 1:
            return self._leaf_result(GameResult.WIN_P1)
        if winner == -1:
            return self._leaf_result(GameResult.WIN_P2)

        self.nodes += 1
        self._report_progress()

        # TT 查询
        key = _make_state_key(game)
        if key in self.tt:
            self.tt_hits += 1
            result, bm, proof = self.tt[key]
            # WIN 态返回存储的 proof path；非 WIN 态返回 best_move
            return result, proof if proof else ([bm] if bm else None)

        # P2 当前未被盯防的子 = 最大剩余子
        p2_remaining = game.pieces[-1]
        p2_unmarked = max(p2_remaining) if p2_remaining else None

        # 生成 P2 走法
        moves = _legal_moves_for_player(game, -1)

        if not moves:
            # P2 无法走子 → pass，轮到 P1 自由走子
            return self._search_p1_free_turn(game)

        moves = _order_p2_moves(moves, p2_unmarked)

        best_result = GameResult.WIN_P1
        best_move = None
        best_path = None

        for move in moves:
            r, c, v = move
            was_unmarked = (v == p2_unmarked)

            undo = game.apply_move(r, c, v)

            # P1 回应
            sub_result, sub_path = self._search_p1_response(
                game, p2_last_move=(r, c, v),
                p2_was_unmarked=was_unmarked,
            )

            _rr, _cc, _ = move
            game.undo_move(_rr, _cc, *undo)

            # P2 视角：选对 P1 最不利的结果
            if sub_result == GameResult.WIN_P2:
                # P2 找到必胜走法 → 存完整 proof path
                proof = [move] + (sub_path or [])
                self.tt[key] = (GameResult.WIN_P2, move, proof)
                return GameResult.WIN_P2, proof
            elif sub_result == GameResult.DRAW:
                best_result = GameResult.DRAW
                best_move = move
                best_path = [move] + (sub_path or [])
            # WIN_P1：P2 不会主动选，除非没别的选择

        self.tt[key] = (best_result, best_move, None)
        return best_result, best_path

    # ----------------------------------------------------------
    # P1 回合搜索（策略约束）
    # ----------------------------------------------------------

    def _search_p1_response(
        self,
        game: Game,
        p2_last_move: Tuple[int, int, int],
        p2_was_unmarked: bool,
    ) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """
        P1 回应 P2 的走法。策略约束选子，仅搜索选位。

        参数
        ----------
        game        : 当前局面（P1 回合）
        p2_last_move: P2 刚下的 (r, c, value)
        p2_was_unmarked: 该子在下之前是否为未盯防子
        """
        # 终端检测（只查 winner，pass 在下面处理）
        winner = game.board.check_winner()
        if winner == 1:
            return self._leaf_result(GameResult.WIN_P1)
        if winner == -1:
            return self._leaf_result(GameResult.WIN_P2)

        self.nodes += 1
        self._report_progress()

        p1_remaining = game.pieces[1]
        p2_remaining = game.pieces[-1]

        # P1 没有剩余子 → pass，轮到 P2
        if not p1_remaining:
            return self._do_p1_pass(game)

        # P1 有剩余子但当前无合法走子 → pass，轮到 P2
        if not _player_has_moves(game, 1):
            return self._do_p1_pass(game)

        # 根据策略确定 P1 应下的子
        p2_r, p2_c, p2_v = p2_last_move
        p1_piece, is_huanfang = _get_p1_response(
            p1_remaining, p2_remaining, p2_v, p2_was_unmarked
        )

        if is_huanfang:
            # 换防：P1 下最大剩余子到任意合法位置
            return self._search_huanfang(game, p1_piece)
        else:
            # 盯防：P1 在 P2 刚下的位置覆盖
            return self._search_dingfang(game, p2_r, p2_c, p1_piece)

    # ----------------------------------------------------------
    # P1 自由走子（P2 pass 后，无策略约束）
    # ----------------------------------------------------------

    def _search_p1_free_turn(
        self, game: Game
    ) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """P2 已 pass，P1 自由走子（任意剩余子、任意合法位置）。"""
        winner = game.board.check_winner()
        if winner == 1:
            return self._leaf_result(GameResult.WIN_P1)
        if winner == -1:
            return self._leaf_result(GameResult.WIN_P2)

        self.nodes += 1
        self._report_progress()

        p1_moves = _legal_moves_for_player(game, 1)
        if not p1_moves:
            # P1 也无法走 → 双方 pass，平局
            p2_can = _player_has_moves(game, -1)
            if not p2_can:
                return self._leaf_result(GameResult.DRAW)
            # P1 pass，P2 继续
            return self._do_p1_pass(game)

        # P1 自由选择：只要有一条路不败即可
        best_for_p1 = GameResult.WIN_P2
        best_path = None

        for move in p1_moves:
            undo = game.apply_move(*move)
            sub_result, sub_path = self._search_p2_turn(game)
            game.undo_move(move[0], move[1], *undo)

            child_path = [move] + (sub_path or [])

            if sub_result == GameResult.WIN_P1:
                return GameResult.WIN_P1, child_path
            elif sub_result == GameResult.DRAW:
                best_for_p1 = GameResult.DRAW
                best_path = child_path
            else:  # WIN_P2
                if best_for_p1 == GameResult.WIN_P2 and best_path is None:
                    best_path = child_path

        return best_for_p1, best_path

    # ----------------------------------------------------------
    # 换防搜索
    # ----------------------------------------------------------

    def _search_huanfang(
        self, game: Game, p1_piece: int
    ) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """换防：P1 下 p1_piece 到任意合法位置。"""
        best_for_p1 = GameResult.WIN_P2  # 最差
        best_path = None

        # 生成所有可以下 p1_piece 的位置
        candidate_moves = []
        for r in range(3):
            for c in range(3):
                target = game.board.get(r, c)
                if target is None:
                    candidate_moves.append((r, c))
                elif target.owner == -1 and p1_piece > target.value:
                    candidate_moves.append((r, c))
                # target.owner == 1: 不能下（不能覆盖己方）

        # 排序：优先空位 > 覆盖低位 P2 子
        def _move_score(m):
            target = game.board.get(m[0], m[1])
            if target is None:
                return 0
            return target.value  # 覆盖值越小的 P2 子越好
        candidate_moves.sort(key=_move_score)

        for r, c in candidate_moves:
            undo = game.apply_move(r, c, p1_piece)

            sub_result, sub_path = self._search_p2_turn(game)

            _ = game.undo_move(r, c, *undo)

            child_path = [(r, c, p1_piece)] + (sub_path or [])

            if sub_result == GameResult.WIN_P1:
                self.tt[_make_state_key(game)] = (GameResult.WIN_P1, (r, c, p1_piece), child_path)
                return GameResult.WIN_P1, child_path
            elif sub_result == GameResult.DRAW:
                best_for_p1 = GameResult.DRAW
                best_path = child_path
            else:  # WIN_P2
                if best_for_p1 == GameResult.WIN_P2:
                    # 保留第一个 P2 获胜路径作为反例
                    best_path = child_path

        return best_for_p1, best_path

    # ----------------------------------------------------------
    # 盯防
    # ----------------------------------------------------------

    def _search_dingfang(
        self, game: Game, r: int, c: int, p1_piece: int
    ) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """盯防：P1 在 (r,c) 下 p1_piece 覆盖 P2 的子。"""
        # 验证合法性
        target = game.board.get(r, c)
        assert target is not None and target.owner == -1, (
            f"[盯防错误] 位置 ({r},{c}) 不是 P2 棋子（{target}）"
        )
        assert p1_piece > target.value, (
            f"[盯防错误] P1 棋子 {p1_piece} 不大于目标 {target.value}"
        )

        undo = game.apply_move(r, c, p1_piece)

        sub_result, sub_path = self._search_p2_turn(game)

        game.undo_move(r, c, *undo)

        return sub_result, [(r, c, p1_piece)] + (sub_path or [])

    # ----------------------------------------------------------
    # P1 pass 处理
    # ----------------------------------------------------------

    def _do_p1_pass(
        self, game: Game
    ) -> Tuple[GameResult, Optional[List[Tuple]]]:
        """
        P1 无法走子（无剩余子/无合法位置）。
        切换到 P2 回合继续搜索。
        """
        # 检查 P2 是否还能走
        if not _player_has_moves(game, -1):
            return self._leaf_result(GameResult.DRAW)

        # P1 跳过，轮到 P2
        saved = game.current_player
        game.current_player = -1  # 切换到 P2
        result, path = self._search_p2_turn(game)
        game.current_player = saved  # 恢复
        return result, path


# ============================================================
# 对称性约简：P1 第一步
# ============================================================

def _canonicalize_first_moves(
    moves: List[Tuple[int, int, int]]
) -> List[Tuple[int, int, int]]:
    """
    D4 对称性约简 P1 第一步 a1。
    仅保留中心、一个角、一个边。
    """
    # 中心
    center = [(1, 1, 1)]
    # 角（任取一个代表）
    corner = [(0, 0, 1)]
    # 边（任取一个代表）
    edge = [(0, 1, 1)]

    result = []
    for m in center + corner + edge:
        if m in moves:
            result.append(m)
    return result


# ============================================================
# 命令行入口
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  子盯子策略求解器 — 先手必不败验证")
    print("=" * 60)

    solver = ZiMarkingSolver()
    is_not_losing, line, stats = solver.solve()

    print("\n" + "=" * 60)
    print("  结果")
    print("=" * 60)
    print(f"  先手必不败: {'✅ 是' if is_not_losing else '❌ 否'}")
    print(f"  博弈值:     {stats['result']}")
    print(f"  耗时:       {stats['elapsed_sec']:.2f} 秒")
    print(f"  搜索节点:   {stats['nodes']:,}")
    print(f"  完整路径:   {stats['paths']:,}")
    print(f"  TT 命中:    {stats['tt_hits']:,}")
    print(f"  TT 大小:    {stats['tt_size']:,}")

    if line:
        print(f"\n  策略线 ({len(line)} 步):")
        for i, m in enumerate(line[:12]):  # 只显示前几步
            print(f"    {i+1}. {'P1' if i % 2 == 0 else 'P2'}: "
                  f"({m[0]},{m[1]}) v={m[2]}")
        if len(line) > 12:
            print(f"    ... （共 {len(line)} 步）")
