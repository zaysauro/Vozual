from vozual.diarization import assign_speakers
from vozual.model import Cue, Word


def _cue(start, end, speaker=None):
    return Cue(id=1, start=start, end=end, words=[Word("fala", start, end)], speaker=speaker)


def test_assigns_stable_ids_by_first_appearance():
    cues = [_cue(2.0, 3.0), _cue(0.0, 1.0)]
    tracks = [(2.0, 3.0, "B"), (0.0, 1.0, "A")]
    assign_speakers(cues, tracks)
    assert cues[1].speaker == "S1"
    assert cues[0].speaker == "S2"


def test_uses_dominant_temporal_overlap():
    cue = _cue(0.0, 2.0)
    assign_speakers([cue], [(0.0, 0.7, "A"), (0.5, 2.0, "B")])
    assert cue.speaker == "S2"
    assert cue.context["diarization"]["coverage"] == 0.75


def test_preserves_explicit_srt_speaker():
    cue = _cue(0.0, 1.0, "Narrador")
    assign_speakers([cue], [(0.0, 1.0, "A")])
    assert cue.speaker == "Narrador"
    assert "diarization" not in cue.context


def test_ignores_tracks_below_minimum_coverage():
    cue = _cue(0.0, 2.0)
    assign_speakers([cue], [(0.0, 0.1, "A")])
    assert cue.speaker is None
    assert cue.context["diarization"]["status"] == "insufficient_overlap"
