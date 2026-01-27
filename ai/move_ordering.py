def order_moves(game, moves, maximizing):
    """
    纯结构性 Move Ordering：
    - 不 apply / undo
    - 不调用 evaluator
    - O(N) 复杂度
    """

    scored = []

    for move in moves:
        r, c, value = move

        score = 0

        # --------- 1. 覆盖优先 ---------
        target = game.board.get(r, c)
        if target is not None:
            score += 1000  # 覆盖是强信号

        # --------- 2. 大棋子优先 ---------
        score += value * 10

        # --------- 3. 中心格 ---------
        if (r, c) == (1, 1):
            score += 50

        # --------- 4. 角格略优于边 ---------
        if (r, c) in [(0, 0), (0, 2), (2, 0), (2, 2)]:
            score += 10

        scored.append((score, move))

    # MAX 层：高分优先
    # MIN 层：低分优先
    scored.sort(key=lambda x: x[0], reverse=maximizing)

    return [m for _, m in scored]
