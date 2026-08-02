"""
JSON 结果 → HTML 交互式棋盘可视化。
独立 HTML 文件，无外部依赖。

用法: python -m solver.visualize results/result_xxx.json
"""

import json
import sys
import os
from typing import List, Tuple


def _build_board_states(moves: list) -> List[list]:
    """
    回放走子序列，生成每一步后的棋盘状态。
    返回 list of 3×3 grids, each cell 为 (owner, value) 或 None.
    """
    states = []
    grid = [[None] * 3 for _ in range(3)]

    for m in moves:
        r, c, v = m["r"], m["c"], m["v"]
        owner = 1 if m["player"] == "P1" else -1
        grid[r][c] = (owner, v)
        # deep copy
        states.append([[cell for cell in row] for row in grid])

    return states


def _find_win_line(grid) -> Tuple[bool, List[Tuple[int, int]]]:
    """检查棋盘是否有三连，返回 (has_winner, winning_cells)。"""
    lines = [
        # rows
        [(0,0),(0,1),(0,2)], [(1,0),(1,1),(1,2)], [(2,0),(2,1),(2,2)],
        # cols
        [(0,0),(1,0),(2,0)], [(0,1),(1,1),(2,1)], [(0,2),(1,2),(2,2)],
        # diags
        [(0,0),(1,1),(2,2)], [(0,2),(1,1),(2,0)],
    ]
    for cells in lines:
        vals = [grid[r][c] for r,c in cells]
        if vals[0] and all(v and v[0] == vals[0][0] for v in vals):
            return True, cells
    return False, []


