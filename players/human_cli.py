class HumanCLI:

    def get_move(self, game):
        while True:
            try:
                r, c, v = map(int, input("输入 r c value: ").split())
                return r, c, v
            except Exception:
                print("输入格式错误")
