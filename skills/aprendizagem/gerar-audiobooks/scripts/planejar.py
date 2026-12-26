"""Dividir a versão revisada para narração. Não enviar conteúdo a serviços."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def dividir(texto, limite):
    inicio = 0
    while inicio < len(texto):
        fim = min(len(texto), inicio + limite)
        if fim < len(texto):
            trecho = texto[inicio:fim + 1]
            candidatos = []
            for padrao in (r"\n(?=[ \t]*\n)", r"""[.!?…]["'»’”)]*(?=\s)""",
                           r"(?=\n)", r"[,;:](?=\s)", r"(?=\s)"):
                pontos = [m.end() for m in re.finditer(padrao, trecho)
                          if 0 < m.end() <= fim - inicio and trecho[:m.end()].strip()]
                if pontos:
                    candidatos.append(pontos[-1])
                    if pontos[-1] >= (fim - inicio) * .55:
                        fim = inicio + pontos[-1]
                        break
            else:
                if not candidatos:
                    raise ValueError(f"Revisar palavra longa ou espaço excessivo na posição {inicio}")
                fim = inicio + max(candidatos)
        if texto[inicio:fim].strip():
            yield inicio, fim
        inicio = fim
        while inicio < len(texto) and texto[inicio].isspace():
            inicio += 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("obra", type=Path)
    p.add_argument("pasta", type=Path)
    p.add_argument("--limite", type=int, required=True)
    a = p.parse_args()
    if a.limite < 1:
        p.error("O limite deve ser maior que zero")
    obra = json.loads(a.obra.read_text(encoding="utf-8-sig"))
    if not obra["titulo"].strip() or not obra["capitulos"] or not obra["voz"].strip():
        p.error("Informar título, configuração da voz e capítulos")
    total = palavras = caracteres = 0
    arquivos = {}
    for i, cap in enumerate(obra["capitulos"], 1):
        fonte = cap.pop("texto").strip()
        if not fonte or not cap["titulo"].strip():
            p.error(f"Capítulo {i} incompleto")
        palavras += len(fonte.split())
        cap["blocos"] = []
        for j, (ini, fim) in enumerate(dividir(fonte, a.limite), 1):
            trecho = fonte[ini:fim]
            chave = hashlib.sha256((obra["voz"] + "\0" + trecho).encode()).hexdigest()
            nome = f"{i:03d}-{j:04d}-{chave[:12]}"
            arquivos[nome] = trecho
            cap["blocos"].append(dict(id=nome, inicio=ini, fim=fim, caracteres=len(trecho)))
            total += 1
            caracteres += len(trecho)
        if "".join("".join(arquivos[b["id"]].split()) for b in cap["blocos"]) != "".join(fonte.split()):
            raise ValueError(f"Falha de cobertura no capítulo {i}")
    a.pasta.mkdir(parents=True, exist_ok=False)
    for nome, trecho in arquivos.items():
        (a.pasta / (nome + ".txt")).write_text(trecho, encoding="utf-8")
    (a.pasta / "plano.json").write_text(json.dumps(obra, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{total} blocos, {palavras} palavras, {caracteres} caracteres para síntese")


if __name__ == "__main__":
    main()
