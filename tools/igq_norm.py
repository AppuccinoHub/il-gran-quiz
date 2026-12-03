"""Shared normalization and leak checks for Il Gran Quiz clues."""
import re
import unicodedata

ARTICLES = {
    'il', 'lo', 'la', 'l', 'i', 'gli', 'le',
    'un', 'uno', 'una',
    'the', 'a', 'an',
}

def norm(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')
    s = s.lower()
    for ap in ("’", "‘", "`", "´"):
        s = s.replace(ap, "'")
    out = []
    for ch in s:
        if ch.isalnum() or ch in "' ":
            out.append(ch)
        else:
            out.append(' ')
    s = ''.join(out)
    s = re.sub(r"\bl'\s*", 'l ', s)
    s = re.sub(r"\bun'\s*", 'un ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def tokens(s):
    return [t for t in norm(s).split() if t]

def has_phrase(haystack, needle):
    if not needle:
        return False
    return (' ' + needle + ' ') in (' ' + haystack + ' ')

def core_of(answer):
    ts = tokens(answer)
    while ts and ts[0] in ARTICLES:
        ts = ts[1:]
    return ' '.join(ts)

def article_of(answer):
    ts = tokens(answer)
    arts = []
    while ts and ts[0] in ARTICLES:
        arts.append(ts[0])
        ts = ts[1:]
    return ' '.join(arts)

def noun_from_question(q):
    q = q or ''
    m = re.search(r'the\s*\+\s*([A-Za-zÀ-ÿ’\']+)', q, re.I)
    if m:
        return norm(m.group(1))
    m = re.search(r'_{2,}\s+([A-Za-zÀ-ÿ’\']+)', q)
    if m:
        return norm(m.group(1))
    m = re.search(r'([A-Za-zÀ-ÿ’\']+)\s+_{2,}', q)
    if m:
        return norm(m.group(1))
    m = re.search(r'goes with\s+[«"]?([A-Za-zÀ-ÿ’\']+)', q, re.I)
    if m:
        return norm(m.group(1))
    m = re.search(r'plurale di\s+[«'']?l[''’]([A-Za-zÀ-ÿ]+)', q, re.I)
    if m:
        return norm(m.group(1))
    return ''

def article_noun_combos(answer, question=''):
    combos = set()
    art, core = article_of(answer), core_of(answer)
    if art and core:
        combos.add(art + ' ' + core)
    # answer is an article; noun sits in the question
    ts = tokens(answer)
    if len(ts) == 1 and ts[0] in ARTICLES:
        nq = noun_from_question(question)
        if nq:
            combos.add(ts[0] + ' ' + nq)
        # also l + noun, un + noun variants
    if core and not art:
        # una might be missing if answer is just the noun, skip
        pass
    return combos

# Prepositions/conjunctions that also appear in ordinary English hints ("in the blank", "a vowel").
ENGLISHISH = {'a', 'in', 'di', 'da', 'e', 'o', 'ad', 'or'}

def _italian_example(hint, answer):
    """True if the short answer is shown as the Italian form to use, not just English prose."""
    if not answer:
        return False
    word = re.escape(answer)
    if re.search(r'[:→]\s*' + word + r'\b', hint, re.I):
        return True
    if re.search(r'\b(?:use|takes|take|say|write|need|needed|choose|pick)\s+' + word + r'\b', hint, re.I):
        return True
    # "in biblioteca" / "a casa" — not "in the blank" or "in parentheses"
    en_follow = {
        'the','a','an','and','or','of','to','for','with','from','this','that','these','those',
        'it','its','is','are','was','be','been','being','if','there','any','tells','you','what',
        'belongs','blank','parentheses','parenthesis','sentence','english','italian','question',
        'answer','hint','word','phrase','form','vowel','consonant','regular','special','sound',
        'masculine','feminine','plural','singular','present','past','whole','read','say','short',
        'one','your','class','between','inside','without','copying','full','expected','meaning',
        'carefully','article','gender','number','first','letter','noun','verb','place','person',
        'tense','which','when','where','how','why','before','after','about','into','onto',
    }
    m = re.search(r'\b' + word + r'\s+([A-Za-zÀ-ÿ]{3,})', hint, re.I)
    if m and m.group(1).lower() not in en_follow:
        return True
    return False


def hint_leak_reasons(hint, answer, question=''):
    reasons = []
    nh, na = norm(hint), norm(answer)
    if not na or not nh:
        return reasons
    if has_phrase(nh, na):
        if na in ENGLISHISH or (len(na) <= 2 and na in ENGLISHISH):
            if _italian_example(hint, answer) or _italian_example(hint, na):
                reasons.append('hint contains the answer')
        else:
            reasons.append('hint contains the answer')
    for combo in article_noun_combos(answer, question):
        if has_phrase(nh, combo):
            reasons.append('hint contains the article+noun combination')
    return reasons

SHORT_FUNCTION = {
    'a','ad','al','in','di','da','de','e','ed','o','od','un','una','uno',
    'il','lo','la','l','i','gli','le','ho','hai','ha','ho','e','è','si','no',
    'mi','ti','ci','vi','ne','che','per','con','su','tra','fra',
}
def clue_contains_answer(question, answer):
    nq, na = norm(question), norm(answer)
    if not na or not nq:
        return False
    if len(na) < 2:
        return False
    # "Ho fame" in a longer sentence should not flag a clue whose answer is just "Ho"
    if na in SHORT_FUNCTION or (len(na) <= 2 and na in SHORT_FUNCTION):
        return False
    return has_phrase(nq, na)

def real_distractors(wrong, answer):
    seen = {norm(answer)}
    out = []
    for w in wrong or []:
        k = norm(w)
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(w)
    return out

def target_keys(clue):
    """Keys used to detect the same target word/fact/form."""
    q = clue.get('q') or ''
    a = clue.get('a') or ''
    keys = set()
    na = norm(a)
    if na:
        keys.add('A:' + na)
    co = core_of(a)
    # short lexical cores only (avoid matching "scuola" inside long AP sentences)
    if co and len(tokens(a)) <= 4 and len(co.split()) <= 2 and len(co) >= 3:
        keys.add('C:' + co)
    nq = noun_from_question(q)
    if nq and len(nq) >= 3:
        keys.add('N:' + nq)
    m = re.search(r'come si dice\s*«([^»]+)»', q, re.I)
    if not m:
        m = re.search(r'come si dice\s*[“"]([^”"]+)[”"]', q, re.I)
    if m:
        ev = norm(m.group(1))
        if ev:
            keys.add('E:' + ev)
            # "the friends" -> friends
            ev2 = ev
            for art in ('the ', 'a ', 'an '):
                if ev2.startswith(art):
                    ev2 = ev2[len(art):]
            if ev2 and ev2 != ev:
                keys.add('E:' + ev2)
            # also core of the Italian answer links to the English target
            if co:
                keys.add('C:' + co)
    return keys
