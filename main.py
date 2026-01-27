from core.game import Game, PlayResult
from players.human_cli import HumanCLI
from ui.cli import render

def main():
    game = Game()
    players = {
        1: HumanCLI(),
        -1: HumanCLI(),
    }

    while True:
        render(game)

        w = game.winner()
        if w is not None:
            print("胜者:", "X" if w == 1 else "O")
            break

        player = players[game.current_player]
        r, c, v = player.get_move(game)

        result = game.play(r, c, v)

        if result == PlayResult.OK:
            continue
        elif result == PlayResult.INVALID_PIECE:
            print("❌ 该棋子不可用，请重新选择")
        elif result == PlayResult.ILLEGAL_MOVE:
            print("❌ 非法落子，请重新选择")
        elif result == PlayResult.GAME_OVER:
            print("⚠️ 游戏已结束")
            break

if __name__ == "__main__":
    main()
