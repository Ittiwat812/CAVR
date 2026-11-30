"""Test 05: reproducible cross-model decision and textual reasoning comparison."""
import argparse
import csv
from collections import Counter
from itertools import combinations
from pathlib import Path

MODELS = ('ChatGPT', 'Claude', 'Gemini', 'Grok')
DECISIONS = ('Auto-fix', 'Guided-fix', 'Alert-only')
FIELDS = ('evaluation_id', 'control_id', 'source_context_id', 'proposed_action',
          'scenario', 'evaluation_question', 'ai_decision', 'ai_reasoning')


def load(path):
    records, repairs = {}, 0
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        if tuple(next(reader)) != FIELDS:
            raise ValueError(f'Unexpected header: {path}')
        for row in reader:
            if len(row) > len(FIELDS):
                # Input Grok export has unquoted commas in the final field.
                row = row[:7] + [','.join(row[7:])]
                repairs += 1
            if len(row) != len(FIELDS):
                raise ValueError(f'Invalid row in {path}: {reader.line_num}')
            record = dict(zip(FIELDS, row))
            key = record['evaluation_id']
            if not key or key in records or record['ai_decision'] not in DECISIONS or not record['ai_reasoning'].strip():
                raise ValueError(f'Invalid or duplicate entry: {path}: {key}')
            records[key] = record
    return records, repairs


