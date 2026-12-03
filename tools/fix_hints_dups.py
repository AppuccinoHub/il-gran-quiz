#!/usr/bin/env python3
"""Rewrite leaking hints, replace near-duplicate targets, and repair word banks / clue text."""
import json, re, subprocess, sys, copy
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from igq_norm import (
    norm, tokens, has_phrase, core_of, article_of, noun_from_question,
    hint_leak_reasons, clue_contains_answer, real_distractors, target_keys, ARTICLES,
)

def load_all():
    script = r'''
const fs=require("fs"); const vm=require("vm");
const ctx={window:{}};
vm.runInNewContext(fs.readFileSync("bank.js","utf8"), ctx);
const html=fs.readFileSync("teacher.html","utf8");
const start=html.indexOf("function C(");
const altsStart=html.indexOf("var ALTS=");
const altsEnd=html.indexOf("ALTS.forEach", altsStart);
vm.runInNewContext(html.slice(start, altsEnd)+"; this.DEFAULT=DEFAULT; this.ALTS=ALTS;", ctx);
process.stdout.write(JSON.stringify({
  courses: ctx.window.IGQ_COURSES,
  bank: ctx.window.IGQ_BANK,
  boards: ctx.DEFAULT.boards,
  alts: ctx.ALTS
}));
'''
    return json.loads(subprocess.check_output(['node', '-e', script], cwd=str(ROOT)))


# ---------- hints ----------
VOWELS = set('aeiouàèéìòù')

def looks_feminine(noun):
    n = (noun or '').lower()
    if n.endswith('ista') or n.endswith('ma'):
        return False
    return n.endswith('a') or n.endswith('à') or n.endswith('e') and n in {
        'madre','classe','lezione','fame','sete','notte','gente','frase'
    } or n.endswith('ione')

def looks_special_masc(noun):
    n = (noun or '').lower()
    return bool(re.match(r'^(z|gn|ps|x|y|s[bcdfghjklmnpqrstvwxyz])', n))

def starts_vowel(noun):
    n = (noun or '').lower()
    return bool(n) and n[0] in VOWELS

def cap_noun(noun):
    n = noun or ''
    if not n:
        return n
    return n[0].upper() + n[1:]

def gender_start_hint(noun):
    if not noun:
        return 'Match the form to the gender of the noun and the letter it starts with.'
    cap = cap_noun(noun)
    if starts_vowel(noun):
        if looks_feminine(noun):
            return f'{cap} is feminine and starts with a vowel.'
        return f'{cap} is masculine and starts with a vowel.'
    if looks_special_masc(noun) and not looks_feminine(noun):
        return f'{cap} is masculine and starts with a special sound (z, s+consonant, gn, or ps).'
    if looks_feminine(noun) or noun.lower().endswith('a'):
        return f'{cap} is feminine and starts with a consonant.'
    return f'{cap} is masculine and starts with a regular consonant.'

def strip_spans(text, phrases):
    """Remove each phrase (accent/case-insensitive) from text."""
    if not text:
        return text
    # work on original text, remove longest phrases first
    spans = sorted({p for p in phrases if p}, key=len, reverse=True)
    out = text
    for p in spans:
        # build a loose regex from the normalized phrase
        parts = tokens(p)
        if not parts:
            continue
        pat = r"[\s''’]*".join(re.escape(x) for x in parts)
        out = re.sub(pat, ' ', out, flags=re.I)
        # also raw
        out = re.sub(re.escape(p), ' ', out, flags=re.I)
    out = re.sub(r'\s+', ' ', out)
    out = re.sub(r'\s*[:→,\-–]+\s*$', '', out)
    out = re.sub(r'[:→]\s*[.:;]*\s*$', '', out)
    out = re.sub(r'\(\s*\)', '', out)
    out = re.sub(r'\s{2,}', ' ', out).strip(' -:;,.')
    if out and out[-1] not in '.!?':
        out = out + '.'
    return out

def phrases_to_strip(answer, question):
    ps = [answer, norm(answer)]
    if article_of(answer) and core_of(answer):
        ps.append(article_of(answer) + ' ' + core_of(answer))
    for combo in [article_of(answer)+' '+noun_from_question(question)]:
        if noun_from_question(question):
            ps.append(combo)
    # l'acqua / l’acqua
    if answer:
        ps.append(answer.replace("'", "’"))
        ps.append(answer.replace("’", "'"))
    return [p for p in ps if p and len(p) >= 1]

