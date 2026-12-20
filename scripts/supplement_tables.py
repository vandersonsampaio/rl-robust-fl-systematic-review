"""Generate the long tables of the supplementary material from the repository CSVs.

Writes LaTeX fragments to supplementary/generated/ and the study index to
extraction/study_index.csv. Needs only Python 3.9+ and its standard library.

    python scripts/supplement_tables.py

English renderings of Portuguese free-text fields come from
supplementary/translations/*.csv (one row per study id); the original values
remain in the extraction and screening CSVs.
"""
import csv
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'supplementary' / 'generated'
TR = ROOT / 'supplementary' / 'translations'
DATA = ROOT / 'supplementary' / 'data'


def rows(path):
    with open(ROOT / path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def by_id(path, key='id'):
    return OrderedDict((r[key], r) for r in rows(path))


# ------------------------------------------------------------------ LaTeX helpers
_ESC = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '#': r'\#', '_': r'\_',
        '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
        '$': r'\$', '\u00a0': '~', '\u202f': r'\,', '\u2009': r'\,'}


def tex(s):
    """Escape text for LaTeX, keeping $...$ math segments found in titles."""
    s = (s or '').strip()
    parts = re.split(r'(\$[^$]+\$)', s)
    out = []
    for p in parts:
        if len(p) > 1 and p.startswith('$') and p.endswith('$'):
            out.append(p)
        else:
            out.append(''.join(_ESC.get(c, c) for c in p))
    return ''.join(out)


def doi_link(x):
    x = (x or '').strip()
    if not x:
        return '--'
    if x.lower().startswith('arxiv:'):
        aid = x.split(':', 1)[1].strip()
        return r'\href{https://arxiv.org/abs/%s}{arXiv:%s}' % (aid, tex(aid))
    if x.startswith('10.'):
        y = x.replace('%', r'\%').replace('#', r'\#')
        return r'\href{https://doi.org/%s}{\urlstyle{same}\nolinkurl{%s}}' % (y, y)   # breakable
    return tex(x)


def first_author(authors):
    a = (authors or '').split(';')[0].strip()
    if not a:
        return ''
    a = a.split(' and ')[0].strip()
    a = re.sub(r'\bBen Saad$', 'Ben\u00a0Saad', a)   # compound surname
    if ',' in a:                       # "Li, Zhaozheng"
        sur = a.split(',')[0]
    else:
        toks = a.split(' ')
        # "Yang N." (surname first) or "N. K. Singh" (initials first)
        sur = toks[0] if len(toks) > 1 and toks[-1].endswith('.') else toks[-1]
    many = len([x for x in (authors or '').split(';') if x.strip()]) > 1
    return sur + (' et al.' if many else '')


def write(name, text):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(text, encoding='utf-8')
    return text


SN = {'S': '1', 'P': r'\qP', 'N': r'\qN', '?': '?', '': '--'}

# ------------------------------------------------------------------ inputs
records = by_id('screening/records.csv')
corpus = by_id('extraction/main_corpus.csv')
quality = by_id('extraction/quality_assessment.csv')
rq7 = by_id('extraction/rq7_corpus.csv')
nonrl = by_id('extraction/non_rl_adaptive_defenses.csv')
stage1 = rows('screening/stage1_decisions.csv')
stage2 = rows('screening/stage2_decisions.csv')
extra = by_id('supplementary/data/extra_study_metadata.csv')
authors_extra = by_id('supplementary/data/author_supplements.csv')
refnum = {r['id']: r['paper_reference'] for r in rows('supplementary/data/paper_reference_numbers.csv')}
tr_rq2 = by_id('supplementary/translations/rq2_comparisons_en.csv')
tr_ex = by_id('supplementary/translations/stage2_exclusions_en.csv')
tr_rq7 = by_id('supplementary/translations/rq7_corpus_en.csv')
tr_nonrl = by_id('supplementary/translations/non_rl_adaptive_defenses_en.csv')

