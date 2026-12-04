"""Gera site/pronuncia/<letra>.json a partir do CMU Pronouncing Dictionary (cmudict.dict).

Uso: python ferramentas/gerar_pronuncia.py caminho/para/cmudict.dict
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / "site" / "pronuncia"


def main(arq):
    grupos = defaultdict(dict)
    for linha in open(arq, encoding="utf-8"):
        linha = linha.split("#")[0].strip()
        if not linha:
            continue
        palavra, *fones = linha.split()
        alternativa = re.search(r"\(\d+\)$", palavra)
        palavra = re.sub(r"\(\d+\)$", "", palavra).lower()
        if alternativa or palavra in grupos[palavra[0] if palavra[0].isalpha() else "_"]:
            continue  # fica só a pronúncia principal
        letra = palavra[0] if "a" <= palavra[0] <= "z" else "_"
        grupos[letra][palavra] = " ".join(fones)
    SAIDA.mkdir(parents=True, exist_ok=True)
    total = 0
    for letra, d in sorted(grupos.items()):
        (SAIDA / f"{letra}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        total += len(d)
    print(f"{total} palavras em {len(grupos)} arquivos em {SAIDA}")


if __name__ == "__main__":
    main(sys.argv[1])
