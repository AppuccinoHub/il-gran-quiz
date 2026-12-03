#!/usr/bin/env python3
"""Check that Level 1 and 2 clues have short answers and no advanced tenses."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAST = re.compile(
    r'\b(?:ho|hai|ha|abbiamo|avete|hanno)\s+(?:[A-Za-zàèéìòóù]+(?:ato|uto|ito)|fatto|detto|scritto|letto|preso|visto|messo)\b'
    r'|\b(?:mangiato|parlato|studiato|giocato|guardato|visitato|bevuto|andato|andata)\b',
    re.I)
COND = re.compile(r'\b(?:vorrei|vorresti|vorrebbe|potrei|dovrei|sarei|avrei)\b', re.I)
FUT = re.compile(r'\b(?:sarò|sarai|sarà|avrò|avrai|parlerò|andrò)\b', re.I)

def load_bank():
    text = (ROOT/'bank.js').read_text()
    i = text.find('window.IGQ_BANK=')
    return json.loads(text[i+len('window.IGQ_BANK='):].rstrip().rstrip(';'))

def main():
    bank = load_bank()
    errors = []
    n = 0
    for c in bank:
        if str(c.get('lv')) not in ('1', '2') or c.get('draft'):
            continue
        n += 1
        a = (c.get('a') or '').strip()
        nw = len(a.split())
        if nw > 4:
            errors.append(f">4 words L{c['lv']} {c.get('cat')}: {c.get('q')} => {a}")
        qa = (c.get('q') or '') + ' ' + a
        if PAST.search(qa) or COND.search(qa) or FUT.search(qa):
            errors.append(f"advanced tense L{c['lv']} {c.get('cat')}: {c.get('q')} => {a}")
        if not c.get('h') or len(c.get('w') or []) < 2:
            errors.append(f"missing hint/bank L{c['lv']}: {c.get('q')}")
        if a in (c.get('w') or []):
            errors.append(f"answer in word bank L{c['lv']}: {c.get('q')}")
    print(f'Checked {n} approved L1/L2 clues.')
    if errors:
        print(f'FAILED ({len(errors)}):')
        for e in errors:
            print(' -', e)
        sys.exit(1)
    print('OK: no L1/L2 answer is longer than 4 words; no passato prossimo, conditional, or future in L1/L2 questions or answers; every clue has a hint and word bank.')

if __name__ == '__main__':
    main()