missing = [i for i in corpus if corpus[i]['rq2_category'] != 'none' and i not in tr_rq2]
missing += [i for i in rq7 if i not in tr_rq7] + [i for i in nonrl if i not in tr_nonrl]
missing += [r['id'] for r in stage2 if r['stage2_decision'] not in ('I', 'Q7-I') and r['id'] not in tr_ex]
if missing:
    sys.exit('missing translations: ' + ', '.join(missing))


def meta(i):
    """Identification of a study, filling authors missing from arXiv records."""
    m = _meta(i)
    if not m['authors'].strip() and i in authors_extra:
        m['authors'] = authors_extra[i]['authors']
    return m


def _meta(i):
    """Identification of a study from the most specific source available."""
    if i in corpus:
        r = corpus[i]
        return dict(authors=r['authors'], year=r['year'], title=r['title'], venue=r['venue'],
                    doi=r['doi_or_arxiv'])
    if i in nonrl:
        r = nonrl[i]
        rec = records.get(i, {})
        return dict(authors=rec.get('authors', ''), year=r['year'], title=r['title'], venue=r['venue'],
                    doi=r['doi_or_arxiv'])
    if i in extra:
        r = extra[i]
        return dict(authors=r['authors'], year=r['year'], title=r['title'], venue=r['venue'],
                    doi=r['doi_or_arxiv'])
    if i in records:
        r = records[i]
        doi = r['doi'] or (('arXiv:' + r['arxiv']) if r['arxiv'] else '')
        return dict(authors=r['authors'], year=r['year'], title=r['title'], venue=r['venue'], doi=doi)
    return dict(authors='', year='', title='', venue='', doi='')


def cite(i):
    n = refnum.get(i, '')
    return '[%s]' % n if n else '--'


