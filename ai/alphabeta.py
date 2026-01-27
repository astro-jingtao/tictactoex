import math

from matplotlib.pyplot import flag

from ai.minimax import MinimaxAI
from ai.move_ordering import order_moves
from core.game import GameResult
from ai.global_tt import GlobalTranspositionTable


class AlphaBetaAI(MinimaxAI):
    """
    Alpha-Beta 剪枝版本的 Minimax AI

    设计原则：
    - 继承 MinimaxAI
    - 不改 get_move
    - 只复写 _minimax
    - 对外接口完全兼容
    """

    def _minimax(
        self,
        game,
        depth,
        maximizing,
        root_player,
        alpha=-math.inf,
        beta=math.inf,
    ):
        """
        Minimax with Alpha-Beta pruning

        Parameters
        ----------
        game : Game
            当前游戏对象（已包含当前局面）
        depth : int
            剩余搜索深度
        maximizing : bool
            当前层是否为“最大化层”
            - True  : root_player 的回合
            - False : 对手的回合
        root_player : int
            搜索根节点的玩家（1 或 -1）
        alpha : float
            当前路径上，MAX 玩家已知的“下界”（最好能保证的分数）
        beta : float
            当前路径上，MIN 玩家已知的“上界”（最坏也不会超过的分数）
        """

        # --------- 终止条件 ---------
        state = game.get_state()

        # 1. 到达最大深度
        # 2. 游戏已结束（胜 / 负 / 平）
        # → 直接评估当前局面
        if depth == 0 or state.result != GameResult.ONGOING:
            return self.evaluator.evaluate(state, root_player)

        # 获取所有合法走法
        # moves = game.legal_moves()
        moves = order_moves(
            game,
            game.legal_moves(),
            maximizing,
        )

        # --------- MAX 层（root_player 行动） ---------
        if maximizing:
            value = -math.inf

            for move in moves:
                # 执行动作（原地修改 game）
                undo = game.apply_move(*move)

                # 递归搜索下一层（切换为 MIN 层）
                value = max(
                    value,
                    self._minimax(
                        game,
                        depth - 1,
                        False,
                        root_player,
                        alpha,
                        beta,
                    ),
                )

                # 撤销动作，恢复局面
                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)

                # 更新 alpha（MAX 已知的最好下界）
                alpha = max(alpha, value)

                # ---------- 剪枝条件 ----------
                # 如果 alpha >= beta：
                # - MIN 层已经有一个更小的选择
                # - MAX 再怎么努力也不可能影响最终结果
                # → 后续兄弟节点全部无意义
                if alpha >= beta:
                    break  # beta cut-off ✂

            return value

        # --------- MIN 层（对手行动） ---------
        else:
            value = math.inf

            for move in moves:
                undo = game.apply_move(*move)

                value = min(
                    value,
                    self._minimax(
                        game,
                        depth - 1,
                        True,
                        root_player,
                        alpha,
                        beta,
                    ),
                )

                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)

                # 更新 beta（MIN 已知的最好上界）
                beta = min(beta, value)

                # ---------- 剪枝条件 ----------
                # 如果 beta <= alpha：
                # - MAX 层已经有一个更好的选择
                # - MIN 再怎么选也不可能更差
                # → 后续兄弟节点全部无意义
                if beta <= alpha:
                    break  # alpha cut-off ✂

            return value


class IterativeDeepeningAlphaBetaAI(AlphaBetaAI):
    """
    Alpha-Beta + Iterative Deepening + Transposition Table + PV move

    特点：
    - 不修改父类 AlphaBetaAI
    - 重写 get_move（实现 IDS）
    - 重写 _minimax（加入 TT + PV）
    """

    def __init__(self, evaluator, depth=4):
        super().__init__(evaluator, depth)

        # Transposition Table
        self.tt = {}
        self.global_tt = GlobalTranspositionTable()
        # Principal Variation move（上一轮搜索得到的最佳走法）
        self.pv_move = None

    # ==========================================================
    # Iterative Deepening 入口
    # ==========================================================
    def get_move(self, game):
        root_player = game.current_player
        best_move = None

        # 逐层加深
        for depth in range(1, self.depth + 1):
            self.pv_move = best_move
            best_score = -math.inf

            # 根节点走法排序（PV move 优先）
            moves = self._order_root_moves(game)

            for move in moves:
                undo = game.apply_move(*move)

                score = self._minimax(
                    game,
                    depth - 1,
                    maximizing=False,
                    root_player=root_player,
                    alpha=-math.inf,
                    beta=math.inf,
                )

                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)

                if score > best_score:
                    best_score = score
                    best_move = move

        return best_move

    def _order_root_moves(self, game):
        moves = game.legal_moves()

        if self.pv_move in moves:
            rest = [m for m in moves if m != self.pv_move]
            return [self.pv_move] + order_moves(
                game,
                rest,
                maximizing=True,
            )

        return order_moves(game, moves, maximizing=True)


    # ==========================================================
    # Alpha-Beta + TT + PV
    # ==========================================================
    def _minimax(
        self,
        game,
        depth,
        maximizing,
        root_player,
        alpha=-math.inf,
        beta=math.inf,
    ):
        state = game.get_state()
        key = state.hash()  # ⚠ 你需要在 State 中提供 hash()

        # ---------- TT 查询 ----------
        entry = self.tt.get(key)
        if entry is None:
            entry = self.global_tt.get(key)

        if entry and entry["depth"] >= depth:
            if entry["flag"] == "EXACT":
                return entry["value"]
            elif entry["flag"] == "LOWER":
                alpha = max(alpha, entry["value"])
            elif entry["flag"] == "UPPER":
                beta = min(beta, entry["value"])

            if alpha >= beta:
                return entry["value"]

        # ---------- 终止条件 ----------
        if depth == 0 or state.result != GameResult.ONGOING:
            value = self.evaluator.evaluate(state, root_player)
            return value

        # ---------- 子节点排序 ----------
        moves = game.legal_moves()

        # PV move 优先
        if entry and entry.get("best_move") in moves:
            bm = entry["best_move"]
            rest = [m for m in moves if m != bm]
            moves = [bm] + order_moves(game, rest, maximizing)
        else:
            moves = order_moves(game, moves, maximizing)


        best_move = None
        original_alpha = alpha
        original_beta = beta

        # ---------- MAX 层 ----------
        if maximizing:
            value = -math.inf
            for move in moves:
                undo = game.apply_move(*move)

                score = self._minimax(
                    game,
                    depth - 1,
                    False,
                    root_player,
                    alpha,
                    beta,
                )

                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)

                if score > value:
                    value = score
                    best_move = move

                alpha = max(alpha, value)
                if alpha >= beta:
                    break

        # ---------- MIN 层 ----------
        else:
            value = math.inf
            for move in moves:
                undo = game.apply_move(*move)

                score = self._minimax(
                    game,
                    depth - 1,
                    True,
                    root_player,
                    alpha,
                    beta,
                )

                _r, _c, _ = move
                game.undo_move(_r, _c, *undo)

                if score < value:
                    value = score
                    best_move = move

                beta = min(beta, value)
                if beta <= alpha:
                    break

        # ---------- TT 写入 ----------
        if value <= original_alpha:
            flag = "UPPER"
        elif value >= original_beta:
            flag = "LOWER"
        else:
            flag = "EXACT"

        entry = {
            "value": value,
            "depth": depth,
            "flag": flag,
            "best_move": best_move,
        }

        self.tt[key] = entry

        # 只写“可靠信息”
        if flag == "EXACT" and depth >= 2:
            self.global_tt.put(key, entry)

        return value
