import math

from ai.minimax import MinimaxAI
from ai.move_ordering import order_moves
from core.game import GameResult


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
