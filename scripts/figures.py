"""Regenerate the data of the evidence funnel and the quality heatmap, and draw both as SVG.

Usage: python scripts/figures.py
Output: outputs/generated_tables_and_figures/from_repository/funnel.csv, funnel.svg,
        quality_heatmap.csv and quality_heatmap.svg.
The figures in the paper are drawn with TikZ/pgfplots (outputs/generated_tables_and_figures/paper_figures/);
these SVG files show the same data. Only the Python standard library is required.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'outputs' / 'generated_tables_and_figures' / 'from_repository'


def rows(path):
    with open(ROOT / path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


E = rows('extraction/main_corpus.csv')
Q = {r['id']: r for r in rows('extraction/quality_assessment.csv')}
OUT.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ evidence funnel
same = [r for r in E if r['rq2_category'] == 'same-signal heuristic']
steps = [
    ('Studies in the main synthesis', len(E)),
    ('Some non-learned policy', sum(r['rq2_category'] != 'none' for r in E)),
    ('Fixed action, heuristic or oracle',
     sum(r['rq2_category'] in ('fixed action', 'same-signal heuristic', 'different-signal heuristic', 'oracle')
         or r['rq2_has_oracle'] == 'S' for r in E)),
    ('Heuristic on the same signal', len(same)),
    ('Same signal, >= 3 seeds and variability', sum(Q[r['id']]['QA2'] == 'S' for r in same)),
    ('Same signal, statistical test on the comparison', 0),  # coded in the RQ2 reading; none applies a test
]
with open(OUT / 'funnel.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['step', 'studies'])
    w.writerows(steps)
W, bar, gap, left = 760, 28, 10, 330
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{len(steps) * (bar + gap) + 20}" font-family="sans-serif" font-size="13">']
for k, (label, n) in enumerate(steps):
    y = 10 + k * (bar + gap)
    w = (W - left - 60) * n / steps[0][1]
    svg += [f'<text x="{left - 8}" y="{y + bar * 0.68}" text-anchor="end">{label}</text>',
            f'<rect x="{left}" y="{y}" width="{max(w, 1):.1f}" height="{bar}" fill="#4a78b5"/>',
            f'<text x="{left + w + 6:.1f}" y="{y + bar * 0.68}">{n}</text>']
(OUT / 'funnel.svg').write_text('\n'.join(svg + ['</svg>']) + '\n', encoding='utf-8')

# ------------------------------------------------------------------ quality heatmap (Figure 5)
# The column order is the one of the figure in the paper, read from its LaTeX source; studies are labelled by
# their reference number in the paper, as in the figure. The CSV keeps the study identifiers.
fig5 = (OUT.parent / 'paper_figures' / 'Fig-Heatmap.tex').read_text(encoding='utf-8')
ids = re.findall(r'\\cite\{((?:V2|SB)-\d+)\}', fig5)
if sorted(ids) != sorted(Q):
    raise SystemExit('Fig-Heatmap.tex and quality_assessment.csv do not list the same studies')
ref = {r['id']: r['paper_reference'] for r in rows('extraction/study_index.csv')}
with open(OUT / 'quality_heatmap.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['criterion'] + ids)
    for c in range(1, 10):
        w.writerow([f'QA{c}'] + [Q[i][f'QA{c}'] for i in ids])
cell, lft, label, gap = 18, 50, 40, 34
color = {'S': '#1F4E8C', 'P': '#8DB0DE', 'N': '#EEF2F7'}
half = (len(ids) + 1) // 2
panels = [ids[:half], ids[half:]]
height = len(panels) * (gap + cell * 9 + label) + 30
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{lft + cell * half + 20}" height="{height}" font-family="sans-serif" font-size="11">']
first = 1
for p, group in enumerate(panels):
    top = p * (gap + cell * 9 + label) + gap
    svg.append(f'<text x="{lft}" y="{top - 10}" font-weight="bold">Studies {first}\u2013{first + len(group) - 1}</text>')
    first += len(group)
    for c in range(1, 10):
        y = top + (c - 1) * cell
        svg.append(f'<text x="{lft - 6}" y="{y + cell * 0.7:.1f}" text-anchor="end">QA{c}</text>')
        for j, i in enumerate(group):
            svg.append(f'<rect x="{lft + j * cell}" y="{y}" width="{cell - 1}" height="{cell - 1}" fill="{color[Q[i][f"QA{c}"]]}"/>')
    for j, i in enumerate(group):
        svg.append(f'<text transform="translate({lft + j * cell + cell * 0.7:.1f},{top + cell * 9 + 6}) rotate(-90)" text-anchor="end">[{ref[i]}]</text>')
for k, (v, name) in enumerate((('S', 'Meets (1)'), ('P', 'Partially meets (0.5)'), ('N', 'Does not meet/not reported (0)'))):
    svg += [f'<rect x="{lft + k * 190}" y="{height - 22}" width="12" height="12" fill="{color[v]}" stroke="#999" stroke-width="0.5"/>',
            f'<text x="{lft + k * 190 + 18}" y="{height - 12}">{name}</text>']
(OUT / 'quality_heatmap.svg').write_text('\n'.join(svg + ['</svg>']) + '\n', encoding='utf-8')
print('written to', OUT.relative_to(ROOT))
