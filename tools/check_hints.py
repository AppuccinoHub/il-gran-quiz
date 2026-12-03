#!/usr/bin/env python3
"""Fail if any clue hint gives away the answer, the clue text contains the
answer, or the word bank lacks real distractors.

Looks at the level bank and the classic boards (main clues and alternates).
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from igq_norm import hint_leak_reasons, clue_contains_answer, real_distractors, norm

def load_all():
    script = r'''
const fs=require("fs"); const vm=require("vm");
const ctx={window:{}};
vm.runInNewContext(fs.readFileSync("bank.js","utf8"), ctx);
const html=fs.readFileSync("teacher.html","utf8");
const start=html.indexOf("function C(");
const altsEnd=html.indexOf("ALTS.forEach", html.indexOf("var ALTS="));
vm.runInNewContext(html.slice(start, altsEnd)+"; this.DEFAULT=DEFAULT; this.ALTS=ALTS;", ctx);
const boardClues=[];
ctx.DEFAULT.boards.forEach((b,bi)=>b.cats.forEach((cat,ci)=>cat.clues.forEach((cl,ri)=>{
  boardClues.push({src:"board", board:b.name, cat:cat.name, row:ri, kind:"main", q:cl.q,a:cl.a,h:cl.h,w:cl.w||[]});
  const alist=(ctx.ALTS[bi]&&ctx.ALTS[bi][ci]&&ctx.ALTS[bi][ci][ri])||[];
  alist.forEach((al,ai)=>boardClues.push({src:"board", board:b.name, cat:cat.name, row:ri, kind:"alt"+ai, q:al.q,a:al.a,h:al.h,w:al.w||[]}));
})));
process.stdout.write(JSON.stringify({bank:ctx.window.IGQ_BANK, boardClues}));
'''
    raw = subprocess.check_output(['node', '-e', script], cwd=str(ROOT))
    return json.loads(raw)

def loc(c):
    if c.get('src') == 'board':
        return f"{c['board']} · {c['cat']} · {c.get('kind')}"
    return f"L{c.get('lv')} · {c.get('cat')} · {c.get('id','')}"

def main():
    data = load_all()
    clues = []
    for c in data['bank']:
        if c.get('draft'):
            continue
        clues.append({**c, 'src': 'bank'})
    clues.extend(data['boardClues'])

    errors = []
    for c in clues:
        q, a, h, w = c.get('q') or '', c.get('a') or '', c.get('h') or '', c.get('w') or []
        for r in hint_leak_reasons(h, a, q):
            errors.append(f"{r} [{loc(c)}] Q: {q} A: {a} H: {h}")
        if clue_contains_answer(q, a):
            errors.append(f"clue text contains the answer [{loc(c)}] Q: {q} A: {a}")
        if len(real_distractors(w, a)) < 2:
            errors.append(f"word bank needs 2 real distractors [{loc(c)}] A: {a} w: {w}")

    print(f'Checked {len(clues)} approved bank clues and classic-board clues (including alternates).')
    if errors:
        print(f'FAILED ({len(errors)}):')
        for e in errors[:80]:
            print(' -', e)
        if len(errors) > 80:
            print(f' ... and {len(errors)-80} more')
        sys.exit(1)
    print('OK: no hint contains the answer or the article+noun combination; no clue text contains the answer; every word bank has at least two real distractors.')

if __name__ == '__main__':
    main()
