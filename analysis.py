# -*- coding: utf-8 -*-
import csv
import importlib.util
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, pth):
    pth = pth if os.path.isabs(pth) else os.path.join(HERE, pth)
    if not os.path.exists(pth):
        raise FileNotFoundError(f"缺少文件: {pth}")
    spec = importlib.util.spec_from_file_location(name, pth)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ep = load('expr_parser', 'expr_parser.py')
eng = load('engine', 'engine.py')

formulas = [
    "1 + 2", "2 * x + 3", "x^2", "x^3 + 1", "(x + 1) * (x - 2)",
    "x^(1/2)", "∑_i x_i", "|x+1|", "[1, 2; 3, 4]", "[1, 2; 3, 4] + ∑(x^2)"
]

data = []
for expr in formulas:
    try:
        parts = ep.parse(expr)
        events = []
        S = 0
        for part in parts:
            for st in part:
                ev, S = eng.render_tree(st, S)
                events.extend(ev)

        midis = [e['midi'] for e in events if e['type'] == 'note']
        if not midis:
            continue

        depths = [max(ep.max_depth(st) for st in part) for part in parts]
        data.append({
            'formula': expr,
            'pitch_range': max(midis) - min(midis),
            'ast_depth': max(depths) if depths else 0,
        })
    except Exception as e:
        print(f"公式 {expr} 解析失败: {e}")

if data:
    with open(os.path.join(HERE, 'experiment_data.csv'), 'w',
              newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['formula', 'pitch_range', 'ast_depth'])
        writer.writeheader()
        writer.writerows(data)

    plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS']
    plt.rcParams['axes.unicode_minus'] = False
    plt.rcParams['text.color'] = '#e7ddff'
    plt.rcParams['axes.labelcolor'] = '#cbb8f7'
    plt.rcParams['xtick.color'] = '#a596cf'
    plt.rcParams['ytick.color'] = '#a596cf'
    fig = plt.figure(figsize=(9, 6), facecolor='none')
    ax = fig.add_subplot(111)
    ax.set_facecolor('none')

    x = [d['ast_depth'] for d in data]
    y = [d['pitch_range'] for d in data]

    plt.scatter(x, y, color='#b9a3ef', s=140, alpha=0.95,
                edgecolors='#f6eedd', linewidths=1.0)
    for i, txt in enumerate([d['formula'] for d in data]):
        plt.annotate(txt, (x[i], y[i]), xytext=(8, 8),
                     textcoords='offset points', fontsize=10, color='#e7ddff')

    plt.title('Analysis: Formula AST Depth vs Pitch Range', fontsize=14, color='#f2ecdf')
    plt.xlabel('AST Depth (Structural Complexity)', fontsize=12)
    plt.ylabel('Pitch Range (Max-Min MIDI)', fontsize=12)
    plt.xticks(range(int(min(x)), int(max(x)) + 1))
    plt.grid(True, linestyle='--', alpha=0.32, color='#7f6bb5')
    for spine in ax.spines.values():
        spine.set_color('#3a2f66')
    plt.savefig(os.path.join(HERE, 'experiment_chart.png'),
                dpi=150, bbox_inches='tight', transparent=True)
    print("✅ 分析完成！已生成 experiment_data.csv 和 experiment_chart.png")
else:
    print("⚠️ 没有可用数据，未生成图表。")