def conj_hint(q, a):
    ql = q or ''
    tense = 'present tense'
    if re.search(r'imperfett|used to', ql, re.I):
        tense = 'the imperfect'
    elif re.search(r'passato prossimo|ieri', ql, re.I):
        tense = 'the passato prossimo'
    elif re.search(r'passato remoto', ql, re.I):
        tense = 'the passato remoto'
    elif re.search(r'\bfutur', ql, re.I):
        tense = 'the future'
    elif re.search(r'congiuntiv|che tu|penso che', ql, re.I):
        tense = 'the subjunctive'
    m = re.search(r'coniuga:\s*(.+?)\s*\+\s*([a-zàèéìòù]+)', ql, re.I)
    person = ''
    inf = ''
    if m:
        person = m.group(1).strip()
        inf = m.group(2).strip()
    else:
        m = re.search(r'\(([^)]*(?:essere|avere|volere|dovere|potere|andare|fare|mangiare|parlare|studiare|giocare|uscire)[^)]*)\)', ql, re.I)
        # "I want / volere"
        m2 = re.search(r'\(([^)]+)\)', ql)
        if m2 and re.search(r'io|tu|lui|lei|noi|voi|loro|i want|you|we |they |he |she |present|imperfett|volere|avere|essere|dovere|potere|andare|mangiare|parlare', m2.group(1), re.I):
            cue = m2.group(1)
            return f'Use {tense} for the subject in this sentence. The English or the verb in parentheses tells you which verb to use.'
    if inf and person:
        return f'Use {tense} of {inf} for {person}.'
    if inf:
        return f'Use {tense} of {inf} for this subject.'
    return f'Use {tense} for this subject. The ending must match who is doing the action.'

def rewrite_hint(q, a, h):
    h = (h or '').strip()
    if h and not hint_leak_reasons(h, a, q):
        return h, False
    ql = q or ''
    noun = noun_from_question(ql)
    # article / a-an / the + noun
    if (noun and (re.search(r'the\s*\+|articolo|un,\s*una|a/an|a / an|Ho _{2,}|C’è _{2,}|C\'è _{2,}', ql, re.I)
                  or (len(tokens(a)) == 1 and tokens(a)[0] in ARTICLES)
                  or (article_of(a) and core_of(a) and core_of(a) == noun))):
        return gender_start_hint(noun), True
    if re.search(r'che cosa significa|what does|in inglese|in english', ql, re.I):
        return 'Think of the English meaning of the Italian word or phrase in quotes.', True
    if re.search(r'come si dice', ql, re.I):
        return 'Say it in Italian. Keep the article if the answer needs one.', True
    if re.search(r'^coniuga:|io \+|tu \+|lui \+|lei \+|noi \+|voi \+|loro \+', ql, re.I) or re.search(r'\((?:.*\b(?:volere|avere|essere|dovere|potere|mangiare|parlare|studiare|andare|uscire|giocare|prendere|fare)\b.*)\)', ql, re.I):
        return conj_hint(ql, a), True
    if re.search(r'\bpiace|\bpiacciono', a, re.I) or re.search(r'\(like\)', ql, re.I):
        return 'Use the singular form when one thing is liked, and the plural form when more than one thing is liked.', True
    # strip the answer from the old hint and keep what remains if it still helps
    if h:
        leftover = strip_spans(h, phrases_to_strip(a, q))
        if leftover and not hint_leak_reasons(leftover, a, q) and len(re.sub(r'[^A-Za-zÀ-ÿ]', '', leftover)) >= 12:
            return leftover, True
    if re.search(r'_{2,}', ql):
        return 'Read the whole sentence. The English in parentheses, if there is any, tells you what belongs in the blank — say it in Italian.', True
    return 'Read the question carefully and give the short answer it is asking for, without copying a full sentence from the hint.', True


