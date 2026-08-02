"""
生成交互式 HTML：用户扮演 P1（策略约束），P2 用 TT 中的最佳走法自动回击。

用法: python -m solver.interactive [tt.json]
"""

import json
import os
import sys


def generate_html(tt_path: str, output_path: str = None):
    with open(tt_path, "r", encoding="utf-8") as f:
        tt_data = json.load(f)

    tt_json = json.dumps(tt_data, ensure_ascii=False)

    html = f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>子盯子策略验证 — P1 vs P2</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #1a1a2e; color: #eee;
    display: flex; justify-content: center; align-items: center;
    min-height: 100vh;
}}
.container {{ text-align: center; max-width: 600px; padding: 16px; }}
h1 {{ font-size: 1.3em; margin-bottom: 2px; }}
.sub {{ color: #e53e3e; font-size: 0.85em; margin-bottom: 12px; }}
.main-area {{
    display: flex; align-items: center; justify-content: center;
    gap: 12px; margin-bottom: 8px;
}}
.piece-panel {{
    display: flex; flex-direction: column; gap: 4px;
    align-items: center; min-width: 40px;
}}
.piece-panel .label {{ font-size: 0.7em; color: #888; margin-bottom: 2px; }}
.piece-panel .chips {{
    display: flex; flex-direction: column; gap: 3px;
}}
.board {{
    display: grid; grid-template-columns: repeat(3, 1fr);
    gap: 6px; width: 270px; aspect-ratio: 1; flex-shrink: 0;
}}
.cell {{
    aspect-ratio: 1; background: #2a2a4a; border-radius: 10px;
    display: flex; flex-direction: column; justify-content: center;
    align-items: center; font-size: 1.8em; font-weight: 700;
    cursor: pointer; transition: all 0.15s; user-select: none;
    position: relative;
}}
.cell.p1 {{ background: #1a56db; color: #fff; }}
.cell.p2 {{ background: #c81e1e; color: #fff; }}
.cell.hint {{ cursor: pointer; box-shadow: 0 0 8px #1a56db, inset 0 0 0 3px #1a56db; }}
.cell.hint:hover {{ transform: scale(1.04); }}
.cell.p2.hint {{ box-shadow: 0 0 8px #1a56db, inset 0 0 0 3px #fc8181; }}
.cell.win {{ box-shadow: 0 0 16px #ffd700; transform: scale(1.05); }}
.cell.auto {{ animation: pulse 0.3s ease-in-out; }}
@keyframes pulse {{ 0% {{ transform: scale(1.1); }} 100% {{ transform: scale(1); }} }}
.piece-owner {{ font-size: 0.4em; opacity: 0.8; }}
.chip {{
    width: 28px; height: 28px; border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.8em; font-weight: 700; transition: all 0.2s;
}}
.chip.p1 {{ background: #1a56db; color: #fff; }}
.chip.p2 {{ background: #c81e1e; color: #fff; }}
.chip.used {{ background: #333; color: #555; text-decoration: line-through; }}
.status {{ font-size: 1em; margin: 8px 0; min-height: 1.4em; }}
.status.p1-turn {{ color: #63b3ed; }}
.status.p2-turn {{ color: #fc8181; }}
.history {{
    text-align: left; max-height: 150px; overflow-y: auto;
    background: #16213e; border-radius: 8px; padding: 10px;
    font-size: 0.8em; margin-bottom: 10px; line-height: 1.6;
}}
.history .p1 {{ color: #63b3ed; }}
.history .p2 {{ color: #fc8181; }}
.history .type {{ color: #888; font-size: 0.85em; }}
.controls {{ display: flex; gap: 10px; justify-content: center; }}
button {{
    background: #0f3460; color: #eee; border: none;
    padding: 8px 18px; border-radius: 8px; font-size: 0.95em;
    cursor: pointer; transition: background 0.2s;
}}
button:hover {{ background: #1a508b; }}
button:disabled {{ opacity: 0.35; cursor: default; }}
.banner {{
    position: fixed; top: 50%; left: 50%; transform: translate(-50%,-50%);
    background: #e53e3e; color: #fff; padding: 20px 40px;
    border-radius: 12px; font-size: 1.5em; font-weight: 700;
    display: none; z-index: 10; box-shadow: 0 8px 32px rgba(0,0,0,0.5);
}}
.banner.show {{ display: block; animation: pop 0.3s ease-out; }}
@keyframes pop {{ 0% {{ transform: translate(-50%,-50%) scale(0.7); opacity: 0; }} }}
</style>
</head>
<body>
<div class="container">
<h1>TicTacToe X · 子盯子策略</h1>
<div class="sub">P2 已证明必胜 — 试试看你能撑多久</div>

<div class="main-area">
  <div class="piece-panel"><div class="label">P1</div><div class="chips" id="p1chips"></div></div>
  <div class="board" id="board">
    {"".join(f'<div class="cell" id="c{i}" onclick="cellClick({i})"></div>' for i in range(9))}
  </div>
  <div class="piece-panel"><div class="label">P2</div><div class="chips" id="p2chips"></div></div>
</div>

<div class="status" id="status"></div>

<div class="history" id="history"></div>

<div class="controls">
<label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-size:0.9em;">
  <input type="checkbox" id="autoPlay" checked onchange="render()"> 自动落子
</label>
<button onclick="advance()" id="btnAdvance" style="display:none;background:#1a56db;">▶ 继续</button>
<button onclick="undo()" id="btnUndo" disabled>↩ 悔棋</button>
<button onclick="reset()">↺ 重新开始</button>
</div>

<div class="banner" id="banner"></div>
</div>

<script>
// ═══════════════════════════════════════════════════════
// TT 数据
// ═══════════════════════════════════════════════════════
const TT = {tt_json};

// ═══════════════════════════════════════════════════════
// 工具
// ═══════════════════════════════════════════════════════
function isAuto() {{ return document.getElementById('autoPlay').checked; }}

// ═══════════════════════════════════════════════════════
// 游戏状态
// ═══════════════════════════════════════════════════════
let state = {{
    board: Array(9).fill(null),   // [{{o:1/-1, v:1-9}}|null]
    player: 1,                     // 当前玩家
    p1Pieces: [1,2,3,4,5,6,7,8,9],
    p2Pieces: [1,2,3,4,5,6,7,8,9],
    lastP2: null,                  // {{r,c,v}}
    phase: 'opening',              // 'opening' | 'waiting' | 'done'
    winner: null,
}};
let historyStack = [];  // undo 栈

// ═══════════════════════════════════════════════════════
// 状态键
// ═══════════════════════════════════════════════════════
function makeKey() {{
    const b = state.board.map(c => c ? c.o+'_'+c.v : '0_0').join(',');
    const p1 = state.p1Pieces.slice().sort((a,b)=>a-b).join(',');
    const p2 = state.p2Pieces.slice().sort((a,b)=>a-b).join(',');
    return b + '|' + state.player + '|' + p1 + '|' + p2;
}}

// ═══════════════════════════════════════════════════════
// 规则
// ═══════════════════════════════════════════════════════
function canPlace(r, c, owner, value) {{
    const t = state.board[r*3+c];
    if (!t) return true;
    if (t.o === owner) return false;
    return value > t.v;
}}

function checkWinner() {{
    const b = state.board;
    const lines = [
        [0,1,2],[3,4,5],[6,7,8],  // rows
        [0,3,6],[1,4,7],[2,5,8],  // cols
        [0,4,8],[2,4,6]           // diags
    ];
    for (const l of lines) {{
        const [a,b_,c] = l;
        if (b[a] && b[b_] && b[c] && b[a].o === b[b_].o && b[a].o === b[c].o) {{
            return {{ winner: b[a].o, cells: l }};
        }}
    }}
    return null;
}}

function legalMoves(player) {{
    const moves = [];
    const pieces = player === 1 ? state.p1Pieces : state.p2Pieces;
    for (let r = 0; r < 3; r++) {{
        for (let c = 0; c < 3; c++) {{
            for (const v of pieces) {{
                if (canPlace(r, c, player, v)) {{
                    moves.push({{r, c, v}});
                }}
            }}
        }}
    }}
    return moves;
}}

// ═══════════════════════════════════════════════════════
// P1 策略约束
// ═══════════════════════════════════════════════════════
function getP1StrategyMoves() {{
    const p1Rem = state.p1Pieces;
    const p2Rem = state.p2Pieces;

    // 开局：a1=1，任意空位
    if (state.phase === 'opening') {{
        const moves = [];
        for (let r = 0; r < 3; r++)
            for (let c = 0; c < 3; c++)
                if (!state.board[r*3+c])
                    moves.push({{r, c, v: 1, type: '开局'}});
        return moves;
    }}

    // P1 无子 → pass
    if (p1Rem.length === 0) return [];

    // P2 pass → P1 自由走子（任意剩余子，任意合法位置）
    if (state.phase === 'p1_free') {{
        const moves = [];
        for (const v of p1Rem) {{
            for (let r = 0; r < 3; r++) {{
                for (let c = 0; c < 3; c++) {{
                    const t = state.board[r*3+c];
                    if (!t) {{
                        moves.push({{r, c, v, type: '自由'}});
                    }} else if (t.o === -1 && v > t.v) {{
                        moves.push({{r, c, v, type: '自由(覆盖)'}});
                    }}
                }}
            }}
        }}
        return moves;
    }}

    const lp = state.lastP2;
    if (!lp) return [];  // 不应发生

    const p2v = lp.v;
    const p2WasUnmarked = p2v === Math.max(...p2Rem.concat([p2v]));

    if (p2WasUnmarked) {{
        // 换防：P1 下 max(P1_remaining)，任意合法位置
        const p1v = Math.max(...p1Rem);
        const moves = [];
        for (let r = 0; r < 3; r++) {{
            for (let c = 0; c < 3; c++) {{
                const t = state.board[r*3+c];
                if (!t) {{
                    moves.push({{r, c, v: p1v, type: '换防'}});
                }} else if (t.o === -1 && p1v > t.v) {{
                    moves.push({{r, c, v: p1v, type: '换防(覆盖)'}});
                }}
            }}
        }}
        return moves;
    }} else {{
        // 盯防：P1 下 v+1，必须同格
        const p1v = p2v + 1;
        if (!p1Rem.includes(p1v)) {{
            console.error('策略违反！P1应有' + p1v);
            return [];
        }}
        // 只有唯一选择：同格覆盖
        return [{{r: lp.r, c: lp.c, v: p1v, type: '盯防'}}];
    }}
}}

// ═══════════════════════════════════════════════════════
// P2 最佳走法（查 TT）
// ═══════════════════════════════════════════════════════
let ttMissed = false;  // 当前分支是否出现过 TT 缺失

function getP2BestMove() {{
    const key = makeKey();
    const entry = TT[key];
    if (entry && entry.m) {{
        return {{ r: entry.m[0], c: entry.m[1], v: entry.m[2], hit: true }};
    }}
    // TT 未覆盖此状态 → P2 使用第一个合法走法（非最优！）
    ttMissed = true;
    const moves = legalMoves(-1);
    return moves.length > 0 ? {{ ...moves[0], hit: false }} : null;
}}

// ═══════════════════════════════════════════════════════
// 走子
// ═══════════════════════════════════════════════════════
function applyMove(r, c, v) {{
    const idx = r*3 + c;
    const prev = state.board[idx];
    state.board[idx] = {{ o: state.player, v: v }};
    const pieces = state.player === 1 ? state.p1Pieces : state.p2Pieces;
    const i = pieces.indexOf(v);
    if (i >= 0) pieces.splice(i, 1);
    return prev;
}}

function undoMove(r, c, v, prev) {{
    const idx = r*3 + c;
    state.board[idx] = prev;
    const pieces = state.player === 1 ? state.p1Pieces : state.p2Pieces;
    // add back sorted
    pieces.push(v);
    pieces.sort((a,b) => a-b);
}}

// ═══════════════════════════════════════════════════════
// 游戏流程
// ═══════════════════════════════════════════════════════
function pushHistory() {{
    historyStack.push({{
        board: state.board.map(c => c ? {{o:c.o, v:c.v}} : null),
        player: state.player,
        p1Pieces: [...state.p1Pieces],
        p2Pieces: [...state.p2Pieces],
        lastP2: state.lastP2 ? {{...state.lastP2}} : null,
        phase: state.phase,
        winner: state.winner,
    }});
}}

function p1Move(r, c, v, mtype) {{
    pushHistory();
    applyMove(r, c, v);
    addHistory('P1', mtype, r, c, v);

    const w = checkWinner();
    if (w) {{
        state.winner = w.winner;
        state.player = 0;
        render(w.cells);
        return;
    }}

    // P2 回合
    state.player = -1;
    render();
    if (isAuto()) setTimeout(p2Turn, 200);
}}

function p2Turn() {{
    // 检查 P2 能否走子
    const p2moves = legalMoves(-1);
    if (p2moves.length === 0) {{
        // P2 pass → P1 自由
        addHistory('P2', 'pass', -1, -1, 0);
        state.player = 1;
        state.phase = 'p1_free';
        state.lastP2 = null;
        render();
        return;
    }}

    const best = getP2BestMove();
    if (!best) {{
        statusText('P2 无合法走法', '');
        return;
    }}

    state.lastP2 = best;
    applyMove(best.r, best.c, best.v);

    // 确定 P2 走法类型
    const p2RemBefore = state.p2Pieces.concat([best.v]);
    const p2Unmarked = Math.max(...p2RemBefore);
    const mtype = best.v === p2Unmarked ? '换防' : '盯防';
    addHistory('P2', mtype, best.r, best.c, best.v);

    const w = checkWinner();
    if (w) {{
        state.winner = w.winner;
        state.player = 0;
        render(w.cells);
        showBanner('P2 胜！三连 🟥');
        return;
    }}

    // P1 回合
    state.player = 1;
    state.phase = 'playing';
    render();
}}

function p1Pass() {{
    pushHistory();
    addHistory('P1', 'pass', -1, -1, 0);
    state.player = -1;
    // 检查 P2 是否能走
    const p2moves = legalMoves(-1);
    if (p2moves.length === 0) {{
        addHistory('P2', 'pass', -1, -1, 0);
        state.phase = 'done';
        state.player = 0;
        render();
        showBanner('平局！双方均无法走子');
        return;
    }}
    render();
    if (isAuto()) setTimeout(p2Turn, 300);
}}

function advance() {{
    if (state.phase === 'done') return;
    if (state.player === -1) {{
        // P2 回合 → 让 P2 走
        p2Turn();
    }} else {{
        // P1 回合，但无选择权（盯防/pass）
        const moves = getP1StrategyMoves();
        if (moves.length === 1) {{
            const m = moves[0];
            p1Move(m.r, m.c, m.v, m.type);
        }} else if (moves.length === 0) {{
            p1Pass();
        }}
        // moves.length > 1: P1 有选择权，不应走这里
    }}
}}

function cellClick(i) {{
    if (state.player !== 1 || state.phase === 'done') return;
    const moves = getP1StrategyMoves();
    // 无合法走子 → 点击任意格触发 pass
    if (moves.length === 0) {{
        p1Pass();
        return;
    }}
    const r = Math.floor(i/3), c = i%3;
    const match = moves.find(m => m.r === r && m.c === c);
    if (!match) return;
    p1Move(r, c, match.v, match.type);
}}

// ═══════════════════════════════════════════════════════
// 渲染
// ═══════════════════════════════════════════════════════
function renderPieces() {{
    const all = [1,2,3,4,5,6,7,8,9];
    for (const [pid, pieces, cls] of [[1, state.p1Pieces, 'p1'], [-1, state.p2Pieces, 'p2']]) {{
        const container = document.getElementById((pid===1?'p1':'p2')+'chips');
        container.innerHTML = all.map(v => {{
            const used = !pieces.includes(v);
            return '<span class="chip ' + cls + (used?' used':'') + '">' + v + '</span>';
        }}).join('');
    }}
}}

function render(winCells) {{
    renderPieces();
    for (let i = 0; i < 9; i++) {{
        const el = document.getElementById('c'+i);
        const cell = state.board[i];
        el.className = 'cell';
        el.innerHTML = '';
        if (cell) {{
            el.className += cell.o === 1 ? ' p1' : ' p2';
            el.innerHTML = cell.v + '<div class="piece-owner">' + (cell.o===1?'P1':'P2') + '</div>';
        }}
    }}

    // 高亮 P1 可选位置
    if (state.player === 1 && state.phase !== 'done') {{
        const moves = getP1StrategyMoves();
        for (const m of moves) {{
            document.getElementById('c'+(m.r*3+m.c)).classList.add('hint');
        }}
        if (moves.length === 1 && moves[0].type === '盯防') {{
            statusText('盯防：在 (' + moves[0].r + ',' + moves[0].c + ') 覆盖 a' + moves[0].v, 'p1-turn');
            if (isAuto()) {{
                setTimeout(() => p1Move(moves[0].r, moves[0].c, moves[0].v, moves[0].type), 400);
            }}
        }} else if (moves.length > 0) {{
            const m = moves[0];
            statusText('P1 回合 · ' + m.type + ' (下 a' + m.v + ') — 点击高亮格', 'p1-turn');
        }} else {{
            statusText('P1 无合法走子，需 pass', 'p1-turn');
            if (isAuto()) setTimeout(p1Pass, 500);
        }}
    }} else if (state.player === -1) {{
        const msg = ttMissed ? 'P2 回合 (TT未覆盖，走法非最优！)' : 'P2 思考中...';
        statusText(msg, 'p2-turn');
    }}

    // "继续" 按钮：非自动 && (P2回合 或 P1盯防/pass) && 游戏未结束
    const moves = state.player === 1 ? getP1StrategyMoves() : [];
    const showAdvance = !isAuto() && state.phase !== 'done'
        && (state.player === -1 || moves.length <= 1);
    document.getElementById('btnAdvance').style.display = showAdvance ? '' : 'none';

    // 获胜连线
    if (winCells) {{
        for (const idx of winCells) {{
            document.getElementById('c'+idx).classList.add('win');
        }}
    }}

    document.getElementById('btnUndo').disabled = historyStack.length === 0;
}}

function addHistory(player, mtype, r, c, v) {{
    const div = document.getElementById('history');
    const cls = player === 'P1' ? 'p1' : 'p2';
    let text;
    if (mtype === 'pass') {{
        text = `<span class="${{cls}}">${{player}}</span> <span class="type">pass</span>`;
    }} else {{
        text = `<span class="${{cls}}">${{player}}</span> `
            + `<span class="type">${{mtype}}</span> `
            + `v=${{v}} @ (${{r}},${{c}})`;
    }}
    div.innerHTML += '<div>' + text + '</div>';
    div.scrollTop = div.scrollHeight;
}}

function statusText(msg, cls) {{
    const el = document.getElementById('status');
    el.textContent = msg;
    el.className = 'status ' + (cls||'');
}}

function showBanner(msg) {{
    const el = document.getElementById('banner');
    el.textContent = msg;
    el.className = 'banner show';
    setTimeout(() => el.classList.remove('show'), 2500);
}}

// ═══════════════════════════════════════════════════════
// 悔棋 / 重来
// ═══════════════════════════════════════════════════════
function undo() {{
    if (historyStack.length === 0) return;
    // 一直回退到 P1 有选择权的位置（开局/换防，选项>1）
    while (historyStack.length > 0) {{
        const prev = historyStack[historyStack.length - 1];
        if (prev.player === 1 && prev.phase !== 'done') {{
            // 临时恢复到该状态，检查选项数
            const saved = {{...state}};
            restoreState(prev);
            const moves = getP1StrategyMoves();
            restoreState(saved);
            if (moves.length > 1) break;  // 有选择权，停在这里
        }}
        historyStack.pop();
    }}
    // 恢复到最后那个决策点
    if (historyStack.length > 0) {{
        const prev = historyStack.pop();
        restoreState(prev);
    }} else {{
        reset();
        return;
    }}
    document.getElementById('history').innerHTML = '';
    document.getElementById('banner').classList.remove('show');
    ttMissed = false;
    render();
}}

function restoreState(s) {{
    state.board = s.board.map(c => c ? {{o:c.o, v:c.v}} : null);
    state.player = s.player;
    state.p1Pieces = [...s.p1Pieces];
    state.p2Pieces = [...s.p2Pieces];
    state.lastP2 = s.lastP2 ? {{...s.lastP2}} : null;
    state.phase = s.phase;
    state.winner = s.winner;
}}

function reset() {{
    state = {{
        board: Array(9).fill(null),
        player: 1,
        p1Pieces: [1,2,3,4,5,6,7,8,9],
        p2Pieces: [1,2,3,4,5,6,7,8,9],
        lastP2: null,
        phase: 'opening',
        winner: null,
    }};
    historyStack = [];
    ttMissed = false;
    document.getElementById('history').innerHTML = '';
    document.getElementById('banner').classList.remove('show');
    render();
}}

// ═══════════════════════════════════════════════════════
// 启动
// ═══════════════════════════════════════════════════════
render();
</script>
</body>
</html>'''

    if output_path is None:
        base = os.path.splitext(tt_path)[0]
        output_path = base.replace("tt_", "interactive_") + ".html"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[交互式] 已生成 {output_path}")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        results_dir = "results"
        if os.path.isdir(results_dir):
            files = sorted(
                [f for f in os.listdir(results_dir) if f.startswith("tt_") and f.endswith(".json")],
                reverse=True,
            )
            if files:
                tt_path = os.path.join(results_dir, files[0])
                print(f"[自动] 使用最新 TT: {tt_path}")
            else:
                print("错误: results/ 下没有 tt_*.json 文件，请先运行 solver")
                sys.exit(1)
        else:
            print("错误: results/ 目录不存在，请先运行 solver")
            sys.exit(1)
    else:
        tt_path = sys.argv[1]

    generate_html(tt_path)
