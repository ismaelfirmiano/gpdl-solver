import random
import signal
import sys

from comparador import equivalentes
from pdl_sintaxe import imprime_prog
from solucionador import decidir
from testes_automaticos import (ATOMOS, Tempo, _alarme, acoes_prog, com_limite,
                                gera_prog, implica, modelo_aleatorio, rel)


# reescreve o programa por uma regra que não muda o que ele faz
def reescreve(rng, p):
    k = p[0]
    opcoes = []
    if k == "if":
        B, a, b = p[1], p[2], p[3]
        opcoes += [("if", ("not", B), b, a), ("if", ("and", B, B), a, b), ("if", ("not", ("not", B)), a, b)]
        if a == b:
            opcoes.append(a)
    if k == "seq":
        a, b = p[1], p[2]
        if b[0] == "seq":
            opcoes.append(("seq", ("seq", a, b[1]), b[2]))
        if a[0] == "seq":
            opcoes.append(("seq", a[1], ("seq", a[2], b)))
        if a[0] == "if":
            opcoes.append(("if", a[1], ("seq", a[2], b), ("seq", a[3], b)))
    if k == "while":
        opcoes += [("while", ("not", ("not", p[1])), p[2]), ("seq", p, p)]
    filhos = {"seq": [1, 2], "if": [2, 3], "while": [2]}.get(k, [])
    if filhos and (not opcoes or rng.random() < 0.6):
        i = rng.choice(filhos)
        novo = list(p)
        novo[i] = reescreve(rng, p[i])
        return tuple(novo)
    return rng.choice(opcoes) if opcoes else p


# procura um modelo sorteado em que os programas ligam mundos diferentes
def diferem(p, q, rng, tentativas=4000):
    acoes = set()
    acoes_prog(p, acoes)
    acoes_prog(q, acoes)
    for _ in range(tentativas):
        m = modelo_aleatorio(rng, sorted(acoes), 5)
        if rel(m, p) != rel(m, q):
            return True
    return False


# sorteia pares de programas e confere o comparador
def main(argv):
    total = int(argv[0]) if argv else 300
    rng = random.Random(int(argv[1]) if len(argv) > 1 else 1)
    signal.signal(signal.SIGALRM, _alarme)
    n_eq = n_dif = n_tempo = 0
    erros = []
    for i in range(total):
        p = gera_prog(rng, rng.choice([2, 3]))
        # posições pares: o segundo é reescrita do primeiro; ímpares: sorteado
        if i % 2 == 0:
            q = reescreve(rng, p)
            if rng.random() < 0.5:
                q = reescreve(rng, q)
        else:
            q = gera_prog(rng, rng.choice([2, 3]))
        t1, t2 = imprime_prog(p), imprime_prog(q)
        try:
            if not equivalentes(t1, t1):
                erros.append((t1, t2, "programa não é equivalente a ele mesmo"))
                continue
            sai = equivalentes(t1, t2)
        except Exception as e:
            erros.append((t1, t2, f"exceção {type(e).__name__}: {e}"))
            continue
        # equivalentes se <p>X implica <q>X e o contrário, para uma letra nova
        X = ("atom", "X")
        try:
            ok = all(com_limite(30, decidir, [], implica(("dia", a, X), ("dia", b, X))).valido
                     for a, b in ((p, q), (q, p)))
        except Tempo:
            n_tempo += 1
            continue
        if ok != sai:
            erros.append((t1, t2, f"comparador={sai}, tableaux={ok}"))
        try:
            sem = all(com_limite(30, decidir, [], implica(("dia", a, X), ("dia", b, X)), False).valido
                      for a, b in ((p, q), (q, p)))
            if sem != ok:
                erros.append((t1, t2, "tableau com poda e sem poda dão respostas diferentes"))
        except Tempo:
            pass
        # confere o resultado do comparador com modelos sorteados
        if sai:
            n_eq += 1
            if diferem(p, q, rng, 1000):
                erros.append((t1, t2, "comparador diz SIM mas um modelo diferencia os programas"))
        else:
            n_dif += 1
            if not diferem(p, q, rng):
                erros.append((t1, t2, "comparador diz NÃO mas não achei modelo que diferencie"))
    print(f"pares: {total}  equivalentes: {n_eq}  diferentes: {n_dif}  tempo esgotado: {n_tempo}")
    if erros:
        print(f"*** {len(erros)} PROBLEMAS ***")
        for a, b, m in erros[:15]:
            print(" ", a, " || ", b, "->", m)
        return 1
    print("nenhum problema encontrado")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
