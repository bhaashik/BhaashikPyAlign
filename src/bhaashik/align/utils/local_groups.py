"""
Local-word-group alignment refinement for Indic language pairs.

This module implements a lightweight post-processing pass over word alignments.
It is intended for aligner outputs such as awesome-align or fast_align converted
to GIZA++ A3.final format, before or after bidirectional symmetrization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from ..core.align_pair import WordAlignedSentenceStringPair
from ..core.pair import Pair
from ..formats.giza import GIZAPPA3FinalFile, GIZAPPUtils


Token = Tuple[int, str]
Group = Tuple[int, ...]


_STRIP_CHARS = " \t\r\n.,;:!?\"'()[]{}<>«»।॥"


@dataclass(frozen=True)
class LanguageHeuristicProfile:
    """Language-specific lexicons used for local word grouping."""

    names: Set[str]
    postpositions: Set[str]
    auxiliaries: Set[str]
    particles: Set[str] = field(default_factory=set)
    verb_suffixes: Tuple[str, ...] = ()
    common_verb_roots: Set[str] = field(default_factory=set)
    max_group_gap: int = 2

    def matches(self, lang: Optional[str]) -> bool:
        if not lang:
            return False
        return lang.strip().lower().replace("_", "-") in self.names


DEVANAGARI_POSTPOSITIONS = {
    "का",
    "की",
    "के",
    "को",
    "ने",
    "से",
    "में",
    "मे",
    "पर",
    "पे",
    "तक",
    "लिए",
    "लिये",
    "खातिर",
    "द्वारा",
    "साथ",
    "पास",
    "बाद",
    "पहले",
    "पूर्व",
    "बीच",
    "ऊपर",
    "नीचे",
    "अंदर",
    "बाहर",
    "सामने",
    "तरफ",
    "ओर",
    "प्रति",
    "कारण",
    "दौरान",
    "तहत",
    "बिना",
    "वाला",
    "वाली",
    "वाले",
    "वगैरह",
}


DEVANAGARI_AUXILIARIES = {
    "है",
    "हैं",
    "हूँ",
    "हूं",
    "हो",
    "था",
    "थी",
    "थे",
    "थीं",
    "रहा",
    "रही",
    "रहे",
    "हुआ",
    "हुई",
    "हुए",
    "गया",
    "गयी",
    "गई",
    "गये",
    "गए",
    "दिया",
    "दी",
    "दिए",
    "दिये",
    "लिया",
    "ली",
    "लिए",
    "लिये",
    "सका",
    "सकी",
    "सके",
    "सकता",
    "सकती",
    "सकते",
    "चुका",
    "चुकी",
    "चुके",
    "पड़ा",
    "पड़ी",
    "पड़े",
    "पड़ता",
    "पड़ती",
    "पड़ते",
    "चाहिए",
    "चाहिये",
}


DEVANAGARI_PARTICLES = {
    "ही",
    "भी",
    "तो",
    "न",
    "ना",
    "नहीं",
    "मत",
    "सा",
    "सी",
    "से",
}


DEVANAGARI_VERB_SUFFIXES = (
    "ता",
    "ती",
    "ते",
    "तीं",
    "या",
    "यी",
    "ये",
    "ना",
    "ने",
    "कर",
    "ाकर",
)


DEVANAGARI_COMMON_VERB_ROOTS = {
    "जा",
    "कर",
    "हो",
    "ले",
    "दे",
    "आ",
    "खा",
    "पी",
    "रख",
    "लग",
    "चल",
    "बन",
    "कह",
    "उठ",
    "बैठ",
    "देख",
    "मिल",
    "पा",
    "रह",
}


HINDI_PROFILE = LanguageHeuristicProfile(
    names={
        "hi",
        "hin",
        "hindi",
    },
    postpositions=DEVANAGARI_POSTPOSITIONS,
    auxiliaries=DEVANAGARI_AUXILIARIES,
    particles=DEVANAGARI_PARTICLES,
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES,
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


BHOJPURI_PROFILE = LanguageHeuristicProfile(
    names={"bho", "bhojpuri"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {
        "ला",
        "ले",
        "सँ",
        "संगे",
        "संग",
        "खाती",
        "बरे",
        "निमित्त",
    },
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {
        "बा",
        "बाड़े",
        "बाड़ी",
        "बानी",
        "बाड़न",
        "ह",
        "रहल",
        "रहली",
        "रहले",
        "रहलें",
        "भइल",
        "भईल",
        "भइले",
        "भइली",
        "गइल",
        "गइले",
        "गइली",
    },
    particles=DEVANAGARI_PARTICLES | {"एहू", "ओहू"},
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("ल", "लें", "नी", "तानी"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


MAITHILI_PROFILE = LanguageHeuristicProfile(
    names={"mai", "maithili"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {
        "सँ",
        "मेँ",
        "लेल",
        "लेलऽ",
        "संग",
        "संगे",
        "पर्यन्त",
    },
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {
        "छै",
        "छि",
        "छी",
        "छथि",
        "छियै",
        "छौं",
        "रहल",
        "रहली",
        "गेल",
        "गेली",
        "भेल",
        "भेली",
    },
    particles=DEVANAGARI_PARTICLES,
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("ल", "लक", "लनि"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


MAGAHI_PROFILE = LanguageHeuristicProfile(
    names={"mag", "magahi"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {"ला", "ले", "सँ", "संगे", "संग", "खातिर"},
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {
        "हई",
        "ही",
        "हथी",
        "हल",
        "रहल",
        "रहली",
        "गेल",
        "भेल",
    },
    particles=DEVANAGARI_PARTICLES,
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("ल", "लई", "हूँ"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


NEPALI_PROFILE = LanguageHeuristicProfile(
    names={"ne", "nep", "npi", "nepali"},
    postpositions={
        "ले",
        "लाई",
        "मा",
        "बाट",
        "देखि",
        "सम्म",
        "सँग",
        "संग",
        "को",
        "का",
        "की",
        "भित्र",
        "बाहिर",
        "माथि",
        "तल",
        "अघि",
        "पछि",
        "बीच",
        "लागि",
        "निम्ति",
        "द्वारा",
    },
    auxiliaries={
        "छ",
        "छन्",
        "छु",
        "छौ",
        "छिन्",
        "थियो",
        "थिए",
        "थिइन्",
        "रहेको",
        "रहेकी",
        "रहेका",
        "भएको",
        "भएका",
        "गरेको",
        "गरेका",
        "हुन्छ",
        "हो",
    },
    particles=DEVANAGARI_PARTICLES | {"नै", "पनि"},
    verb_suffixes=("यो", "ए", "ई", "ने", "नु", "एको", "ेको"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS | {"गर", "भ"},
)


MARWARI_PROFILE = LanguageHeuristicProfile(
    names={"mwr", "marwari"},
    postpositions={
        "रो",
        "री",
        "रा",
        "ने",
        "सूं",
        "सू",
        "में",
        "मां",
        "पर",
        "तांई",
        "खातिर",
        "साथ",
        "पाछै",
        "बिना",
    },
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {
        "हूं",
        "हां",
        "हो",
        "है",
        "रयो",
        "रही",
        "रया",
        "गयो",
        "गई",
        "गया",
    },
    particles=DEVANAGARI_PARTICLES | {"ई"},
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("यो", "ई", "ओ"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS | {"कर", "जाव"},
)


BRAJ_PROFILE = LanguageHeuristicProfile(
    names={"bra", "braj", "braj-bhasha", "brajbhasha"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {"कौ", "कै", "तें", "सों", "माँ", "लै"},
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {"हौ", "हौं", "भयो", "भई", "रहो", "रही"},
    particles=DEVANAGARI_PARTICLES | {"ई"},
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("यो", "इयो"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


AWADHI_PROFILE = LanguageHeuristicProfile(
    names={"awa", "awadhi"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {"का", "क", "कै", "कर", "ते", "माँ", "लइ"},
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {"अहै", "अहीं", "रहे", "रहै", "भा", "भए"},
    particles=DEVANAGARI_PARTICLES,
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("इहें", "इहौ", "उ"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


BUNDELI_PROFILE = LanguageHeuristicProfile(
    names={"bns", "bundeli", "bundelkhandi"},
    postpositions=DEVANAGARI_POSTPOSITIONS
    | {"खों", "सों", "माँ", "लाने", "तें"},
    auxiliaries=DEVANAGARI_AUXILIARIES
    | {"हतो", "हती", "हते", "रओ", "रई", "गओ"},
    particles=DEVANAGARI_PARTICLES,
    verb_suffixes=DEVANAGARI_VERB_SUFFIXES + ("ओ", "ई", "ए"),
    common_verb_roots=DEVANAGARI_COMMON_VERB_ROOTS,
)


BENGALI_PROFILE = LanguageHeuristicProfile(
    names={"bn", "ben", "bengali", "bangla"},
    postpositions={
        "এর",
        "র",
        "কে",
        "তে",
        "য়",
        "এ",
        "থেকে",
        "পর্যন্ত",
        "জন্য",
        "সঙ্গে",
        "সাথে",
        "দিয়ে",
        "দিয়ে",
        "পর",
        "আগে",
        "পরে",
        "মধ্যে",
        "উপর",
        "নিচে",
        "ছাড়া",
        "ছাড়া",
    },
    auxiliaries={
        "আছে",
        "ছিল",
        "ছিলাম",
        "ছিলেন",
        "হয়",
        "হয়",
        "হলো",
        "হবে",
        "করছে",
        "করেছে",
        "করেন",
        "করল",
        "গেছে",
        "গেল",
        "দিয়েছে",
        "দিয়েছে",
        "নিয়েছে",
        "নিয়েছে",
        "থাকে",
    },
    particles={"ই", "ও", "না", "নাই", "তো", "হি"},
    verb_suffixes=(
        "ছি",
        "ছে",
        "লেন",
        "লাম",
        "ল",
        "বে",
        "তে",
        "ান",
    ),
    common_verb_roots={
        "কর",
        "যা",
        "হও",
        "দে",
        "নে",
        "থাক",
        "আস",
        "খা",
        "বল",
    },
)


TELUGU_PROFILE = LanguageHeuristicProfile(
    names={"te", "tel", "telugu"},
    postpositions={
        "కు",
        "లో",
        "తో",
        "నుండి",
        "వరకు",
        "కోసం",
        "గురించి",
        "మీద",
        "పై",
        "ద్వారా",
        "తరువాత",
        "ముందు",
        "లోపల",
        "బయట",
        "వద్ద",
        "పాటు",
    },
    auxiliaries={
        "ఉంది",
        "ఉన్నారు",
        "ఉన్నాడు",
        "ఉన్నది",
        "ఉన్నాయి",
        "ఉన్నాను",
        "ఉంటుంది",
        "ఉంటారు",
        "అయింది",
        "అయ్యారు",
        "చేశాడు",
        "చేసింది",
        "చేశారు",
        "వచ్చింది",
        "పోయింది",
    },
    particles={"కూడా", "మాత్రమే", "కాదు", "లేదు"},
    verb_suffixes=(
        "డు",
        "ది",
        "రు",
        "ను",
        "డం",
        "గా",
        "తాడు",
        "తుంది",
    ),
    common_verb_roots={
        "చేయి",
        "చేసి",
        "ఉండు",
        "వెళ్ళు",
        "వెళ్లు",
        "రా",
        "తిను",
    },
)


KANNADA_PROFILE = LanguageHeuristicProfile(
    names={"kn", "kan", "kannada"},
    postpositions={
        "ಗೆ",
        "ನ್ನು",
        "ಲ್ಲಿ",
        "ದಿಂದ",
        "ಜೊತೆ",
        "ವರೆಗೆ",
        "ಗಾಗಿ",
        "ಬಗ್ಗೆ",
        "ಮೂಲಕ",
        "ಮೇಲೆ",
        "ಕೆಳಗೆ",
        "ನಂತರ",
        "ಮೊದಲು",
        "ಒಳಗೆ",
        "ಹೊರಗೆ",
        "ಹತ್ತಿರ",
    },
    auxiliaries={
        "ಇದೆ",
        "ಇವೆ",
        "ಇದ್ದಾನೆ",
        "ಇದ್ದಾರೆ",
        "ಇದ್ದಳು",
        "ಆಗಿದೆ",
        "ಆಯಿತು",
        "ಮಾಡಿದೆ",
        "ಮಾಡಿದರು",
        "ಬಿಟ್ಟ",
        "ಹೋಗಿದೆ",
        "ಬಂದಿದೆ",
        "ಇರುತ್ತದೆ",
    },
    particles={"ಕೂಡ", "ಮಾತ್ರ", "ಅಲ್ಲ", "ಇಲ್ಲ"},
    verb_suffixes=(
        "ನು",
        "ಳು",
        "ರು",
        "ದೆ",
        "ದು",
        "ಲು",
        "ಿದೆ",
        "ತ್ತದೆ",
    ),
    common_verb_roots={
        "ಮಾಡು",
        "ಹೋಗು",
        "ಬರು",
        "ಕೊಡು",
        "ತೆಗೆ",
        "ಇರು",
    },
)


URDU_PROFILE = LanguageHeuristicProfile(
    names={"ur", "urd", "urdu"},
    postpositions={
        "کا",
        "کی",
        "کے",
        "کو",
        "نے",
        "سے",
        "میں",
        "پر",
        "تک",
        "لئے",
        "لیے",
        "کیلئے",
        "کےلیے",
        "ساتھ",
        "بعد",
        "قبل",
        "درمیان",
        "اوپر",
        "نیچے",
        "بغیر",
        "دوران",
        "ذریعے",
    },
    auxiliaries={
        "ہے",
        "ہیں",
        "ہوں",
        "ہو",
        "تھا",
        "تھی",
        "تھے",
        "رہا",
        "رہی",
        "رہے",
        "ہوا",
        "ہوئی",
        "ہوئے",
        "گیا",
        "گئی",
        "گئے",
        "دیا",
        "دی",
        "دیے",
        "لیا",
        "لی",
        "سکا",
        "سکی",
        "سکے",
        "چکا",
        "چکی",
        "چکے",
        "چاہیے",
    },
    particles={"ہی", "بھی", "تو", "نہ", "نہیں", "مت", "سا", "سی"},
    verb_suffixes=("تا", "تی", "تے", "یا", "ئی", "ئے", "نا", "کر"),
    common_verb_roots={
        "جا",
        "کر",
        "ہو",
        "لے",
        "دے",
        "آ",
        "کھا",
        "رکھ",
        "لگ",
        "چل",
    },
)


MALAYALAM_PROFILE = LanguageHeuristicProfile(
    names={"ml", "mal", "malayalam"},
    postpositions={
        "ക്ക്",
        "ൽ",
        "യില്",
        "യിൽ",
        "നിന്ന്",
        "വരെ",
        "കൊണ്ട്",
        "കൂടെ",
        "ശേഷം",
        "മുമ്പ്",
        "മേൽ",
        "കുറിച്ച്",
        "വേണ്ടി",
        "അകത്ത്",
        "പുറത്ത്",
        "ഇടയിൽ",
    },
    auxiliaries={
        "ആണ്",
        "ആയിരുന്നു",
        "ഉണ്ട്",
        "ഇല്ല",
        "ചെയ്തു",
        "കഴിഞ്ഞു",
        "വന്നു",
        "പോയി",
        "കൊണ്ടിരിക്കുന്നു",
        "വരുന്നു",
        "ആയി",
    },
    particles={"മാത്രം", "കൂടി", "അല്ല", "തന്നെ"},
    verb_suffixes=(
        "ന്നു",
        "ച്ചു",
        "ക്കും",
        "ണം",
        "ിയ",
        "ിച്ചു",
    ),
    common_verb_roots={
        "ചെയ്യ",
        "പോ",
        "വര",
        "കൊടുക്ക",
        "എടുക്ക",
        "ഇരിക്ക",
    },
)


MARATHI_PROFILE = LanguageHeuristicProfile(
    names={"mr", "mar", "marathi"},
    postpositions={
        "ला",
        "ने",
        "चा",
        "ची",
        "चे",
        "मध्ये",
        "वर",
        "पासून",
        "पर्यंत",
        "साठी",
        "कडे",
        "सोबत",
        "बरोबर",
        "नंतर",
        "पूर्वी",
        "बद्दल",
        "द्वारे",
        "शिवाय",
    },
    auxiliaries={
        "आहे",
        "आहेत",
        "होता",
        "होती",
        "होते",
        "राहिला",
        "राहिली",
        "राहिले",
        "गेला",
        "गेली",
        "गेले",
        "केले",
        "केली",
        "झाला",
        "झाली",
        "झाले",
        "पाहिजे",
    },
    particles={"च", "ही", "सुद्धा", "नाही", "ना", "तर"},
    verb_suffixes=("तो", "ते", "ती", "ला", "ली", "ले", "णे", "ऊन"),
    common_verb_roots={
        "जा",
        "कर",
        "हो",
        "दे",
        "घे",
        "ये",
        "खा",
        "ठेव",
        "लाग",
    },
)


DEFAULT_PROFILES: Tuple[LanguageHeuristicProfile, ...] = (
    HINDI_PROFILE,
    BHOJPURI_PROFILE,
    MAITHILI_PROFILE,
    MAGAHI_PROFILE,
    NEPALI_PROFILE,
    MARWARI_PROFILE,
    BRAJ_PROFILE,
    AWADHI_PROFILE,
    BUNDELI_PROFILE,
    BENGALI_PROFILE,
    TELUGU_PROFILE,
    KANNADA_PROFILE,
    URDU_PROFILE,
    MALAYALAM_PROFILE,
    MARATHI_PROFILE,
)


@dataclass
class RefinementStats:
    """Summary of a local-group refinement pass."""

    sentence_pairs: int = 0
    source_groups: int = 0
    target_groups: int = 0
    alignments_added: int = 0
    null_alignments_removed: int = 0

    def update(self, other: "RefinementStats") -> None:
        self.sentence_pairs += other.sentence_pairs
        self.source_groups += other.source_groups
        self.target_groups += other.target_groups
        self.alignments_added += other.alignments_added
        self.null_alignments_removed += other.null_alignments_removed


def _normalize_token(token: str) -> str:
    return token.strip(_STRIP_CHARS).lower()


def get_profile(
    lang: Optional[str],
    profiles: Sequence[LanguageHeuristicProfile] = DEFAULT_PROFILES,
) -> Optional[LanguageHeuristicProfile]:
    """Return the heuristic profile for a language code/name, if available."""
    for profile in profiles:
        if profile.matches(lang):
            return profile
    return None


def _ordered_source_tokens(pair: WordAlignedSentenceStringPair) -> List[Token]:
    """
    Return source tokens using the alignment index base used by this sentence.

    Some A3 files in the wild use 1-based source indices with a leading target
    NULL entry, while aligner wrappers in this package emit 0-based source
    indices. The source token map itself is 0-based, so this function maps token
    ordinals back onto the alignment index convention present in the file.
    """
    items = sorted(pair._src_index_to_unit_map.items())  # noqa: SLF001
    if not items:
        return []

    source_len = len(items)
    aligned_source_indices = set(pair._src_to_tgt_alignment_indices.keys())  # noqa: SLF001
    target_has_null = any(
        _normalize_token(tok) == "null"
        for tok in pair._tgt_index_to_unit_map.values()  # noqa: SLF001
    )
    one_based = target_has_null or (
        source_len in aligned_source_indices and 0 not in aligned_source_indices
    )
    base = 1 if one_based else 0

    return [(ordinal + base, token) for ordinal, (_, token) in enumerate(items)]


def _ordered_target_tokens(
    pair: WordAlignedSentenceStringPair,
    *,
    include_null: bool = False,
) -> List[Token]:
    items = sorted(pair._tgt_index_to_unit_map.items())  # noqa: SLF001
    if include_null:
        return items
    return [(idx, tok) for idx, tok in items if _normalize_token(tok) != "null"]


def _null_target_indices(pair: WordAlignedSentenceStringPair) -> Set[int]:
    return {
        idx
        for idx, tok in pair._tgt_index_to_unit_map.items()  # noqa: SLF001
        if _normalize_token(tok) == "null"
    }


def _looks_like_main_verb(token: str, profile: LanguageHeuristicProfile) -> bool:
    if token in profile.common_verb_roots:
        return True
    return any(token.endswith(suffix) for suffix in profile.verb_suffixes)


def _merge_overlapping(groups: Iterable[Iterable[int]]) -> List[Group]:
    merged: List[Set[int]] = []
    for group in groups:
        group_set = set(group)
        if len(group_set) < 2:
            continue

        touched: List[int] = []
        for idx, existing in enumerate(merged):
            if group_set & existing:
                touched.append(idx)

        if not touched:
            merged.append(group_set)
            continue

        for idx in reversed(touched):
            group_set.update(merged.pop(idx))
        merged.append(group_set)

    return [tuple(sorted(group)) for group in merged if len(group) >= 2]


def find_local_word_groups(
    tokens: Sequence[Token],
    profile: LanguageHeuristicProfile,
) -> List[Group]:
    """
    Identify local word groups from token text alone.

    The first version intentionally focuses on high-signal Hindi/Indic patterns:
    noun/pronoun + postposition groups and main verb + auxiliaries groups.
    """
    raw_groups: List[List[int]] = []
    normalized = [(idx, _normalize_token(tok)) for idx, tok in tokens]
    token_count = len(normalized)

    # Noun/pronoun + postposition groups, including multi-token postpositions
    # such as "के लिए" and particle extensions such as "में भी".
    for pos, (align_idx, token) in enumerate(normalized):
        if token not in profile.postpositions or pos == 0:
            continue

        head_pos = pos - 1
        if normalized[head_pos][1] in profile.particles and head_pos > 0:
            head_pos -= 1
        if normalized[head_pos][1] in profile.postpositions and head_pos > 0:
            head_pos -= 1

        group = [normalized[head_pos][0], align_idx]
        cursor = pos + 1
        while cursor < token_count:
            next_idx, next_token = normalized[cursor]
            if next_token in profile.postpositions or next_token in profile.particles:
                group.append(next_idx)
                cursor += 1
                continue
            break
        raw_groups.append(group)

    # Verb + auxiliary groups. Particles may intervene locally, e.g.
    # "लगी ही रहती है".
    for pos, (align_idx, token) in enumerate(normalized):
        if not _looks_like_main_verb(token, profile):
            continue

        group = [align_idx]
        cursor = pos + 1
        gap = 0
        saw_aux = False
        while cursor < token_count and gap <= profile.max_group_gap:
            next_idx, next_token = normalized[cursor]
            if next_token in profile.auxiliaries:
                group.append(next_idx)
                saw_aux = True
                gap = 0
            elif next_token in profile.particles:
                group.append(next_idx)
                gap += 1
            else:
                break
            cursor += 1

        if saw_aux:
            raw_groups.append(group)

    return _merge_overlapping(raw_groups)


def _real_targets_for_source(
    pair: WordAlignedSentenceStringPair,
    source_index: int,
    null_targets: Set[int],
) -> Set[int]:
    return set(pair.get_aligned_targets(source_index)) - null_targets


def _expand_source_groups(
    pair: WordAlignedSentenceStringPair,
    groups: Sequence[Group],
    null_targets: Set[int],
) -> int:
    added = 0
    for group in groups:
        anchor_targets: Set[int] = set()
        for source_index in group:
            anchor_targets.update(_real_targets_for_source(pair, source_index, null_targets))
        if not anchor_targets:
            continue

        for source_index in group:
            if _real_targets_for_source(pair, source_index, null_targets):
                continue
            for target_index in anchor_targets:
                if not pair.has_alignment(source_index, target_index):
                    pair.add_alignment(source_index, target_index)
                    added += 1
    return added


def _expand_target_groups(
    pair: WordAlignedSentenceStringPair,
    groups: Sequence[Group],
) -> int:
    added = 0
    for group in groups:
        anchor_sources: Set[int] = set()
        for target_index in group:
            anchor_sources.update(pair.get_aligned_sources(target_index))
        if not anchor_sources:
            continue

        for target_index in group:
            if pair.get_aligned_sources(target_index):
                continue
            for source_index in anchor_sources:
                if not pair.has_alignment(source_index, target_index):
                    pair.add_alignment(source_index, target_index)
                    added += 1
    return added


def _remove_resolved_null_alignments(
    pair: WordAlignedSentenceStringPair,
    null_targets: Set[int],
) -> int:
    removed = 0
    if not null_targets:
        return removed

    for source_index in list(pair._src_to_tgt_alignment_indices.keys()):  # noqa: SLF001
        real_targets = _real_targets_for_source(pair, source_index, null_targets)
        if not real_targets:
            continue
        for null_target in null_targets:
            if pair.has_alignment(source_index, null_target):
                pair.remove_alignment(source_index, null_target)
                removed += 1
    return removed


class LocalGroupAlignmentRefiner:
    """
    Refine word alignments by expanding local word groups.

    Args:
        src_lang: Source language code/name. Profiles currently cover Hindi and
            closely related Indo-Aryan languages with similar postpositions.
        tgt_lang: Target language code/name.
        remove_null_alignments: Remove NULL links once a source token receives
            at least one real target alignment.
        profiles: Optional custom language profiles.
    """

    def __init__(
        self,
        src_lang: Optional[str] = None,
        tgt_lang: Optional[str] = None,
        *,
        remove_null_alignments: bool = True,
        profiles: Sequence[LanguageHeuristicProfile] = DEFAULT_PROFILES,
    ) -> None:
        self.src_lang = src_lang
        self.tgt_lang = tgt_lang
        self.remove_null_alignments = remove_null_alignments
        self.profiles = profiles

    def refine_pair(
        self,
        pair: WordAlignedSentenceStringPair,
        *,
        src_lang: Optional[str] = None,
        tgt_lang: Optional[str] = None,
    ) -> Tuple[WordAlignedSentenceStringPair, RefinementStats]:
        """Return a refined copy of one aligned sentence pair."""
        refined = pair.create_copy()
        stats = RefinementStats(sentence_pairs=1)
        null_targets = _null_target_indices(refined)

        source_profile = get_profile(src_lang or self.src_lang, self.profiles)
        if source_profile is not None:
            source_groups = find_local_word_groups(_ordered_source_tokens(refined), source_profile)
            stats.source_groups = len(source_groups)
            stats.alignments_added += _expand_source_groups(refined, source_groups, null_targets)

        target_profile = get_profile(tgt_lang or self.tgt_lang, self.profiles)
        if target_profile is not None:
            target_groups = find_local_word_groups(_ordered_target_tokens(refined), target_profile)
            stats.target_groups = len(target_groups)
            stats.alignments_added += _expand_target_groups(refined, target_groups)

        if self.remove_null_alignments:
            stats.null_alignments_removed += _remove_resolved_null_alignments(
                refined, null_targets
            )

        return refined, stats

    def refine_file(
        self,
        alignment_file: Path,
        output_file: Path,
        *,
        src_lang: Optional[str] = None,
        tgt_lang: Optional[str] = None,
        encoding: str = "utf-8",
    ) -> RefinementStats:
        """Refine all sentence pairs in a GIZA++ A3.final file."""
        giza = GIZAPPA3FinalFile(str(alignment_file), encoding)
        if giza.read_file() != 0:
            raise ValueError(f"Could not read A3.final file: {alignment_file}")

        output = GIZAPPA3FinalFile(str(output_file), encoding)
        total = RefinementStats()

        for index, pair in giza.get_all_sentence_pairs().items():
            refined, stats = self.refine_pair(pair, src_lang=src_lang, tgt_lang=tgt_lang)
            total.update(stats)
            output.add_sentence_pair(index, refined)

        if output.save_file_as(str(output_file), encoding) != 0:
            raise ValueError(f"Could not write refined A3.final file: {output_file}")

        return total


def _blank_target_line_from_pair(pair: WordAlignedSentenceStringPair) -> str:
    return " ".join(
        f"{token} ({{ }})"
        for _, token in _ordered_target_tokens(pair, include_null=True)
    )


def symmetrize_refined_pair(
    forward_pair: WordAlignedSentenceStringPair,
    backward_pair: WordAlignedSentenceStringPair,
) -> WordAlignedSentenceStringPair:
    """Create a symmetrized pair from refined forward/backward A3 pairs."""
    src_to_tgt = forward_pair.get_aligned_indices_for_sentence_pair()
    tgt_to_src_original = {
        Pair(p.second, p.first)
        for p in backward_pair.get_aligned_indices_for_sentence_pair()
    }
    sym_indices = GIZAPPUtils.symmetrize_alignment_indices_gdfa(
        src_to_tgt, tgt_to_src_original
    )

    sym_pair = WordAlignedSentenceStringPair(
        forward_pair.get_metadata() or "",
        forward_pair.get_src_sentence() or "",
        _blank_target_line_from_pair(forward_pair),
    )
    for pair in sym_indices:
        sym_pair.add_alignment(pair.first, pair.second)
    return sym_pair


def refine_bidirectional_files(
    forward_file: Path,
    backward_file: Path,
    *,
    sym_output_file: Path,
    src_lang: Optional[str] = None,
    tgt_lang: Optional[str] = None,
    forward_output_file: Optional[Path] = None,
    backward_output_file: Optional[Path] = None,
    encoding: str = "utf-8",
    remove_null_alignments: bool = True,
) -> Tuple[Path, Optional[Path], Optional[Path], Mapping[str, RefinementStats]]:
    """
    Refine forward/backward A3 files and write a symmetrized .A3.final file.

    Returns:
        Tuple of (sym_output_file, forward_output_file, backward_output_file, stats).
    """
    forward_giza = GIZAPPA3FinalFile(str(forward_file), encoding)
    backward_giza = GIZAPPA3FinalFile(str(backward_file), encoding)
    if forward_giza.read_file() != 0:
        raise ValueError(f"Could not read forward A3.final file: {forward_file}")
    if backward_giza.read_file() != 0:
        raise ValueError(f"Could not read backward A3.final file: {backward_file}")

    forward_pairs = forward_giza.get_all_sentence_pairs()
    backward_pairs = backward_giza.get_all_sentence_pairs()
    if set(forward_pairs) != set(backward_pairs):
        raise ValueError("Forward and backward A3 files contain different sentence IDs")

    refiner = LocalGroupAlignmentRefiner(
        src_lang,
        tgt_lang,
        remove_null_alignments=remove_null_alignments,
    )
    reverse_refiner = LocalGroupAlignmentRefiner(
        tgt_lang,
        src_lang,
        remove_null_alignments=remove_null_alignments,
    )

    sym_giza = GIZAPPA3FinalFile(str(sym_output_file), encoding)
    fwd_out = (
        GIZAPPA3FinalFile(str(forward_output_file), encoding)
        if forward_output_file
        else None
    )
    bwd_out = (
        GIZAPPA3FinalFile(str(backward_output_file), encoding)
        if backward_output_file
        else None
    )
    fwd_stats = RefinementStats()
    bwd_stats = RefinementStats()

    for index in sorted(forward_pairs):
        refined_forward, stats = refiner.refine_pair(forward_pairs[index])
        fwd_stats.update(stats)
        refined_backward, reverse_stats = reverse_refiner.refine_pair(
            backward_pairs[index]
        )
        bwd_stats.update(reverse_stats)

        if fwd_out is not None:
            fwd_out.add_sentence_pair(index, refined_forward)
        if bwd_out is not None:
            bwd_out.add_sentence_pair(index, refined_backward)
        sym_giza.add_sentence_pair(
            index,
            symmetrize_refined_pair(refined_forward, refined_backward),
        )

    if (
        forward_output_file
        and fwd_out
        and fwd_out.save_file_as(str(forward_output_file), encoding) != 0
    ):
        raise ValueError(f"Could not write refined forward A3.final file: {forward_output_file}")
    if (
        backward_output_file
        and bwd_out
        and bwd_out.save_file_as(str(backward_output_file), encoding) != 0
    ):
        raise ValueError(f"Could not write refined backward A3.final file: {backward_output_file}")
    if sym_giza.save_file_as(str(sym_output_file), encoding) != 0:
        raise ValueError(f"Could not write symmetrized A3.final file: {sym_output_file}")

    return (
        sym_output_file,
        forward_output_file,
        backward_output_file,
        {"forward": fwd_stats, "backward": bwd_stats},
    )
