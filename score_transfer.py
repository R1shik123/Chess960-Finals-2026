"""Score only the complete paired schedule, with each layout as one sample."""
import itertools
import json
import pathlib
import statistics

bots = ['t13v2', 't13s', 't13n']
opponents = ['calvar', 'quiet', 'f1c', 'fairy']
layouts = [7,209,62,891,569,85,328,647,397,809,660,379]
scores = {}
prefixes = {}
faults = []
for path in pathlib.Path('reports').rglob('*.jsonl'):
    for line in path.read_text().splitlines():
        row = json.loads(line)
        layout = row['position_id']
        prefix = row['prefix']
        key = (row['bot'], row['opponent'], layout, bool(prefix), row['white'])
        assert key not in scores and len(prefix) in (0,2)
        assert prefixes.setdefault((layout,bool(prefix)),prefix) == prefix
        result = row['result']
        assert result in ('1-0','0-1','1/2-1/2')
        score = 0.5 if result == '1/2-1/2' else float((result == '1-0') == bool(row['white']))
        assert score == row['score']
        scores[key] = score
        if row['error'] or any(word in row['reason'].lower() for word in ('timeout','illegal','failed','crash','invalid')):
            faults.append((key,row['reason']))

expected = set(itertools.product(bots,opponents,layouts,[False,True],[0,1]))
if scores.keys() != expected:
    raise SystemExit(f'Incomplete schedule: {len(scores)} of 576 records. No ranking.')

def mean(bot, rivals=opponents, starts=layouts, modes=(False,True)):
    return statistics.mean(scores[bot,rival,start,mode,white]
        for rival,start,mode,white in itertools.product(rivals,starts,modes,[0,1]))

print('## Atomic960 transfer screen — 576 games on 12 layouts')
print('Points percentage with draws worth half. All four opponents weighted equally.\n')
print('| Bot | Total | Normal | Two-ply | Calvar | Quiet | F1c | Fairy skill 0 |')
print('|---|---|---|---|---|---|---|---|')
for bot in sorted(bots,key=mean,reverse=True):
    values = [mean(bot),mean(bot,modes=[False]),mean(bot,modes=[True])]
    values.extend(mean(bot,[rival]) for rival in opponents)
    print('|',bot,'|',' | '.join(f'{v:.1%}' for v in values),'|')

print('\n### Matched differences by layout')
print('Two-sided exact sign flips on the 12 layout differences. Bonferroni correction for three comparisons.\n')
for a,b in itertools.combinations(bots,2):
    gaps = [mean(a,starts=[n])-mean(b,starts=[n]) for n in layouts]
    extreme = sum(abs(sum(s*d for s,d in zip(signs,gaps))) >= abs(sum(gaps))-1e-9
                  for signs in itertools.product([-1,1],repeat=len(gaps)))
    adjusted = min(1,3*extreme/2**len(gaps))
    print(f'- {a} minus {b} {100*statistics.mean(gaps):+.1f} percentage points, adjusted p = {adjusted:.4f}')
print(f'\nReferee faults recorded: {len(faults)}.')
for fault in faults[:20]:
    print('-',fault)
print('\nTreat faults as requiring review. Prior mirror exposure limits independence. A score lead alone is inconclusive. Keep the registered direct-match rule for selection.')