def generate_html(json_path: str, output_path: str = None):
    """从 JSON 结果文件生成独立 HTML 可视化。"""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    moves = data["moves"]
    states = _build_board_states(moves)

    # 找出获胜步
    win_step = None
    win_cells = []
    for i, grid in enumerate(states):
        has, cells = _find_win_line(grid)
        if has:
            win_step = i
            win_cells = cells
            break

    # 生成每步的格子 HTML（作为 JS 数据）
    cells_data = []
    for grid in states:
        flat = []
        for r in range(3):
            for c in range(3):
                cell = grid[r][c]
                if cell is None:
                    flat.append({"owner": 0, "value": 0})
                else:
                    flat.append({"owner": cell[0], "value": cell[1]})
        cells_data.append(flat)

    # move info
    moves_info = []
    for m in moves:
        label = f"{m['player']} {m['type']} — v={m['v']} @ ({m['r']},{m['c']})"
        moves_info.append(label)

    result_label = {"WIN_P1": "P1 胜 🟦", "WIN_P2": "P2 胜 🟥",
                    "DRAW": "平局 🤝"}.get(data["result"], data["result"])

    # 生成 HTML
    html = f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TicTacToe X — {result_label}</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #1a1a2e; color: #eee;
    display: flex; justify-content: center; align-items: center;
    min-height: 100vh;
}}
.container {{
    text-align: center; max-width: 480px; padding: 24px;
}}
h1 {{ font-size: 1.4em; margin-bottom: 4px; }}
.sub {{ color: #888; font-size: 0.85em; margin-bottom: 20px; }}
.board {{
    display: grid; grid-template-columns: repeat(3, 100px);
    grid-template-rows: repeat(3, 100px); gap: 6px;
    justify-content: center; margin: 0 auto 16px;
}}
.cell {{
    background: #16213e; border-radius: 10px;
    display: flex; flex-direction: column;
    justify-content: center; align-items: center;
    font-size: 2em; font-weight: 700;
    transition: background 0.2s, transform 0.15s;
    cursor: default; user-select: none;
}}
.cell.p1 {{ background: #1a56db; color: #fff; }}
.cell.p2 {{ background: #c81e1e; color: #fff; }}
.cell.empty {{ background: #2a2a4a; color: #555; }}
.cell.win {{ transform: scale(1.06); box-shadow: 0 0 16px #ffd700; }}
.piece-owner {{ font-size: 0.45em; opacity: 0.8; }}
.info {{ font-size: 0.95em; margin-bottom: 16px; min-height: 1.4em; }}
.controls {{ display: flex; gap: 12px; justify-content: center; align-items: center; }}
button {{
    background: #0f3460; color: #eee; border: none;
    padding: 10px 22px; border-radius: 8px; font-size: 1em;
    cursor: pointer; transition: background 0.2s;
}}
button:hover {{ background: #1a508b; }}
button:disabled {{ opacity: 0.3; cursor: default; }}
.step-counter {{ font-size: 0.9em; color: #aaa; min-width: 60px; }}
.progress {{ margin-top: 16px; }}
.progress-bar {{
    width: 100%; height: 4px; background: #2a2a4a; border-radius: 2px;
    overflow: hidden; margin-top: 4px;
}}
.progress-fill {{
    height: 100%; background: #1a56db; transition: width 0.2s;
}}
.legend {{ margin-top: 20px; font-size: 0.8em; color: #666; }}
.legend span {{ margin: 0 8px; }}
</style>
</head>
<body>
<div class="container">
<h1>TicTacToe X — 子盯子策略</h1>
<div class="sub">{result_label} · {data['total_moves']} 步 · {data['stats']['nodes']:,} 节点 · {data['stats']['elapsed_sec']:.1f}s</div>

<div class="board" id="board">
{"".join(f'<div class="cell empty" id="c{i}"></div>' for i in range(9))}
</div>

<div class="info" id="info"></div>

<div class="controls">
<button id="btnFirst" onclick="goTo(0)">⏮</button>
<button id="btnPrev" onclick="goTo(step-1)">◀</button>
<span class="step-counter" id="counter"></span>
<button id="btnNext" onclick="goTo(step+1)">▶</button>
<button id="btnLast" onclick="goTo(lastStep)">⏭</button>
</div>

<div class="progress">
<div class="progress-bar"><div class="progress-fill" id="pfill"></div></div>
</div>

<div class="legend">
<span>🟦 P1 (先手·子盯子)</span><span>🟥 P2 (对抗)</span>
</div>
</div>

<script>
const allStates = {json.dumps(cells_data)};
const allInfo = {json.dumps(moves_info)};
const winStep = {win_step if win_step is not None else 'null'};
const winCells = {json.dumps(win_cells)};
const lastStep = allStates.length - 1;
let step = lastStep;

function render() {{
    const cells = allStates[step];
    for (let i = 0; i < 9; i++) {{
        const el = document.getElementById('c' + i);
        const c = cells[i];
        el.className = 'cell';
        if (c.owner === 1) {{
            el.className += ' p1';
            el.innerHTML = c.value + '<div class="piece-owner">P1</div>';
        }} else if (c.owner === -1) {{
            el.className += ' p2';
            el.innerHTML = c.value + '<div class="piece-owner">P2</div>';
        }} else {{
            el.className += ' empty';
            el.innerHTML = '<div class="piece-owner">&nbsp;</div>';
        }}
    }}
    // highlight win cells
    if (step === winStep && winCells.length) {{
        for (const [r,c] of winCells) {{
            document.getElementById('c' + (r*3+c)).classList.add('win');
        }}
    }}
    document.getElementById('info').textContent =
        '第 ' + (step+1) + '/' + allStates.length + ' 步  ' + allInfo[step];
    document.getElementById('counter').textContent = (step+1) + ' / ' + allStates.length;
    document.getElementById('pfill').style.width =
        ((step+1) / allStates.length * 100) + '%';
    document.getElementById('btnPrev').disabled = (step === 0);
    document.getElementById('btnFirst').disabled = (step === 0);
    document.getElementById('btnNext').disabled = (step === lastStep);
    document.getElementById('btnLast').disabled = (step === lastStep);
}}

function goTo(s) {{
    if (s >= 0 && s <= lastStep) {{ step = s; render(); }}
}}

// keyboard nav
document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowLeft') goTo(step-1);
    if (e.key === 'ArrowRight') goTo(step+1);
    if (e.key === 'Home') goTo(0);
    if (e.key === 'End') goTo(lastStep);
}});

render();
</script>
</body>
</html>'''

    if output_path is None:
        base = os.path.splitext(json_path)[0]
        output_path = base + ".html"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[可视化] 已生成 {output_path}")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        # 找最新的 JSON 文件
        results_dir = "results"
        if os.path.isdir(results_dir):
            files = sorted(
                [f for f in os.listdir(results_dir) if f.endswith(".json")],
                reverse=True,
            )
            if files:
                json_path = os.path.join(results_dir, files[0])
                print(f"[自动] 使用最新结果: {json_path}")
            else:
                print("错误: results/ 下没有 JSON 文件")
                sys.exit(1)
        else:
            print("用法: python -m solver.visualize <result.json>")
            sys.exit(1)
    else:
        json_path = sys.argv[1]

    generate_html(json_path)