# ---------- word banks ----------
FOOD = ['la pizza', 'la pasta', 'il panino', 'il gelato', 'il pane', 'il caffè', 'l’acqua', 'la frutta']
SCHOOL = ['la scuola', 'il libro', 'la penna', 'il quaderno', 'lo zaino', 'l’aula', 'la lezione']
FAMILY = ['la madre', 'il padre', 'il fratello', 'la sorella', 'i nonni', 'la zia']
GREET = ['Buon Natale', 'Buon compleanno', 'Buona Pasqua', 'Buon anno', 'Buone feste', 'Arrivederci', 'Buongiorno', 'Buonasera']
ART_OPTS = ['il', 'lo', 'la', "l'", 'i', 'gli', 'le', 'un', 'uno', 'una', "un'"]
PREPS = ['a', 'in', 'di', 'da', 'su', 'con', 'per']
VERBS = ['parlo', 'parli', 'parla', 'studio', 'studia', 'mangio', 'mangi', 'mangia', 'vado', 'vai', 'va', 'sono', 'sei', 'è', 'ho', 'hai', 'ha']
EN_MEANING = ['thank you', 'goodbye', 'please', 'good morning', 'good night', 'friend', 'school', 'family', 'today', 'water']

def topic_pool(q, a):
    blob = norm(q + ' ' + a)
    if re.search(r'buon|augur|natale|pasqua|compleanno|feste', blob):
        return GREET
    if re.search(r'pizza|pasta|cibo|mang|colazione|pranzo|cena|gelato|pane|latte|acqua|caff', blob):
        return FOOD
    if re.search(r'scuol|aula|libro|penna|quaderno|zaino|lezione|materia', blob):
        return SCHOOL
    if re.search(r'famigl|madre|padre|fratell|sorel|nonn|zia|zio|cugino', blob):
        return FAMILY
    if len(tokens(a)) == 1 and tokens(a)[0] in ARTICLES:
        return ART_OPTS
    if tokens(a) and tokens(a)[0] in PREPS:
        return PREPS
    if re.search(r'che cosa significa|what does|in english', q or '', re.I) and re.search(r'^[a-z ]+$', a or '', re.I) and not re.search(r'[àèéìòù]', a or ''):
        return EN_MEANING
    return SCHOOL + FAMILY[:3]

def fix_word_bank(q, a, w):
    cleaned = []
    seen = {norm(a)}
    for item in w or []:
        k = norm(item)
        if not k or k in seen:
            continue
        # drop English 'home' padding unless the clue truly asks for an English meaning
        meaning = bool(re.search(r'che cosa significa|what does|in inglese|in english', q or '', re.I))
        english = meaning and bool(re.match(r"^[A-Za-z][A-Za-z \-'’?!]*$", (a or '').strip())) and not re.search(r'[àèéìòù]', a or '')
        if k == 'home' and not english:
            continue
        seen.add(k)
        cleaned.append(item)
    pool = topic_pool(q, a)
    for item in pool:
        if len(cleaned) >= 3:
            break
        k = norm(item)
        if not k or k in seen:
            continue
        seen.add(k)
        cleaned.append(item)
    return cleaned[:3]


# ---------- clue text containing the answer ----------
PAREN_CUES = {
    'the befana': 'January 6 visitor',
    'befana': 'January 6 visitor',
    'cappuccino': 'a coffee with milk foam',
    'picnic': 'an outdoor meal',
    'pasta': 'a first-course dish',
    'serie a': 'the top soccer league',
    'gelato': 'Italian ice cream',
}

def fix_clue_text(q, a):
    if not clue_contains_answer(q, a):
        return q, False
    new = q
    # rewrite parentheses that contain the answer
    def repl(m):
        inner = m.group(1)
        if has_phrase(norm(inner), norm(a)) or has_phrase(norm(a), norm(inner)) or norm(a) in norm(inner):
            key = norm(inner)
            return '(' + PAREN_CUES.get(key, 'see the English idea — say it in Italian') + ')'
        return m.group(0)
    new = re.sub(r'\(([^)]+)\)', repl, new)
    if not clue_contains_answer(new, a):
        return new, True
    # "X o Y?" choice questions that include the answer: drop the answer from the question
    if re.search(r'\bo\b', new, re.I) and has_phrase(norm(new), norm(a)):
        # e.g. Marco ha fame o ha sete? / answer ha sete
        new2 = re.sub(re.escape(a), '___', new, flags=re.I)
        if not clue_contains_answer(new2, a):
            return new2, True
    # Che cosa significa «la pizza»? / pizza — ask for the English with a different item later; here soften quotes
    m = re.search(r'«([^»]+)»', new)
    if m and has_phrase(norm(m.group(1)), norm(a)):
        # change the answer side is handled in dups; for now use a meaning cue
        pass
    if not clue_contains_answer(new, a):
        return new, True
    return new, clue_contains_answer(q, a) and not clue_contains_answer(new, a)