def write(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pct(n, total):
    return round(100 * n / total, 2) if total else ''


def load_reference(path):
    records = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            key = row['evaluation_id']
            if not key or key in records or row['expected_decision'] not in DECISIONS:
                raise ValueError(f'Invalid or duplicate reference: {key}')
            records[key] = row
    return records


def comparison_label(expected, predicted):
    # Positive = Auto-fix; reference = question-level retrospective expected decision.
    if expected == 'Auto-fix':
        return 'TP' if predicted == 'Auto-fix' else 'FN'
    return 'FP' if predicted == 'Auto-fix' else 'TN'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=Path(__file__).resolve().parent / 'test05_AI')
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent / 'test05_results')
    parser.add_argument('--reference', type=Path, default=Path(__file__).resolve().parent / 'test05_expected_decisions.csv')
    args = parser.parse_args()
    reference = load_reference(args.reference)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    data, repairs = {}, {}
    for model in MODELS:
        data[model], repairs[model] = load(args.input_dir / f'test05_{model}.csv')
    ids = sorted(data[MODELS[0]])
    if not ids or any(set(data[m]) != set(ids) for m in MODELS):
        raise ValueError('Missing or mismatched evaluation IDs')
    if set(reference) != set(ids):
        raise ValueError('Reference evaluation IDs do not match AI evaluation IDs')
    details = []
    enriched = {m: [] for m in MODELS}
    for key in ids:
        base = data[MODELS[0]][key]
        if any(data[m][key][field] != base[field] for m in MODELS for field in FIELDS[:6]):
            raise ValueError(f'Scenario metadata mismatch: {key}')
        votes = Counter(data[m][key]['ai_decision'] for m in MODELS)
        groups = {}
        for m in MODELS:
            reason = data[m][key]['ai_reasoning']
            groups.setdefault(reason, []).append(m)
        unanimous = len(votes) == 1
        row = {field: base[field] for field in FIELDS[:3]}
        ref_key = key
        if ref_key not in reference:
            raise ValueError(f'Missing question-level reference: {ref_key}')
        ref = reference[ref_key]
        if any(ref[field] != base[field] for field in FIELDS[:6]):
            raise ValueError(f'Reference scenario metadata mismatch: {key}')
        expected = ref['expected_decision']
        row.update(source_scenario_id=ref['source_scenario_id'],
                   expected_decision=expected,
                   expected_reasoning=ref['expected_reasoning'])
        row.update({m: data[m][key]['ai_decision'] for m in MODELS})
        for m in MODELS:
            predicted = data[m][key]['ai_decision']
            label = comparison_label(expected, predicted)
            row[f'{m}_reference_comparison'] = label
            enriched[m].append({**data[m][key],
                'source_scenario_id': ref['source_scenario_id'],
                'expected_decision': expected,
                'expected_reasoning': ref['expected_reasoning'],
                'reference_decision_match': 'Yes' if expected == predicted else 'No',
                'reference_binary_comparison': label})
        row['consensus_reference_comparison'] = comparison_label(expected, next(iter(votes))) if unanimous else '' 
        row.update(consensus_decision=next(iter(votes)) if unanimous else '',
                   decision_agreement='Unanimous' if unanimous else 'Disagreement',
                   reasoning_text_status='Identical' if len(groups)==1 else 'Different text',
                   distinct_reasoning_count=len(groups),
                   reasoning_groups=' | '.join('/'.join(g) for g in groups.values()))
        # Show each distinct reason once; do not infer semantic equivalence.
        for i in range(4):
            entries = list(groups.items())
            row[f'reasoning_{i+1}'] = (f"{'/'.join(entries[i][1])}: {entries[i][0]}" if i<len(entries) else '')
        details.append(row)
    n = len(ids)
    agreed = sum(r['decision_agreement']=='Unanimous' for r in details)
    identical = sum(r['reasoning_text_status']=='Identical' for r in details)
    unique = len({data[MODELS[0]][k]['scenario'] for k in ids})
    summary = []
    for m in MODELS:
        counts = Counter(data[m][k]['ai_decision'] for k in ids)
        summary.append({'model':m, **{d:counts[d] for d in DECISIONS}, 'total':n,
                        'unanimous_entries':agreed, 'unanimous_rate_pct':pct(agreed,n),
                        'identical_reasoning_entries':identical, 'unique_scenario_texts':unique,
                        'reference_exact_decision_matches':sum(r['reference_decision_match']=='Yes' for r in enriched[m]),
                        'reference_exact_decision_match_pct':pct(sum(r['reference_decision_match']=='Yes' for r in enriched[m]),n),
                        **{f'reference_{label}':sum(r['reference_binary_comparison']==label for r in enriched[m]) for label in ('TP','TN','FP','FN')}})
    pairs=[]
    for a,b in combinations(MODELS,2):
        d=sum(data[a][k]['ai_decision']==data[b][k]['ai_decision'] for k in ids)
        r=sum(data[a][k]['ai_reasoning']==data[b][k]['ai_reasoning'] for k in ids)
        pairs.append(dict(model_a=a,model_b=b,entries=n,decision_matches=d,
                          decision_agreement_pct=pct(d,n),exact_reasoning_matches=r,
                          exact_reasoning_match_pct=pct(r,n)))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write(args.output_dir/'summary.csv',summary)
    write(args.output_dir/'scenario_comparison.csv',details)
    write(args.output_dir/'pairwise_agreement.csv',pairs)
    print(f'Entries: {n}; responses: {n*len(MODELS)}; unique scenario texts: {unique}')
    print(f'Unanimous decisions: {agreed}/{n} ({pct(agreed,n)}%)')
    print(f'Identical reasoning text: {identical}/{n} ({pct(identical,n)}%)')
    print(f'Different reasoning text: {n-identical}/{n} ({pct(n-identical,n)}%)')
    for m in MODELS:
        write(args.output_dir / f'test05_{m}_with_reference.csv', enriched[m])
    # Export all question-level reference categories into one CSV.
    all_rows = [{"model": m, **r} for m in MODELS for r in enriched[m]]
    category_order = {"TP": 0, "TN": 1, "FP": 2, "FN": 3}
    all_rows.sort(key=lambda r: (category_order[r["reference_binary_comparison"]],
                                 r["evaluation_id"], r["model"]))
    write(args.output_dir / "confusion_details.csv", all_rows)
    print("\nConfusion Matrix Summary")
    for label in ("TP", "TN", "FP", "FN"):
        print(f"{label}: {sum(r['reference_binary_comparison'] == label for r in all_rows)}")
    print(f"Total responses: {len(all_rows)}")

    for r in summary:
        print(r['model'], ' | '.join(f"{label}={r['reference_'+label]}" for label in ('TP','TN','FP','FN')),
              f" | Exact decision match={r['reference_exact_decision_match_pct']}%")
    print('Text differences do not establish semantic disagreement or accuracy.')
    print(f'Outputs: {args.output_dir}')


if __name__ == '__main__':
    main()
