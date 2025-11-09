#!/usr/bin/env python3
import re
import json
import sys
from pathlib import Path

def parse(md_text: str):
    pat = re.compile(r'^###\s*(\d+)\.\s*"([^"]+)"\s*\n\*\*Результат:\*\*\s*(.*?)\n(?:-.*\n)*?\*\*Score:\*\*\s*([0-9\.]+).*?\n\*\*Оценка: (\d)\*\*', re.M | re.S)
    out = {}
    for m in pat.finditer(md_text):
        num = int(m.group(1))
        q = m.group(2).strip()
        prod = m.group(3).strip()
        try:
            score = float(m.group(4))
        except Exception:
            score = 0.0
        try:
            grade = int(m.group(5))
        except Exception:
            grade = -1
        out[num] = { 'query': q, 'product': prod, 'score': score, 'grade': grade }
    return out

def main():
    if len(sys.argv) < 3:
        print("Usage: compare_evals.py <old.md> <new.md>")
        sys.exit(1)
    old_path = Path(sys.argv[1])
    new_path = Path(sys.argv[2])
    old = old_path.read_text(encoding='utf-8')
    new = new_path.read_text(encoding='utf-8')
    old_map = parse(old)
    new_map = parse(new)
    diffs = []
    keys = sorted(set(old_map.keys()) | set(new_map.keys()))
    for k in keys:
        o = old_map.get(k)
        n = new_map.get(k)
        if not o or not n:
            diffs.append({'num': k, 'type': 'missing', 'in_old': bool(o), 'in_new': bool(n)})
            continue
        if (o['product'] != n['product']) or (o['grade'] != n['grade']):
            diffs.append({
                'num': k,
                'query': n['query'],
                'old_product': o['product'], 'new_product': n['product'],
                'old_grade': o['grade'], 'new_grade': n['grade']
            })
    print(json.dumps(diffs, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()