# ---------- duplicate replacement ----------
# New lexical items at L1/L2 (present tense, short answers)
NEW_NOUNS_L1 = [
    ('formaggio', 'il formaggio', 'cheese', 'il burro', 'la marmellata'),
    ('pollo', 'il pollo', 'chicken', 'il pesce', 'la carne'),
    ('latte', 'il latte', 'milk', 'l’acqua', 'il succo'),
    ('nonna', 'la nonna', 'grandmother', 'la zia', 'la mamma'),
    ('cugino', 'il cugino', 'cousin', 'lo zio', 'il papà'),
    ('quaderno', 'il quaderno', 'notebook', 'il libro', 'la penna'),
    ('banco', 'il banco', 'desk', 'la sedia', 'l’aula'),
    ('matita', 'la matita', 'pencil', 'la penna', 'il quaderno'),
    ('stazione', 'la stazione', 'station', 'la piazza', 'la chiesa'),
    ('farmacia', 'la farmacia', 'pharmacy', 'il mercato', 'la scuola'),
    ('pane', 'il pane', 'bread', 'il riso', 'la pasta'),
    ('frutta', 'la frutta', 'fruit', 'la verdura', 'il dolce'),
    ('inverno', 'l’inverno', 'winter', 'l’estate', 'la primavera'),
    ('autunno', 'l’autunno', 'autumn', 'l’inverno', 'l’estate'),
    ('negozio', 'il negozio', 'store', 'il bar', 'il parco'),
    ('chiave', 'la chiave', 'key', 'la porta', 'la borsa'),
    ('orologio', 'l’orologio', 'watch / clock', 'il telefono', 'il libro'),
    ('finestra', 'la finestra', 'window', 'la porta', 'la sedia'),
]

L1_VERBS = [  # io, tu, lui only for -are; plus essere/avere/high-freq
    ('parlare', {'io': 'parlo', 'tu': 'parli', 'lui': 'parla'}),
    ('cantare', {'io': 'canto', 'tu': 'canti', 'lui': 'canta'}),
    ('lavorare', {'io': 'lavoro', 'tu': 'lavori', 'lui': 'lavora'}),
    ('ascoltare', {'io': 'ascolto', 'tu': 'ascolti', 'lui': 'ascolta'}),
    ('guardare', {'io': 'guardo', 'tu': 'guardi', 'lui': 'guarda'}),
    ('giocare', {'io': 'gioco', 'tu': 'giochi', 'lui': 'gioca'}),
]
L2_VERBS = L1_VERBS + [
    ('parlare', {'noi': 'parliamo', 'voi': 'parlate', 'loro': 'parlano'}),
    ('comprare', {'io': 'compro', 'tu': 'compro' and 'compri', 'lui': 'compra', 'noi': 'compriamo', 'loro': 'comprano'}),
    ('chiamare', {'io': 'chiamo', 'tu': 'chiami', 'lui': 'chiama', 'noi': 'chiamiamo'}),
    ('abitare', {'io': 'abito', 'tu': 'abiti', 'lui': 'abita', 'noi': 'abitiamo'}),
    ('prendere', {'io': 'prendo', 'tu': 'prendi', 'lui': 'prende', 'noi': 'prendiamo'}),
    ('uscire', {'io': 'esco', 'tu': 'esci', 'lui': 'esce', 'noi': 'usciamo'}),
    ('fare', {'io': 'faccio', 'tu': 'fai', 'lui': 'fa', 'noi': 'facciamo'}),
    ('andare', {'io': 'vado', 'tu': 'vai', 'lui': 'va', 'noi': 'andiamo', 'loro': 'vanno'}),
]

