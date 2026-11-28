from vozual.context import analyze_text
from vozual.emotion import EmotionResult
from vozual.fusion import fuse_emotion
from vozual.model import Cue, Word


def _cue(text):
    words = [Word(token, 0.0, 0.2) for token in text.split()]
    return Cue(id=1, start=0, end=1, words=words)


def test_portuguese_semantic_hints_are_low_confidence():
    result = analyze_text("Estou muito feliz, consegui!")
    assert result.label == "happy"
    assert 0 < result.confidence <= 0.55
    assert "feliz" in result.evidence


def test_default_language_uses_portuguese_lexicon():
    assert analyze_text("estou feliz").label == "happy"


def test_english_semantic_hints():
    assert analyze_text("I am afraid", "en").label == "fearful"


def test_sarcasm_is_candidate_not_fact():
    result = analyze_text("Nossa, que maravilha")
    assert result.sarcasm_candidate
    assert result.confidence <= 0.55


def test_acoustic_shouting_has_priority_over_text():
    cue = _cue("estou feliz")
    acoustic = EmotionResult("shouting", 0.95, 0.0, 0.9)
    result = fuse_emotion(cue, acoustic, "pt")
    assert result.label == "shouting"
    assert cue.context["semantic_label"] == "happy"


def test_semantic_hypothesis_complements_neutral_acoustics():
    cue = _cue("estou feliz")
    acoustic = EmotionResult("neutral", 0.3, 0.0, 0.5)
    result = fuse_emotion(cue, acoustic, "pt")
    assert result.label == "happy"
    assert result.valence > 0
