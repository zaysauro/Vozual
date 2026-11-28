import pytest
from vozual.alignment import apply_aligned_words
from vozual.model import Cue, Word


def _cue():
    return Cue(id=1, start=0.0, end=2.0, words=[Word("Olá mundo", 0.0, 2.0)])


def test_applies_word_level_timestamps_and_confidence():
    cue = _cue()
    count = apply_aligned_words([cue], [{"words": [
        {"word": "Olá", "start": 0.12, "end": 0.55, "score": 0.97},
        {"word": "mundo", "start": 0.61, "end": 1.2, "score": 0.88},
    ]}])
    assert count == 2
    assert [w.text for w in cue.words] == ["Olá", "mundo"]
    assert cue.words[0].start == pytest.approx(0.12)
    assert cue.words[1].end == pytest.approx(1.2)
    assert cue.context["alignment"]["status"] == "aligned"
    assert cue.context["alignment"]["mean_score"] == pytest.approx(0.925)


def test_missing_alignment_keeps_original_srt_timing():
    cue = _cue()
    count = apply_aligned_words([cue], [{"words": []}])
    assert count == 0
    assert cue.words[0].start == 0.0
    assert cue.context["alignment"]["status"] == "no_word_timestamps"


def test_invalid_words_are_discarded_without_destroying_original_words():
    cue = _cue()
    count = apply_aligned_words([cue], [{"words": [
        {"word": "bad", "start": 1.0, "end": 0.5},
        {"word": "", "start": 0.1, "end": 0.2},
    ]}])
    assert count == 0
    assert cue.words[0].text == "Olá mundo"
