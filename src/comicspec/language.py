"""A guess at the language of a balloon's line, for the lint that checks it against what its speaker `speaks`.

The guess counts common short words (articles, pronouns, prepositions, auxiliaries) in a line of Latin script,
in two rounds. First English against Spanish and Catalan together, on the words only one side uses: the side
with the most wins if it has at least two and twice the other's. Then, for a Romance line, Spanish against
Catalan on the words only one of them uses: the one with more wins if it has at least twice the other's. A line
of Devanagari reads as Hindi. Short lines, and lines that mix languages evenly, get no guess: the lint stays
quiet rather than guess wrong. A balloon's `lang:` overrides the guess."""
import re
lazy from typing import Any

LANGUAGES = frozendict({"en": "English", "es": "Spanish", "ca": "Catalan", "hi": "Hindi", "fr": "French", "de": "German",
                        "it": "Italian", "pt": "Portuguese", "ja": "Japanese"})

STOP = frozendict({
    "en": frozenset("""i me my we us our you your he him his she her it its they them their this that these those the a an
        and or but if so not is are was were be been am have has had do does did don't can't won't isn't it's i'm
        i've i'll you're we're we've they're let's what which who whom when where why how all any some only just
        can could will would should must of to in on at by for with from about into out up over after before
        there here then than too very more most also ever never no yes""".split()),
    "es": frozenset("""yo tú él ella nosotros ellos ellas me te se le les nos lo la los las el un una unos unas y o pero
        porque que qué quien quién cuando cuándo donde dónde como cómo cuánto de del al a en con por para sin
        sobre hasta desde es son está están estoy era fue ser estar hay he ha han hemos tiene tienes tengo
        puede muy más menos también ya este esta esto ese esa eso aquí allí así todo todos nada algo mi mis tu
        tus su sus sí no ni cada otro otra solo sólo bien vale""".split()),
    "ca": frozenset("""jo tu ell ella nosaltres ells elles em et es ens us li els les el la l' d' s' m' n' t' un una uns
        unes i o però perquè que què qui quan on com de del dels al als a en amb per sense sobre fins des és
        són està estan estic era ser estar hi ha he han tinc tens té pot molt més menys també ja aquest aquesta
        això aquí allà així tot tots res meu teu seu sí no ni cada altre altra només bé doncs gens avui demà""".split()),
})

ROMANCE = STOP["es"] | STOP["ca"]
# Words English and the Romance pair both use, which round one counts for neither side: a, he, i, me, no, on, us
# from the lists, and Catalan's `hi` and `ha` (as in `hi ha`), which English writes as a greeting and a laugh.
# Round two still counts `hi` for Catalan against Spanish.
SHARED = (STOP["en"] & ROMANCE) | {"hi", "ha"}
ONLY_ES, ONLY_CA = STOP["es"] - STOP["ca"], STOP["ca"] - STOP["es"]
WORD = re.compile(r"[^\W\d_]+(?:['’·][^\W\d_]+)*")
ELIDED = re.compile(r"^([ldsmtn])['’](.+)$")   # Catalan l'aire, d'art: the article counts as a word of its own
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
LATIN = re.compile(r"[A-Za-zÀ-ÿ]")


def _words(text: str) -> list[str]:
    return [*_split(w) for w in WORD.findall(text.lower().replace("’", "'"))]


def _split(word: str) -> tuple[str, ...]:
    """A word, or an elided Catalan article and the word it joins: l'aire as l' and aire."""
    m = ELIDED.prefixmatch(word)
    return (m.group(1) + "'", m.group(2)) if m else (word,)


def guess(text: str) -> str | None:
    """The language code a line reads as, or None when it's too short or too mixed to tell."""
    deva, latin = len(DEVANAGARI.findall(text)), len(LATIN.findall(text))
    if deva >= 3 and deva > latin:
        return "hi"
    words = _words(text)
    if len(words) < 3:
        return None
    en = sum(w in STOP["en"] and w not in SHARED for w in words)
    rom = sum(w in ROMANCE and w not in SHARED for w in words)
    if not _clear(max(en, rom), min(en, rom), least=2):
        return None
    if en > rom:
        return "en"
    es, ca = sum(w in ONLY_ES for w in words), sum(w in ONLY_CA for w in words)
    return ("es" if es > ca else "ca") if _clear(max(es, ca), min(es, ca), least=1) else None


def _clear(best: int, second: int, least: int) -> bool:
    """Whether a count wins clearly: at least `least`, and at least twice the runner-up's."""
    return best >= least and best >= 2*second


def checked(value: Any, what: str) -> list[str]:
    """A list of language codes from `speaks` (one code or a list), or an error for an empty list or naming the
    first unknown code."""
    match value:
        case list() if not value:
            raise ValueError(f"{what}: give at least one language code, such as es or [en, es]")
        case list():
            codes = value
        case code:
            codes = [code]
    for c in codes:
        if c not in LANGUAGES:
            raise ValueError(f"{what}: {c!r} is not a language code; use one of {', '.join(LANGUAGES)}")
    return codes
