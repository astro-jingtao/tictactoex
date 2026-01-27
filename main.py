from core.game import Game, GameResult, PlayResult
from ui.cli import render, show_game_result, show_play_result
from players.human_cli import HumanCLI

from ai.minimax import MinimaxAI
from ai.alphabeta import AlphaBetaAI
from ai.evaluator import Evaluator
from ai.config import EvalConfig


def build_players():

    ai_1 = AlphaBetaAI(
        evaluator=Evaluator(EvalConfig),
        depth=4,
    )

    ai_2 = AlphaBetaAI(
        evaluator=Evaluator(EvalConfig),
        depth=3,
    )

    return {
        1: ai_1,
        -1: ai_2,
    }


def main():
    game = Game()
    players = build_players()

    while True:
        render(game)

        # ---------- 终局 ----------
        if game.result() != GameResult.ONGOING:
            show_game_result(game)
            break

        # ---------- 玩家行动 ----------
        current = game.current_player
        player = players[current]
        move = player.get_move(game)

        play_result = game.play(*move)

        if play_result != PlayResult.OK:
            show_play_result(play_result)


if __name__ == "__main__":
    main()