# fix typo in comprare tu
L2_VERBS = L1_VERBS + [
    ('comprare', {'io': 'compro', 'tu': 'compri', 'lui': 'compra', 'noi': 'compriamo', 'loro': 'comprano'}),
    ('chiamare', {'io': 'chiamo', 'tu': 'chiami', 'lui': 'chiama', 'noi': 'chiamiamo'}),
    ('abitare', {'io': 'abito', 'tu': 'abiti', 'lui': 'abita', 'noi': 'abitiamo'}),
    ('prendere', {'io': 'prendo', 'tu': 'prendi', 'lui': 'prende', 'noi': 'prendiamo'}),
    ('uscire', {'io': 'esco', 'tu': 'esci', 'lui': 'esce', 'noi': 'usciamo'}),
    ('fare', {'io': 'faccio', 'tu': 'fai', 'lui': 'fa', 'noi': 'facciamo'}),
    ('andare', {'io': 'vado', 'tu': 'vai', 'lui': 'va', 'noi': 'andiamo', 'loro': 'vanno'}),
]

L3_REPL = [
    ('Quando ero piccolo, ___ in bicicletta ogni giorno. (I used to go / andare)', 'andavo', 'Imperfect of andare, io.', ['andavo', 'andato'], ['andavo']),  # will fix bank below
]
# I'll build L3/L4/AP replacements more simply in code

def used_answers(bank, lv):
    s=set()
    for c in bank:
        if str(c.get('lv'))==str(lv) and not c.get('draft'):
            s.add(norm(c.get('a')))
            co=core_of(c.get('a'))
            if co:
                s.add(co)
    return s

def next_noun(used, i_holder):
    for noun, full, eng, d1, d2 in NEW_NOUNS_L1:
        if norm(full) in used or noun in used:
            continue
        used.add(norm(full)); used.add(noun)
        return noun, full, eng, d1, d2
    return None

def make_clue_like(old, q, a, h, w):
    c = dict(old)
    c['q'], c['a'], c['h'], c['w'] = q, a, h, w
    return c

def replacement_for(old, used, lv):
    """Return a new clue dict at the same level/diff/cat, or None."""
    cat = (old.get('cat') or '')
    q = old.get('q') or ''
    a = old.get('a') or ''
    lv = str(lv)
    # article + noun pattern
    if re.search(r'the\s*\+', q, re.I):
        nxt = next_noun(used, 0)
        if nxt:
            noun, full, eng, d1, d2 = nxt
            return make_clue_like(old, f'Coniuga: the + {noun}', full, gender_start_hint(noun), [d1, d2] if False else article_wrongs(full))
    if re.search(r'come si dice', q, re.I) and len(tokens(a)) <= 3:
        nxt = next_noun(used, 0)
        if nxt:
            noun, full, eng, d1, d2 = nxt
            return make_clue_like(old, f'Come si dice «{eng}»?', full, 'Say it in Italian. Keep the article if the answer needs one.', [d1, d2])
    if re.search(r'che cosa significa', q, re.I):
        nxt = next_noun(used, 0)
        if nxt:
            noun, full, eng, d1, d2 = nxt
            return make_clue_like(old, f'Che cosa significa «{full}»?', eng, 'Think of the English meaning of the Italian word or phrase in quotes.', meaning_wrongs(eng))
    # conjugation / fill with a verb form — switch verb
    person = 'io'
    m = re.search(r'\b(io|tu|lui|lei|noi|voi|loro)\b', q, re.I)
    if m:
        person = m.group(1).lower()
        if person == 'lei':
            person = 'lui'
    verbs = L1_VERBS if lv == '1' and person in ('io', 'tu', 'lui') else (L2_VERBS if lv in ('1', '2') else L2_VERBS)
    if lv == '1' and person not in ('io', 'tu', 'lui'):
        person = 'io'
        verbs = L1_VERBS
    for inf, forms in verbs:
        form = forms.get(person) or forms.get('io')
        if not form or norm(form) in used:
            continue
        used.add(norm(form))
        wr = [f for p,f in forms.items() if f != form][:2]
        if len(wr) < 2:
            wr += ['parla', 'studio']
        hint = f'Use the present tense of {inf} for {person}.'
        if re.search(r'^coniuga:', q, re.I):
            nq = f'Coniuga: {person} + {inf}'
        elif re.search(r'completa:', q, re.I) or '___' in q:
            nq = f'Completa: {person.capitalize()} ___ . ({inf})'
        else:
            nq = f'Coniuga: {person} + {inf}'
        return make_clue_like(old, nq, form, hint, wr[:3])
    return None