# ------------------------------------------------------------------ S1 amendments
def t_amendments():
    out = []
    for r in rows('protocol/amendments/amendments.csv'):
        out.append(r'%s & %s & %s & %s & %s \\' % (
            r['id'], r['date'], tex(r['protocol_sections']), tex(r['change']), tex(r['rationale'])))
    return write('amendments.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ S3 flow and exclusions
def t_flow():
    out = []
    for r in rows('screening/screening_flow.csv'):
        out.append(r'%s & %s & %s & %s \\' % (tex(r['step']), tex(r['main_synthesis']) or '--',
                                             tex(r['rq7']) or '--', tex(r['note'])))
    return write('flow.tex', '\n'.join(out) + '\n')


def t_prisma_s():
    out, section = [], None
    for r in rows('search/prisma_s_checklist.csv'):
        if r['section'] != section:
            section = r['section']
            out.append(r'\multicolumn{4}{@{}l}{\textit{%s}}\\' % tex(section))
        out.append(r'%s & %s & %s & %s \\' % (r['item'], tex(r['topic']), tex(r['status']).capitalize(),
                                              tex(r['where_reported'])))
    return write('prisma_s.tex', '\n'.join(out) + '\n')


STAGE_LABEL = {'stage1_S1': 'Stage 1, main', 'stage1_RQ7': 'Stage 1, RQ7',
               'stage2_S1': 'Stage 2, main', 'stage2_RQ7': 'Stage 2, RQ7'}


def t_exclusion_reasons():
    out, prev = [], None
    for r in rows('screening/exclusion_reasons.csv'):
        st = STAGE_LABEL.get(r['stage'], r['stage'])
        if prev is not None and st != prev:
            out.append(r'\midrule')
        out.append(r'%s & %s & %s & %s \\' % (st if st != prev else '', tex(r['code']), tex(r['description']), r['n']))
        prev = st
    return write('exclusion_reasons.tex', '\n'.join(out) + '\n')


def t_stage1_methods():
    names = {'leitura_manual': 'manual reading of title and abstract',
             'herdado': 'inherited from the preliminary round (same normalized title)',
             'regra': 'explicit rule (e.g., no FL term, E-PER)'}
    s1 = [r for r in stage1 if r['s1_decision']]
    c = Counter((r['s1_method'].split(':')[0], r['s1_decision'] in ('I', 'D')) for r in s1)
    out = []
    for m in ('leitura_manual', 'herdado', 'regra'):
        out.append(r'%s & %d & %d & %d \\' % (names[m], c[(m, True)], c[(m, False)], c[(m, True)] + c[(m, False)]))
    tot_p = sum(v for (m, p), v in c.items() if p)
    tot_e = sum(v for (m, p), v in c.items() if not p)
    out.append(r'\midrule')
    out.append(r'Total & %d & %d & %d \\' % (tot_p, tot_e, tot_p + tot_e))
    return write('stage1_methods.tex', '\n'.join(out) + '\n')


def t_stage2_exclusions():
    order = {'S1': 0, 'QP7': 1}
    ex = [r for r in stage2 if r['stage2_decision'] not in ('I', 'Q7-I')]
    ex.sort(key=lambda r: (order.get(r['flow'], 2), r['stage2_decision'] == 'nao_recuperado', r['stage2_decision'], r['id']))
    out, prev = [], None
    for r in ex:
        grp = ('Main synthesis (S1)' if r['flow'] == 'S1' else 'RQ7') + \
              (': full text not retrieved' if r['stage2_decision'] == 'nao_recuperado' else ': excluded')
        if grp != prev:
            if prev is not None:
                out.append(r'\midrule')
            out.append(r'\multicolumn{4}{@{}l}{\textit{%s}} \\' % grp)
            prev = grp
        m = meta(r['id'])
        title = m['title'].replace('Io V', 'IoV') or '--'
        code = 'not retrieved' if r['stage2_decision'] == 'nao_recuperado' else r['stage2_decision']
        rel = (' (kept: %s)' % r['related_version']) if r['related_version'] else ''
        out.append(r'%s & %s & %s & %s \\' % (r['id'], tex(code), tex(title), tex(tr_ex[r['id']]['reason_en'] + rel)))
    return write('stage2_exclusions.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ S5 RQ7 and non-RL
TYPE_EN = {'reprodutibilidade': 'reproducibility', 'auditoria': 'audit', 'avaliação': 'evaluation',
           'avaliação experimental': 'experimental evaluation', 'avaliação crítica': 'critical evaluation',
           'survey+experimento': 'survey + experiment', 'SoK+experimento': 'SoK + experiment',
           'teoria': 'theory', 'método': 'method', 'medição': 'measurement', 'plataforma': 'platform'}
SCOPE_EN = {'RL geral': 'general RL', 'FL robusto': 'robust FL'}


def en_type(t):
    t = t.replace('auditoria (mapeamento de 48 artigos)', 'audit (mapping of 48 papers)')
    t = t.replace('SoK (auditoria de 60+ artigos)', 'SoK (audit of 60+ papers)')
    t = t.replace('benchmark (medição)', 'benchmark (measurement)')
    t = t.replace('reprodutibilidade (plataforma)', 'reproducibility (platform)')
    t = t.replace('avaliação (workshop)', 'evaluation (workshop)')
    for k in sorted(TYPE_EN, key=len, reverse=True):
        t = t.replace(k, TYPE_EN[k])
    return t.replace('+', ' + ').replace('  ', ' ')


def t_rq7():
    out = []
    groups = [('Canonical readings (Q7c)', lambda i: i.startswith('C-')),
              ('Non-FL methodological example (Q7b)', lambda i: i == 'V2-3771'),
              ('Audits, evaluations and benchmarks of robust FL (Q7a)', lambda i: not i.startswith('C-') and i != 'V2-3771')]
    for gi, (g, f) in enumerate(groups):
        if gi:
            out.append(r'\midrule')
        out.append(r'\multicolumn{8}{@{}l}{\textit{%s}} \\' % g)
        for i, r in rq7.items():
            if not f(i):
                continue
            sbm = {'S': 'yes', 'N': 'no', 'misto': 'mixed'}[r['simple_baseline_matches']]
            out.append(r'%s & %s & %s & %s & %s & %s & %s & %s \\' % (
                i, cite(i), tex(en_type(r['type'])), tex(SCOPE_EN.get(r['scope'], r['scope'])), sbm,
                tex(r['pattern'].replace(';', ', ')) or '--', tex(r['pitfalls'].replace(';', ', ')) or '--',
                tex(tr_rq7[i]['finding_en'] + '. Runs: ' + tr_rq7[i]['seeds_en']) +
                (r' Statistical test.' if r['statistical_test'] == 'S' else '') +
                (r' Cites an RL-based defense.' if r['rl_defense_mentioned'] == 'cita' else '')))
    return write('rq7.tex', '\n'.join(out) + '\n')


def t_nonrl():
    out = []
    for i, r in nonrl.items():
        t = tr_nonrl[i]
        out.append(r'%s & %s & %s & %s & %s & %s & %s \\' % (
            i, tex(t['mechanism_en']), tex(t['granularity_en']), tex(t['signal_en']), tex(t['memory_en']),
            tex(t['attacks_en']) + (r' (adaptive: %s)' % {'S': 'yes', 'P': 'partly', 'N': 'no'}.get(r['adaptive_attack'], '?')),
            tex(t['result_en']) + r' \newline\textit{%s}' % tex(t['origin_en'])))
    return write('non_rl.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ S6 RQ2
CAT_ORDER = ['same-signal heuristic', 'fixed action', 'different-signal heuristic', 'random',
             'partial ablation', 'oracle']
CAT_TITLE = {'same-signal heuristic': 'Heuristic on the same signal',
             'fixed action': 'Fixed action that is itself a defense',
             'different-signal heuristic': 'Heuristic on a different signal',
             'random': 'Random policy', 'partial ablation': 'Partial ablation (replacement rule not described)',
             'oracle': 'Oracle only (outside $\\Pi_0$)'}


def t_rq2():
    out = []
    for gi, c in enumerate(CAT_ORDER):
        ids = [i for i, r in corpus.items() if r['rq2_category'] == c]
        if gi:
            out.append(r'\midrule')
        out.append(r'\multicolumn{5}{@{}l}{\textit{%s} (%d)} \\' % (CAT_TITLE[c], len(ids)))
        for i in ids:
            r, t = corpus[i], tr_rq2[i]
            res = r['rq2_closest_result'] or '--'
            if r['rq2_has_oracle'] == 'S' and c != 'oracle':
                res += ' (+ oracle)'
            out.append(r'%s & %s & %s & %s & %s \\' % (
                i + r' \newline ' + cite(i), tex(t['reference_en']), tex(t['result_en']), tex(res), tex(t['seeds_en'])))
    return write('rq2.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ S7 quality
def t_quality():
    out = []
    crit = ['QA%d' % k for k in range(1, 10)]
    for i in corpus:
        q = quality[i]
        out.append(r'%s & %s & %s & %s \\' % (i, cite(i), ' & '.join(SN[q[c]] for c in crit), q['total']))
    # column totals
    out.append(r'\midrule')
    for lab, v in (('met (S)', 'S'), ('partially met (P)', 'P'), ('not met (N)', 'N')):
        out.append(r'\multicolumn{2}{@{}l}{%s} & %s & \\' % (lab, ' & '.join(str(sum(quality[i][c] == v for i in corpus)) for c in crit)))
    return write('quality.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ S8 reliability
def kappa(a, b):
    n = len(a)
    labs = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labs)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def t_reliability():
    out = []
    for r in rows('reliability/interrater_agreement.csv'):
        out.append(r'%s & %s & %s & %s & %.1f\%% & %s & %s \\' % (
            r['round'], tex(r['stage']), tex(r['procedure']), r['n_decisions'], 100 * float(r['agreement']),
            r['kappa'], r['pabak'] or '--'))
    write('agreement.tex', '\n'.join(out) + '\n')

    # stage-1 2x2
    s = rows('reliability/stage1_blind_sample.csv')
    c = Counter((r['r1_binary'], r['r2_binary']) for r in s)
    lab = {'segue': 'proceed', 'exclui': 'exclude'}
    keys = sorted({k for pair in c for k in pair}, key=lambda x: x != 'segue')
    m = [r'R1: %s & %s & %d \\' % (lab.get(a, a), ' & '.join(str(c[(a, b)]) for b in keys), sum(c[(a, b)] for b in keys)) for a in keys]
    m.append(r'Total & %s & %d \\' % (' & '.join(str(sum(c[(a, b)] for a in keys)) for b in keys), len(s)))
    a_ = c[('segue', 'segue')]
    b_ = c[('segue', 'exclui')]
    c_ = c[('exclui', 'segue')]
    d_ = c[('exclui', 'exclui')]
    pos = 2 * a_ / (2 * a_ + b_ + c_)
    neg = 2 * d_ / (2 * d_ + b_ + c_)
    write('stage1_confusion.tex', '\n'.join(m) + '\n')
    defs = [r'\newcommand{\stageOneSpecific}{positive specific agreement is %.3f and negative specific agreement %.3f}' % (pos, neg)]

    # RQ2 round 2 confusion (R1 before consensus x R2)
    q = rows('reliability/r2_round2_rq2_agreement.csv')
    q = [r for r in q if r['r2'] != '?']
    cats = ['mesmo', 'fixa', 'outro', 'aleatoria', 'parcial', 'oraculo', 'nenhuma']
    en = {'mesmo': 'same signal', 'fixa': 'fixed', 'outro': 'diff.\\ signal', 'aleatoria': 'random',
          'parcial': 'partial', 'oraculo': 'oracle', 'nenhuma': 'none'}
    present = [k for k in cats if any(r['r1_before_consensus'] == k or r['r2'] == k for r in q)]
    other = sorted(({r['r1_before_consensus'] for r in q} | {r['r2'] for r in q}) - set(present))
    present += other
    cc = Counter((r['r1_before_consensus'], r['r2']) for r in q)
    m = []
    for a in present:
        m.append(r'%s & %s & %d \\' % (en.get(a, tex(a)), ' & '.join(str(cc[(a, b)]) if cc[(a, b)] else r'\textcolor{gray}{0}' for b in present),
                                       sum(cc[(a, b)] for b in present)))
    head = ' & '.join(en.get(b, tex(b)) for b in present)
    po, k = kappa([r['r1_before_consensus'] for r in q], [r['r2'] for r in q])
    write('rq2_confusion.tex', '\n'.join(m) + '\n')
    write('rq2_confusion_head.tex', head)
    write('rq2_confusion_ncol.tex', str(len(present)))
    defs.append(r'\newcommand{\rqTwoStats}{$n = %d$, observed agreement %.1f\%%, $\kappa = %.2f$}' % (len(q), 100 * po, k))
    write('reliability_defs.tex', '\n'.join(defs) + '\n')

    # final category of the disagreements, and agreement on subsets of the final corpus (before and after A30)
    back = {'same-signal heuristic': 'mesmo', 'fixed action': 'fixa', 'different-signal heuristic': 'outro',
            'random': 'aleatoria', 'partial ablation': 'parcial', 'oracle': 'oraculo', 'none': 'nenhuma'}
    final = {i: back[r['rq2_category']] for i, r in corpus.items()}
    pre = dict(final, **{'V2-4812': 'fixa'})   # coding before A30
    dis = [r for r in q if r['r1_before_consensus'] != r['r2'] and r['id'] in final]
    for name, z, col in (('rqTwoFinalRTwo', final, 'r2'), ('rqTwoFinalROne', final, 'r1_before_consensus'),
                         ('rqTwoPreRTwo', pre, 'r2'), ('rqTwoPreROne', pre, 'r1_before_consensus')):
        defs.append(r'\newcommand{\%s}{%d}' % (name, sum(z[r['id']] == r[col] for r in dis)))
    closest = {i for i, c in final.items() if c in ('mesmo', 'fixa')}
    strong = {i for i, c in final.items() if c in ('mesmo', 'fixa', 'outro') or corpus[i]['rq2_has_oracle'] == 'S'}
    for name, ids in (('rqTwoClosest', closest), ('rqTwoStrong', strong), ('rqTwoStrongPre', strong | {'V2-4812'})):
        z = [(r['r1_before_consensus'], r['r2']) for r in q if r['id'] in ids]
        po, k = kappa([a for a, _ in z], [b for _, b in z])
        defs.append(r'\newcommand{\%s}{%d of %d studies (%.1f\%%, $\kappa = %.2f$)}' % (
            name, sum(a == b for a, b in z), len(z), 100 * po, k))

    # quality round 2 per criterion
    qq = rows('reliability/r2_round2_quality_agreement.csv')
    m = []
    for crit in ['QA%d' % k for k in range(1, 10)]:
        z = [r for r in qq if r['criterion'] == crit and r['r2'] not in ('?', '')]
        po, k = kappa([r['r1'] for r in z], [r['r2'] for r in z])
        m.append(r'%s & %d & %.1f\%% & %.2f \\' % (crit, len(z), 100 * po, k))
    z = [r for r in qq if r['r2'] not in ('?', '')]
    po, k = kappa([r['r1'] for r in z], [r['r2'] for r in z])
    m.append(r'\midrule All & %d & %.1f\%% & %.2f \\' % (len(z), 100 * po, k))
    write('quality_agreement.tex', '\n'.join(m) + '\n')

    # quality: the 16 studies scored in both rounds, decisions valid in both
    both = [r for r in qq if r['r2_round1'] in ('S', 'P', 'N') and r['r2'] in ('S', 'P', 'N')]
    new = [r for r in qq if not r['r2_round1'] and r['r2'] in ('S', 'P', 'N')]
    p1, k1 = kappa([r['r1'] for r in both], [r['r2_round1'] for r in both])
    p2, k2 = kappa([r['r1'] for r in both], [r['r2'] for r in both])
    p3, k3 = kappa([r['r1'] for r in new], [r['r2'] for r in new])
    defs.append(r'\newcommand{\qualMatched}{%d decisions valid in both rounds, agreement rose from %.1f\%% ($\kappa = %.2f$) to '
                r'%.1f\%% ($\kappa = %.2f$); the ten new studies give %.1f\%% ($\kappa = %.2f$, %d decisions)}'
                % (len(both), 100 * p1, k1, 100 * p2, k2, 100 * p3, k3, len(new)))

    # outcome of the closest comparisons, complementary check (A30)
    o = rows('reliability/outcome_check_closest.csv')
    write('outcome_check.tex', '\n'.join(r'%s & %s & %s & %s & %s & %s \\' % (
        r['id'], r['r1'], r['r2'] + (' (%s)' % r['r2_conditional'] if r['r2_conditional'] else ''), r['final'],
        tex(r['r2_comparator']), tex(r['note']) or '--') for r in o) + '\n')
    v = [(r['r1'], r['r2']) for r in o if r['r2'] in ('A', 'N')]
    c = [(r['r1'], r['r2_conditional'] or r['r2']) for r in o]
    u = [(r['r1'], '?' if r['r2'] == 'NC' else r['r2']) for r in o]
    for name, z in (('outMain', v), ('outCond', c), ('outUnd', u)):
        po, k = kappa([a for a, _ in z], [b for _, b in z])
        defs.append(r'\newcommand{\%s}{%d of %d studies (%.1f\%%, $\kappa = %.2f$)}' % (name, sum(a == b for a, b in z), len(z), 100 * po, k))
    write('reliability_defs.tex', '\n'.join(defs) + '\n')

    # stage-2 consensus: disagreements of the exclusion and inclusion checks
    m = []
    for r in rows('reliability/stage2_consensus.csv'):
        if r['check'] not in ('A_exclusoes', 'B_inclusoes') or r['r1'] == r['r2_original']:
            continue
        chk = {'A_exclusoes': 'exclusion', 'B_inclusoes': 'inclusion'}[r['check']]
        r2o = r['r2_original'].replace('(sem PDF)', '(no PDF)')
        m.append(r'%s & %s & %s & %s & %s & %s \\' % (r['id'], chk, tex(r['r1']), tex(r2o),
                                                      tex(r['r2_revised']) or '--', tex(r['final_decision'])))
    write('stage2_consensus.tex', '\n'.join(m) + '\n')


# ------------------------------------------------------------------ S5.2 R1 x model extraction
LLM_TSV = 'reliability/original_pt/comparacao_fichamento_por_estudo.tsv'
STRONG = {'fixa', 'mesmo sinal', 'oráculo', 'outro sinal'}
# (label, RQ, column, transform, divergence pattern recorded in comparacao_fichamento_autor_vs_claude.md)
LLM_FIELDS = [
    ('Non-learned comparison: category', 'RQ2', 'cmp', None, 'R1 recorded more comparisons'),
    ('Any non-learned comparison', 'RQ2', 'cmp', lambda x: x != 'nenhuma', 'R1 {a} studies, model {b}'),
    ('Strong comparison (fixed, same signal, oracle, other signal)', 'RQ2', 'cmp', lambda x: x in STRONG,
     'R1 {a} studies, model {b}'),
    ('Learning mode (online/offline)', 'RQ3', 'modo', None, '--'),
    ('Horizon analysis', 'RQ3', 'horiz', None, 'R1 coded S in 45 studies the model coded N'),
    ('Learning budget reported (model side: QA7)', 'RQ3', 'orc', None,
     'R1 found a complete budget in 42 studies the model coded P or N'),
    ('Data required by the signal', 'RQ5', 'priv', None,
     "model coded ``updates only'' in 15 studies that use validation or test data on the server"),
    ('Test-set use', 'RQ6', 'vaz', None, "model left ``?'' in 25 studies that R1 decided"),
    ('Adaptive attack', 'RQ6', 'adapt', None, 'model assigned P more readily (8 studies)'),
    ('Seeds and statistics (single field)', 'RQ6', 'seeds', None,
     'model coded N where mean $\\pm$ s.d.\\ was reported (7 studies)'),
    ('Code availability', 'RQ6', 'code', None, '2 studies with code in supplementary material'),
]


def t_llm_agreement():
    with open(ROOT / LLM_TSV, newline='', encoding='utf-8') as f:
        data = list(csv.DictReader(f, delimiter='\t'))
    out = []
    for label, rq, col, tr, pattern in LLM_FIELDS:
        pairs = [(r[col + '_autor'], r[col + '_claude']) for r in data
                 if '?' not in (r[col + '_autor'], r[col + '_claude'])]
        if tr:
            pairs = [(tr(a), tr(b)) for a, b in pairs]
        a, b = [x for x, _ in pairs], [y for _, y in pairs]
        po, k = kappa(a, b)
        dis = sum(x != y for x, y in pairs)
        note = pattern.format(a=sum(map(bool, a)), b=sum(map(bool, b))) if tr else pattern
        out.append(r'%s & %s & %d & %d\%% & %d\%% (%d) & %.2f & %s \\' % (
            tex(label), rq, len(pairs), round(po * 100), round(dis / len(pairs) * 100), dis, k, note))
    write('llm_agreement.tex', '\n'.join(out) + '\n')
    c = Counter((r['vaz_autor'] == '?', r['vaz_claude'] == '?') for r in data)
    # outcome, in the final corpus, of the studies with ``?'' on at least one side for test-set use
    final = by_id('extraction/main_corpus.csv')
    amb = [r['id'] for r in data if '?' in (r['vaz_autor'], r['vaz_claude'])]
    kept = [i for i in amb if i in final]
    still = sum(final[i]['test_set_use'].strip().startswith('?') for i in kept)
    write('llm_counts.tex', ''.join(r'\newcommand{\%s}{%d}' % kv for kv in [
        ('nLlmStudies', len(data)), ('nLeakBoth', c[(False, False)]), ('nLeakModelQ', c[(False, True)]),
        ('nLeakROneQ', c[(True, False)]), ('nLeakBothQ', c[(True, True)]), ('nLeakAmb', len(amb)),
        ('nLeakAmbExcluded', len(amb) - len(kept)), ('nLeakAmbResolved', len(kept) - still),
        ('nLeakAmbStill', still)]) + '\n')


def t_sensitivity():
    text = (ROOT / 'reliability' / 'sensitivity_analysis.md').read_text(encoding='utf-8')
    tables = []
    cur = []
    for line in text.splitlines():
        if line.startswith('|'):
            cur.append([c.strip() for c in line.strip('|').split('|')])
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    rq2, concl, qual = tables[0], tables[1], tables[2]
    out = []
    for r in rq2[2:]:
        code = r[0].split('.')[0]
        hold = next(c for c in concl[2:] if c[0] == r[0])
        allyes = all(x == 'yes' for x in hold[1:])
        out.append(r'%s & %s & %s & %s \\' % (code, tex(r[0].split('. ', 1)[1]),
                                               ' & '.join(r[1:]), 'all' if allyes else tex(','.join(hold[1:]))))
    write('sensitivity_rq2.tex', '\n'.join(out) + '\n')
    out = []
    for r in qual[2:]:
        out.append(r'%s & %s \\' % (tex(r[0]), ' & '.join(r[1:])))
    write('sensitivity_quality.tex', '\n'.join(out) + '\n')


# ------------------------------------------------------------------ Appendix A
def t_index():
    sections = [('Main synthesis (77 studies)', list(corpus)),
                ('RQ7 corpus (34 works)', list(rq7)),
                ('Non-RL adaptive defenses (7 studies, outside the main synthesis)', list(nonrl))]
    out = []
    csv_rows = []
    for si, (name, ids) in enumerate(sections):
        if si:
            out.append(r'\midrule')
        out.append(r'\multicolumn{5}{@{}l}{\textit{%s}} \\' % name)
        for i in ids:
            m = meta(i)
            out.append(r'%s & %s & %s & %s & %s \\' % (i, cite(i), tex(first_author(m['authors'])) + ' (%s)' % m['year'],
                                                     tex(m['title']), doi_link(m['doi'])))
            csv_rows.append([i, name.split(' (')[0], refnum.get(i, ''), m['authors'], m['year'], m['title'], m['venue'], m['doi']])
    write('study_index.tex', '\n'.join(out) + '\n')
    with open(ROOT / 'extraction' / 'study_index.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['id', 'set', 'paper_reference', 'authors', 'year', 'title', 'venue', 'doi_or_arxiv'])
        w.writerows(csv_rows)
    cited = sum(1 for i in corpus if refnum.get(i))
    write('index_counts.tex', r'\newcommand{\nCitedMain}{%d}\newcommand{\nUncitedMain}{%d}' % (cited, len(corpus) - cited))


def main():
    t_amendments()
    t_flow()
    t_prisma_s()
    t_exclusion_reasons()
    t_stage1_methods()
    t_stage2_exclusions()
    t_rq7()
    t_nonrl()
    t_rq2()
    t_quality()
    t_reliability()
    t_llm_agreement()
    t_sensitivity()
    t_index()
    chars = set()
    for p in OUT.glob('*.tex'):
        chars |= {c for c in p.read_text(encoding='utf-8') if ord(c) > 127}
    print('wrote', len(list(OUT.glob('*.tex'))), 'fragments to', OUT.relative_to(ROOT))
    print('non-ASCII characters used:', ''.join(sorted(chars)))


if __name__ == '__main__':
    main()
