"""Tiny Hangul -> Latin romanizer (Revised Romanization, no sound-change rules).
Used only to check whether IMDb's romanized originalTitle is the Korean title."""
import re
import unicodedata
from difflib import SequenceMatcher

HANGUL = re.compile(r"[\uac00-\ud7a3]")

INI = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj",
       "ch", "k", "t", "p", "h"]
MED = ["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo",
       "u", "wo", "we", "wi", "yu", "eu", "ui", "i"]
FIN = ["", "k", "k", "k", "n", "n", "n", "t", "l", "k", "m", "l", "l", "l", "p", "l",
       "m", "p", "p", "t", "t", "ng", "t", "t", "k", "t", "p", "t"]


def romanize(text):
    out = []
    for ch in text:
        c = ord(ch)
        if 0xAC00 <= c <= 0xD7A3:
            c -= 0xAC00
            out.append(INI[c // 588] + MED[(c % 588) // 28] + FIN[c % 28])
        else:
            out.append(ch)
    return "".join(out)


def letters(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]", "", s)


def korean_score(original_title, kr_title):
    """Similarity between IMDb originalTitle and romanized Korean title (0..1)."""
    if not kr_title or not original_title:
        return 0.0
    a, b = letters(original_title), letters(romanize(kr_title))
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


# ---- detector for romanized Korean written directly in IMDb's originalTitle ----
_INI = sorted(["g", "k", "kk", "gg", "n", "d", "t", "tt", "dd", "r", "l", "m", "b", "p", "pp",
               "bb", "s", "ss", "j", "jj", "ch", "h", ""], key=len, reverse=True)
_VOW = sorted(["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo",
               "u", "wo", "we", "wi", "yu", "eu", "ui", "eui", "i", "oi", "ue"], key=len, reverse=True)
_FIN = sorted(["", "k", "g", "n", "t", "d", "l", "m", "p", "b", "ng", "s", "ss", "kk",
               "lk", "lg", "nj", "lm", "lb", "ps", "bs", "ks", "ch", "h"], key=len, reverse=True)
_MARK = re.compile(r"eo|eu|ae|ui|kk|tt|jj|ss|yeo|ng$|ngi|ngu|nge")


def _segments(word, memo=None):
    if memo is None:
        memo = {}
    if word == "":
        return True
    if word in memo:
        return memo[word]
    ok = False
    for i in _INI:
        if not word.startswith(i):
            continue
        rest = word[len(i):]
        for v in _VOW:
            if not rest.startswith(v):
                continue
            rest2 = rest[len(v):]
            for f in _FIN:
                if rest2.startswith(f) and _segments(rest2[len(f):], memo):
                    ok = True
                    break
            if ok:
                break
        if ok:
            break
    memo[word] = ok
    return ok


def looks_romanized_korean(title):
    if not isinstance(title, str) or re.search(r"[^\x00-\x7f]", title):
        return False
    words = [w for w in re.split(r"[\s:,.!?'\"()&/]+", title.lower()) if w]
    words = [w.replace("-", "") for w in words if not w.isdigit()]
    if not words:
        return False
    if not all(_segments(w) for w in words):
        return False
    return bool(_MARK.search(" ".join(words)) or any(_MARK.search(w) for w in words))
