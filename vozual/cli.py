"""Linha de comando: `vozual analyze`, `vozual export`, `vozual play`."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from . import __version__
from .export import to_ass, to_srt, to_vtt
from .model import Document


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="vozual", description="Legendas vivas a partir de áudio e vídeo.")
    p.add_argument("--version", action="version", version=f"vozual {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="Analisa uma mídia e gera .vzl.json, .srt e .ass")
    a.add_argument("media", help="vídeo ou áudio (qualquer formato que o ffmpeg leia)")
    a.add_argument("--srt", help="usa uma transcrição .srt existente em vez do Whisper")
    a.add_argument("--model", default="base", help="tamanho do Whisper: tiny, base, small, medium, large-v3")
    a.add_argument("--language", help="código do idioma, ex.: pt (padrão: detectar)")
    a.add_argument("--emotion", default="heuristic", choices=["heuristic", "emotion2vec", "hybrid"])
    a.add_argument("--events", default="energy", choices=["none", "energy", "panns"])
    a.add_argument("--diarization", default="none", choices=["none", "pyannote"],
                   help="identifica falantes (opcional; requer HF_TOKEN e vozual[diarization])")
    a.add_argument("--align", default="none", choices=["none", "whisperx"],
                   help="alinha palavras de um SRT ao áudio (opcional; requer vozual[alignment] e --language)")
    a.add_argument("--no-smooth", action="store_true", help="não suavizar entre palavras vizinhas")
    a.add_argument("-o", "--out", help="pasta de saída (padrão: ao lado da mídia)")
    a.add_argument("--intensity", type=float, default=1.0, help="intensidade visual do .ass (padrão 1.0)")

    e = sub.add_parser("export", help="Converte um .vzl.json em srt, ass ou vtt")
    e.add_argument("vzl")
    e.add_argument("--format", choices=["srt", "ass", "vtt"], required=True)
    e.add_argument("--intensity", type=float, default=1.0)
    e.add_argument("-o", "--out")

    pl = sub.add_parser("play", help="Abre o player web local com a mídia e o .vzl")
    pl.add_argument("vzl")
    pl.add_argument("--media", help="caminho da mídia (padrão: o registrado no .vzl)")
    pl.add_argument("--port", type=int, default=8765)

    args = p.parse_args(argv)
    if args.cmd == "analyze":
        return _analyze(args)
    if args.cmd == "export":
        return _export(args)
    if args.cmd == "play":
        return _play(args)
    return 1


def _analyze(args) -> int:
    from .pipeline import analyze

    media = Path(args.media)
    out_dir = Path(args.out) if args.out else media.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = media.stem
    doc = analyze(media, srt=args.srt, whisper_model=args.model, language=args.language, emotion=args.emotion, events=args.events, diarization=args.diarization, alignment=args.align, smooth=not args.no_smooth)
    vzl = doc.save(out_dir / f"{stem}.vzl.json")
    (out_dir / f"{stem}.srt").write_text(to_srt(doc), encoding="utf-8")
    (out_dir / f"{stem}.ass").write_text(to_ass(doc, intensity=args.intensity), encoding="utf-8")
    print(f"[vozual] salvo: {vzl}, {stem}.srt, {stem}.ass")
    print(f"[vozual] para ver: vozual play {vzl} --media {media}")
    return 0


def _export(args) -> int:
    doc = Document.load(args.vzl)
    text = {"srt": lambda: to_srt(doc), "ass": lambda: to_ass(doc, args.intensity), "vtt": lambda: to_vtt(doc)}[args.format]()
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"[vozual] salvo em {args.out}")
    else:
        sys.stdout.write(text)
    return 0


def _play(args) -> int:
    """Serve a pasta do player e a pasta da mídia num servidor local."""
    import functools
    import http.server
    import threading
    from urllib.parse import quote

    vzl = Path(args.vzl).resolve()
    doc = Document.load(vzl)
    media = Path(args.media).resolve() if args.media else (vzl.parent / doc.media.get("path", ""))
    if not media.exists():
        print(f"[vozual] mídia não encontrada: {media}. Passe --media.", file=sys.stderr)
        return 2
    player_dir = Path(__file__).resolve().parent.parent / "player"

    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):  # /player/... -> pasta do player; /data/... -> pasta dos arquivos
            path = path.split("?", 1)[0]
            if path.startswith("/data/"):
                return str(vzl.parent / Path(path[6:]).name) if Path(path[6:]).name == vzl.name else str(media.parent / Path(path[6:]).name)
            rel = path[len("/player/"):] if path.startswith("/player/") else "index.html"
            return str(player_dir / (rel or "index.html"))

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/player/index.html?media=/data/{quote(media.name)}&vzl=/data/{quote(vzl.name)}"
    print(f"[vozual] player em {url}  (Ctrl+C para sair)")
    threading.Thread(target=lambda: webbrowser.open(url), daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
