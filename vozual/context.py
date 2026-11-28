"""Interpretação semântica conservadora para complementar sinais acústicos.

Este módulo não afirma conhecer o estado emocional real de uma pessoa.
Produz hipóteses linguísticas com evidências explícitas e confiança limitada.
Não requer modelos remotos nem dependências adicionais.
"""
from __future__ import annotations
import re
from dataclasses import dataclass

LEXICONS = {
    "pt": {
        "happy": {"feliz", "alegre", "maravilhoso", "ótimo", "adorei", "amo", "obrigado", "obrigada", "consegui", "incrível", "excelente", "parabéns"},
        "sad": {"triste", "sozinho", "sozinha", "saudade", "perdi", "morreu", "choro", "chorar", "desisto", "vazio", "vazia"},
        "angry": {"odeio", "raiva", "inferno", "droga", "absurdo", "mentira", "chega", "cale", "idiota", "nojento"},
        "fearful": {"medo", "perigo", "socorro", "ajuda", "assustado", "assustada", "ameaça", "fugir", "cuidado"},
        "surprised": {"inacreditável", "sério", "impossível", "uau", "nossa", "caramba"},
        "disgusted": {"nojo", "nojento", "nojenta", "asqueroso", "asquerosa", "eca"},
    },
    "en": {
        "happy": {"happy", "glad", "wonderful", "great", "love", "amazing", "excellent", "congratulations", "thanks"},
        "sad": {"sad", "lonely", "miss", "lost", "died", "cry", "hopeless", "empty", "goodbye"},
        "angry": {"hate", "angry", "damn", "hell", "absurd", "liar", "enough", "idiot", "disgusting"},
        "fearful": {"afraid", "scared", "fear", "danger", "help", "please", "threat", "run", "careful"},
        "surprised": {"unbelievable", "seriously", "impossible", "wow", "really"},
        "disgusted": {"disgusting", "gross", "nasty", "ew"},
    },
}
NEGATIONS = {"não", "nunca", "nem", "jamais", "not", "never", "no"}
SARCASM_PATTERNS = (
    r"\b(claro que sim|que maravilha|parabéns mesmo|ótima ideia|aham,? tá)\b",
    r"\b(sure,? thing|great idea|yeah,? right|oh,? wonderful)\b",
)
TOKEN_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)


@dataclass
class SemanticResult:
    label: str
    valence: float
    confidence: float
    evidence: list[str]
    sarcasm_candidate: bool = False


def analyze_text(text: str, language: str | None = None) -> SemanticResult:
    """Classifica pistas lexicais; retorna neutral quando a evidência é fraca."""
    normalized = (text or "").casefold()
    lang = (language or "").split("-")[0].lower()
    lexicon = LEXICONS.get(lang, LEXICONS["pt"] if not lang or lang.startswith("pt") else {})
    tokens = TOKEN_RE.findall(normalized)
    scores: dict[str, float] = {}
    evidence: list[str] = []
    for label, words in lexicon.items():
        hits = [token for token in tokens if token in words]
        if hits:
            negated = any(
                any(t in NEGATIONS for t in tokens[max(0, i - 2):i])
                for i, token in enumerate(tokens) if token in words
            )
            scores[label] = float(len(hits)) * (0.35 if negated else 1.0)
            evidence.extend(hits)
    sarcasm = any(re.search(pattern, normalized) for pattern in SARCASM_PATTERNS)
    if not scores:
        return SemanticResult("neutral", 0.0, 0.15, evidence, sarcasm)
    label, score = max(scores.items(), key=lambda item: item[1])
    confidence = min(0.55, 0.25 + 0.12 * score)
    valence = {"happy": 0.7, "sad": -0.65, "angry": -0.7,
               "fearful": -0.55, "surprised": 0.15, "disgusted": -0.7}[label]
    if sarcasm:
        evidence.append("padrão linguístico possivelmente sarcástico")
    return SemanticResult(label, valence, confidence, evidence, sarcasm)