def article_wrongs(full):
    # swap article
    arts = ['il', 'lo', 'la', "l'", 'i', 'gli', 'le']
    ts = tokens(full)
    if not ts:
        return ['il pane', 'la casa']
    core = ' '.join(ts[1:]) if ts[0] in ARTICLES else ' '.join(ts)
    out = []
    for ar in arts:
        cand = (ar + ' ' + core).replace("l' ", "l'")
        if norm(cand) != norm(full):
            out.append(cand)
        if len(out) == 2:
            break
    return out or ['il pane', 'la casa']

def meaning_wrongs(eng):
    pool = ['bread', 'milk', 'cheese', 'window', 'key', 'desk', 'cousin', 'winter', 'store']
    return [p for p in pool if norm(p) != norm(eng)][:3]


def cluster_dups(clues):
    """Connected components of clues that share a target key, per level."""
    by_lv = defaultdict(list)
    for i, c in enumerate(clues):
        if c.get('draft') or c.get('fin'):
            continue
        by_lv[str(c.get('lv'))].append(c)
    groups = []
    for lv, lst in by_lv.items():
        parent = {id(c): id(c) for c in lst}
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        def union(a,b):
            ra, rb = find(id(a)), find(id(b))
            if ra != rb:
                parent[rb] = ra
        inv = defaultdict(list)
        for c in lst:
            for k in target_keys(c):
                # skip ultra-generic single preposition keys only as A: if we also have a noun key? keep A: for short answers
                inv[k].append(c)
        for k, cs in inv.items():
            if len(cs) < 2:
                continue
            # don't cluster long AP sentences just because they share "scuola"
            if k.startswith('C:') or k.startswith('N:'):
                short = [c for c in cs if len(tokens(c.get('a') or '')) <= 4]
                if len(short) < 2:
                    continue
                cs = short
            for c in cs[1:]:
                union(cs[0], c)
        buckets = defaultdict(list)
        for c in lst:
            buckets[find(id(c))].append(c)
        for g in buckets.values():
            if len(g) >= 2:
                groups.append((lv, g))
    return groups

def choose_keep(group):
    # prefer a slightly richer prompt; stable by id
    def score(c):
        q = c.get('q') or ''
        rich = 1 if ('___' in q or re.search(r'completa:|coniuga:', q, re.I)) else 0
        return (-rich, c.get('id') or '')
    return sorted(group, key=score)[0]


# ---------- I/O ----------
def js_str(s):
    return json.dumps(s, ensure_ascii=False)

def write_bank(courses, bank):
    text = 'window.IGQ_COURSES=' + json.dumps(courses, ensure_ascii=False, separators=(', ', ': ')) + ';\n'
    text += 'window.IGQ_BANK=' + json.dumps(bank, ensure_ascii=False, separators=(', ', ': ')) + ';\n'
    (ROOT / 'bank.js').write_text(text)

def write_boards(boards, alts):
    # Serialize DEFAULT + ALTS in the same C() style and splice into both HTML files
    def rows(clues):
        lines = []
        for cl in clues:
            w = cl.get('w') or []
            arr = [cl['q'], cl['a'], cl.get('h') or ''] + list(w)
            lines.append('    [' + ','.join(js_str(x) for x in arr) + ']')
        return ',\n'.join(lines)
    parts = ['var DEFAULT={boards:[\n']
    for i, b in enumerate(boards):
        parts.append(f' {{name:{js_str(b["name"])},cats:[\n')
        for j, cat in enumerate(b['cats']):
            parts.append(f'  C({js_str(cat["name"])},[\n')
            parts.append(rows(cat['clues']))
            parts.append('\n  ])')
            parts.append(',\n' if j < len(b['cats'])-1 else '\n')
        parts.append(' ]}')
        parts.append(',\n' if i < len(boards)-1 else '\n')
    parts.append(']};\n')
    default_txt = ''.join(parts)
    alts_txt = 'var ALTS=' + json.dumps(alts, ensure_ascii=False, separators=(',', ':')) + ';\n'
    block = default_txt + alts_txt
    for fname in ('teacher.html', 'student.html'):
        path = ROOT / fname
        html = path.read_text()
        a = html.find('var DEFAULT=')
        b = html.find('ALTS.forEach')
        if a < 0 or b < 0:
            raise SystemExit(f'could not find DEFAULT/ALTS in {fname}')
        path.write_text(html[:a] + block + html[b:])

