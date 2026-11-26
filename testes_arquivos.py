import glob
import os
import sys

from comparador import equivalentes
from pdl_sintaxe import ErroSintaxe
from solucionador import decidir


# linhas do arquivo sem as vazias e sem os comentários
def linhas_de(caminho):
    with open(caminho, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]


# roda os arquivos de teste e compara com o resultado do nome
def main():
    erros = []
    arquivos = sorted(glob.glob(os.path.join("Testes", "Solucionador", "*.in")))
    for caminho in arquivos:
        linhas = linhas_de(caminho)
        # o resultado esperado está no nome do arquivo
        esperado = caminho.endswith("_valido.in")
        try:
            obtido = decidir(linhas[:-1], linhas[-1]).valido
        except ErroSintaxe as e:
            erros.append((caminho, f"erro de sintaxe: {e}"))
            continue
        if obtido != esperado:
            erros.append((caminho, f"esperado {'válido' if esperado else 'inválido'}"))
    print(f"solucionador: {len(arquivos)} arquivos")
    arquivos = sorted(glob.glob(os.path.join("Testes", "Comparador", "*.in")))
    for caminho in arquivos:
        linhas = linhas_de(caminho)
        esperado = caminho.endswith("_equivalentes.in")
        try:
            obtido = equivalentes(linhas[0], linhas[1])
        except ErroSintaxe as e:
            erros.append((caminho, f"erro de sintaxe: {e}"))
            continue
        if obtido != esperado:
            erros.append((caminho, f"esperado {'equivalentes' if esperado else 'diferentes'}"))
    print(f"comparador: {len(arquivos)} arquivos")
    if erros:
        print(f"*** {len(erros)} PROBLEMAS ***")
        for c, m in erros:
            print(" ", c, "->", m)
        return 1
    print("todos os arquivos deram o resultado esperado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
