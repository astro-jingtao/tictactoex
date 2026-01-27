from core.game import Game
from players.human_cli import HumanCLI
from ui.cli import render

def main():
    game = Game()
    players = {
        1: HumanCLI(),
        -1: HumanCLI(),
    }

    while True:
        render(game.board)

        w = game.winner()
        if w is not None:
            print("胜者:", "X" if w == 1 else "O")
            break

        player = players[game.current_player]
        move = player.get_move(game)

        try:
            game.play(*move)
        except ValueError as e:
            print("非法操作:", e)

if __name__ == "__main__":
    main()
