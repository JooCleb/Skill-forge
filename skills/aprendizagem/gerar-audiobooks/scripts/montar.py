"""Montar áudio local na ordem do plano, sem chamadas de síntese."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import wave


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", *args], check=True)


def escapar(s):
    return re.sub(r"([\\;=#])", r"\\\1", " ".join(s.splitlines()))


def medir(arquivo, esperado, marcas=None):
    dados = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_chapters", "-show_format", "-of", "json", arquivo]))
    duracao = float(dados["format"]["duration"])
    if abs(duracao - esperado) > .35:
        raise ValueError(f"Duração divergente em {arquivo}")
    if marcas is not None:
        caps = dados["chapters"]
        if len(caps) != len(marcas) or any(
            abs(float(c["start_time"]) - t) > .1 for c, t in zip(caps, marcas)):
            raise ValueError(f"Capítulos divergentes em {arquivo}")
    print(f"{arquivo.name} — {duracao:.2f} s")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pasta", type=Path)
    p.add_argument("saida", type=Path)
    p.add_argument("--formatos", nargs="+", choices=["mp3", "m4b", "continuo"], required=True)
    a = p.parse_args()
    plano = json.loads((a.pasta / "plano.json").read_text(encoding="utf-8"))
    caps = plano["capitulos"]
    entradas = []
    for cap in caps:
        grupo = []
        for b in cap["blocos"]:
            nome = b["id"]
            if not re.fullmatch(r"[0-9]{3,}-[0-9]{4,}-[0-9a-f]{12}", nome):
                p.error("Identificador de bloco inválido")
            texto = (a.pasta / (nome + ".txt")).read_text(encoding="utf-8")
            if not hashlib.sha256((plano["voz"] + "\0" + texto).encode()).hexdigest().startswith(nome.split("-")[-1]):
                p.error(f"Texto ou voz mudou em {nome}. Refazer o plano.")
            fontes = [f for f in a.pasta.glob(nome + ".*") if f.suffix.lower() in
                      (".wav", ".mp3", ".m4a", ".ogg", ".aac", ".flac", ".opus")]
            if len(fontes) != 1:
                p.error(f"Esperado um áudio para {nome}, encontrados {len(fontes)}")
            grupo.append(fontes[0].resolve())
        if not grupo:
            p.error("Capítulo vazio")
        entradas.append(grupo)
    a.saida.mkdir(parents=True, exist_ok=False)
    titulo = plano["titulo"]
    autor = plano.get("autor", "")
    taxa = 32000
    with TemporaryDirectory(dir=a.saida) as tmp:
        base = Path(tmp).resolve()
        meta = [";FFMETADATA1", "title=" + escapar(titulo), "artist=" + escapar(autor)]
        lista, marcas = [], []
        quadros = 0
        for i, (cap, grupo) in enumerate(zip(caps, entradas), 1):
            nome = f"{i:03d}.wav"
            wav = base / nome
            inicio = quadros
            marcas.append(inicio / taxa)
            with wave.open(str(wav), "wb") as out:
                out.setparams((1, 2, taxa, 0, "NONE", "NONE"))
                for fonte in grupo:
                    parte = base / "parte.pcm"
                    ffmpeg("-protocol_whitelist", "file", "-i", fonte, "-map", "0:a:0",
                           "-ar", str(taxa), "-ac", "1", "-f", "s16le", parte)
                    if not parte.stat().st_size:
                        raise ValueError(f"Áudio vazio em {fonte.name}")
                    with parte.open("rb") as f:
                        while dados := f.read(1048576):
                            out.writeframesraw(dados)
                    parte.unlink()
                quadros += out.getnframes()
            lista.append(f"file '{nome}'")
            meta.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(inicio*1000/taxa)}",
                         f"END={round(quadros*1000/taxa)}", "title=" + escapar(cap["titulo"])])
            if "mp3" in a.formatos:
                arquivo = a.saida / f"{i:03d}.mp3"
                ffmpeg("-i", wav, "-metadata", "title=" + cap["titulo"], "-metadata", "album=" + titulo,
                       "-metadata", "artist=" + autor, "-metadata", f"track={i}/{len(caps)}",
                       "-c:a", "libmp3lame", "-b:a", "96k", arquivo)
                medir(arquivo, (quadros - inicio) / taxa)
            if set(a.formatos) == {"mp3"}:
                wav.unlink()
        (base / "lista.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")
        (base / "meta.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")
        for formato in ("m4b", "continuo"):
            if formato not in a.formatos:
                continue
            livro = formato == "m4b"
            arquivo = a.saida / ("Livro.m4b" if livro else "Completo.mp3")
            codec = ["-c:a", "aac", "-f", "ipod", "-movflags", "+faststart"] if livro else ["-c:a", "libmp3lame"]
            ffmpeg("-f", "concat", "-safe", "1", "-i", base / "lista.txt", "-f", "ffmetadata",
                   "-i", base / "meta.txt", "-map", "0:a:0", "-map_metadata", "1",
                   "-map_chapters", "1" if livro else "-1", *codec, "-b:a", "96k", arquivo)
            medir(arquivo, quadros / taxa, marcas if livro else None)


if __name__ == "__main__":
    main()