def main():
    data = load_all()
    bank = data['bank']
    boards = data['boards']
    alts = data['alts']
    stats = {'hints': 0, 'banks': 0, 'clue_text': 0, 'repeats': 0}

    def touch_clue(c):
        q, a = c.get('q') or '', c.get('a') or ''
        new_h, changed = rewrite_hint(q, a, c.get('h') or '')
        # rewrite even if it didn't leak? only when leak or empty
        if changed or hint_leak_reasons(new_h, a, q):
            if new_h != (c.get('h') or ''):
                stats['hints'] += 1
                c['h'] = new_h
        else:
            c['h'] = new_h if changed else (c.get('h') or new_h)
        if hint_leak_reasons(c.get('h') or '', a, q):
            # last resort
            c['h'] = 'Read the question carefully and give the short answer it is asking for.'
            stats['hints'] += 1
        nq, qchg = fix_clue_text(c.get('q') or '', c.get('a') or '')
        if qchg:
            c['q'] = nq
            stats['clue_text'] += 1
        # if still contains answer, strip parens entirely
        if clue_contains_answer(c.get('q') or '', c.get('a') or ''):
            nq2 = re.sub(r'\s*\([^)]*\)', '', c['q']).strip()
            if not clue_contains_answer(nq2, c['a']):
                c['q'] = nq2
                stats['clue_text'] += 1
        oldw = list(c.get('w') or [])
        c['w'] = fix_word_bank(c.get('q') or '', c.get('a') or '', c.get('w') or [])
        if [norm(x) for x in oldw] != [norm(x) for x in c['w']]:
            stats['banks'] += 1
        # ensure hint still clean after q change
        if hint_leak_reasons(c.get('h') or '', c.get('a') or '', c.get('q') or ''):
            c['h'], _ = rewrite_hint(c['q'], c['a'], '')
            stats['hints'] += 1

    # 1) replace near-duplicates in the bank
    used = {}
    for lv in ['1', '2', '3', '4', 'ap']:
        used[lv] = used_answers(bank, lv)
    groups = cluster_dups(bank)
    for lv, group in groups:
        keep = choose_keep(group)
        for c in group:
            if c is keep:
                continue
            # don't replace finals
            if c.get('fin'):
                continue
            # skip if the only shared key is a very common function-word answer
            # still replace — board builder will also protect
            newc = replacement_for(c, used[lv], lv)
            if not newc:
                # last try: a unique noun meaning question
                nxt = next_noun(used[lv], 0)
                if nxt:
                    noun, full, eng, d1, d2 = nxt
                    newc = make_clue_like(c, f'Come si dice «{eng}»?', full,
                                          'Say it in Italian. Keep the article if the answer needs one.', [d1, d2])
            if newc:
                c['q'], c['a'], c['h'], c['w'] = newc['q'], newc['a'], newc['h'], newc['w']
                stats['repeats'] += 1
                used[lv].add(norm(c['a']))
                co = core_of(c['a'])
                if co:
                    used[lv].add(co)

    # 2) rewrite hints / banks / clue text on every clue
    for c in bank:
        if c.get('draft'):
            continue
        touch_clue(c)
        # finals too (hints)
    for b in boards:
        for cat in b['cats']:
            for cl in cat['clues']:
                touch_clue(cl)
    # alts
    for bi, board in enumerate(alts):
        for ci, cat in enumerate(board):
            for ri, alist in enumerate(cat):
                for al in alist:
                    touch_clue(al)

    write_bank(data['courses'], bank)
    write_boards(boards, alts)
    print(json.dumps(stats, indent=2))
    print('Wrote bank.js, teacher.html, student.html')

if __name__ == '__main__':
    main()
