import itertools
import random
import signal
import sys
import time

from pdl_sintaxe import Modelo, imprime
from solucionador import decidir

# proposições e ações usadas nos sorteios
ATOMOS = ["P", "Q"]
ACOES = ["a", "b"]


# f implica g
def implica(f, g):
    return ("or", ("not", f), g)


# sorteia uma fórmula com a profundidade dada
def gera_formula(rng, prof):
    if prof <= 0 or rng.random() < 0.15:
        return ("atom", rng.choice(ATOMOS))
    t = rng.random()
    if t < 0.12:
        return ("not", gera_formula(rng, prof - 1))
    if t < 0.30:
        return (rng.choice(["and", "or"]), gera_formula(rng, prof - 1), gera_formula(rng, prof - 1))
    return (("dia" if t < 0.65 else "box"), gera_prog(rng, prof - 1), gera_formula(rng, prof - 1))


# sorteia várias fórmulas ligadas por e
def gera_conjuncao(rng):
    f = gera_formula(rng, rng.choice([1, 2, 2, 3]))
    for _ in range(rng.randint(2, 5)):
        g = gera_formula(rng, rng.choice([1, 2, 2, 3]))
        f = ("and", f, ("not", g) if rng.random() < 0.4 else g)
    return f


# sorteia um teste para if ou while
def gera_guarda(rng):
    g = ("atom", rng.choice(ATOMOS))
    if rng.random() < 0.3:
        g = ("not", g)
    if rng.random() < 0.1:
        g = ("and", g, ("atom", rng.choice(ATOMOS)))
    return g


# sorteia um programa
def gera_prog(rng, prof):
    if prof <= 0 or rng.random() < 0.35:
        return ("act", rng.choice(ACOES))
    t = rng.random()
    if t < 0.25:
        return ("seq", gera_prog(rng, prof - 1), gera_prog(rng, prof - 1))
    if t < 0.5:
        return ("if", gera_guarda(rng), gera_prog(rng, prof - 1), gera_prog(rng, prof - 1))
    return ("while", gera_guarda(rng), gera_prog(rng, prof - 1))


# junta as ações que aparecem na fórmula
def acoes_em(f, acc):
    if f[0] == "not":
        acoes_em(f[1], acc)
    elif f[0] in ("and", "or"):
        acoes_em(f[1], acc)
        acoes_em(f[2], acc)
    elif f[0] in ("dia", "box"):
        acoes_prog(f[1], acc)
        acoes_em(f[2], acc)


# junta as ações que aparecem no programa
def acoes_prog(p, acc):
    if p[0] == "act":
        acc.add(p[1])
    elif p[0] == "seq":
        acoes_prog(p[1], acc)
        acoes_prog(p[2], acc)
    elif p[0] == "if":
        acoes_prog(p[2], acc)
        acoes_prog(p[3], acc)
    elif p[0] == "while":
        acoes_prog(p[2], acc)


# pares de mundos que o programa liga no modelo m
def rel(m, p):
    k = p[0]
    if k == "act":
        return set(m.rel.get(p[1], ()))
    if k == "seq":
        r2 = rel(m, p[2])
        return {(u, w) for (u, v) in rel(m, p[1]) for (v2, w) in r2 if v == v2}
    if k == "if":
        B = sat(m, p[1])
        return ({(u, v) for (u, v) in rel(m, p[2]) if u in B}
                | {(u, v) for (u, v) in rel(m, p[3]) if u not in B})
    B = sat(m, p[1])
    passo = {(u, v) for (u, v) in rel(m, p[2]) if u in B}
    # while: repete o corpo enquanto o teste vale
    fecho = {(w, w) for w in m.mundos} | passo
    while True:
        novo = fecho | {(u, w) for (u, v) in fecho for (v2, w) in passo if v == v2}
        if novo == fecho:
            break
        fecho = novo
    return {(u, v) for (u, v) in fecho if v not in B}


# mundos do modelo onde a fórmula vale, sem usar a classe Modelo
def sat(m, f):
    k = f[0]
    if k == "atom":
        return {w for w in m.mundos if f[1] in m.val[w]}
    if k == "not":
        return set(m.mundos) - sat(m, f[1])
    if k == "and":
        return sat(m, f[1]) & sat(m, f[2])
    if k == "or":
        return sat(m, f[1]) | sat(m, f[2])
    r, alvo = rel(m, f[1]), sat(m, f[2])
    if k == "dia":
        return {u for (u, v) in r if v in alvo}
    return {w for w in m.mundos if all(v in alvo for (u, v) in r if u == w)}


# testa todos os modelos pequenos até achar um que satisfaz f
def acha_modelo_exaustivo(f, acoes, max_mundos):
    for n in range(1, max_mundos + 1):
        mundos = list(range(n))
        vals = [frozenset(a for a, b in zip(ATOMOS, bits) if b)
                for bits in itertools.product([0, 1], repeat=len(ATOMOS))]
        opcoes = [[frozenset((u, v) for u, v in enumerate(esc) if v is not None)
                   for esc in itertools.product([None] + mundos, repeat=n)] for _ in acoes]
        for combo in itertools.product(*opcoes):
            r = dict(zip(acoes, combo))
            for val in itertools.product(vals, repeat=n):
                m = Modelo(mundos, dict(zip(mundos, val)), r)
                if 0 in sat(m, f):
                    return m
    return None


# sorteia um modelo
def modelo_aleatorio(rng, acoes, max_mundos):
    n = rng.randint(2, max_mundos)
    mundos = list(range(n))
    val = {w: frozenset(a for a in ATOMOS if rng.random() < 0.5) for w in mundos}
    r = {a: frozenset((u, rng.choice(mundos)) for u in mundos if rng.random() < 0.8) for a in acoes}
    return Modelo(mundos, val, r)


# sorteia modelos até achar um que satisfaz f
def acha_modelo_aleatorio(f, acoes, rng, tentativas, max_mundos):
    for _ in range(tentativas):
        m = modelo_aleatorio(rng, acoes, max_mundos)
        if 0 in sat(m, f):
            return m
    return None


# leis que precisam ser sempre válidas, com programas e fórmulas sorteados
def leis_validas(rng):
    p, q = gera_prog(rng, 2), gera_prog(rng, 2)
    B, f, g = gera_guarda(rng), gera_formula(rng, 2), gera_formula(rng, 2)
    nB = ("not", B)
    w = ("while", B, p)
    ifp = ("if", B, p, q)
    dia, box = (lambda a, h: ("dia", a, h)), (lambda a, h: ("box", a, h))
    ou, e = (lambda x, y: ("or", x, y)), (lambda x, y: ("and", x, y))
    return [
        ("seq", implica(dia(("seq", p, q), f), dia(p, dia(q, f)))),
        ("seq2", implica(dia(p, dia(q, f)), dia(("seq", p, q), f))),
        ("seq-caixa", implica(box(("seq", p, q), f), box(p, box(q, f)))),
        ("if", implica(dia(ifp, f), ou(e(B, dia(p, f)), e(nB, dia(q, f))))),
        ("if2", implica(ou(e(B, dia(p, f)), e(nB, dia(q, f))), dia(ifp, f))),
        ("enquanto", implica(dia(w, f), ou(e(nB, f), e(B, dia(p, dia(w, f)))))),
        ("enquanto2", implica(ou(e(nB, f), e(B, dia(p, dia(w, f)))), dia(w, f))),
        ("enquanto-caixa", implica(box(w, f), e(ou(B, f), ou(nB, box(p, box(w, f)))))),
        ("enquanto-caixa2", implica(e(ou(B, f), ou(nB, box(p, box(w, f)))), box(w, f))),
        ("saida", implica(e(dia(w, f), nB), f)),
        ("dual", implica(box(p, f), ("not", dia(p, ("not", f))))),
        ("K", implica(box(p, implica(f, g)), implica(box(p, f), box(p, g)))),
        ("mono", implica(e(dia(w, f), box(w, implica(f, g))), dia(w, g))),
        ("determinismo", implica(dia(p, f), box(p, f))),
        ("determinismo-enquanto", implica(dia(w, f), box(w, f))),
        ("distribui", implica(e(dia(p, f), box(p, g)), dia(p, e(f, g)))),
        ("distribui-enquanto", implica(e(dia(w, f), box(w, g)), dia(w, e(f, g)))),
    ]


# estouro do tempo limite
class Tempo(Exception):
    pass


def _alarme(sig, frame):
    raise Tempo()


# roda a função com limite de tempo
def com_limite(segundos, funcao, *args):
    signal.alarm(segundos)
    try:
        return funcao(*args)
    finally:
        signal.alarm(0)


# sorteia fórmulas, confere o solucionador e depois as leis
def main(argv):
    total = int(argv[0]) if argv else 500
    rng = random.Random(int(argv[1]) if len(argv) > 1 else 1)
    signal.signal(signal.SIGALRM, _alarme)
    sat_n = unsat_n = tempo = n_poda = n_min = 0
    erros = []
    inicio = time.time()
    # fórmulas sorteadas
    for i in range(total):
        f = gera_conjuncao(rng) if i % 2 else gera_formula(rng, rng.choice([2, 3, 3, 4]))
        acoes = set()
        acoes_em(f, acoes)
        acoes = sorted(acoes)
        try:
            r = com_limite(20, decidir, [], ("not", f))
        except Tempo:
            tempo += 1
            continue
        except Exception as e:
            erros.append((imprime(f), f"exceção {type(e).__name__}: {e}"))
            continue
        try:
            sem_poda = com_limite(20, decidir, [], ("not", f), False)
            n_poda += 1
            if sem_poda.valido != r.valido:
                erros.append((imprime(f), "com poda e sem poda dão respostas diferentes"))
        except Tempo:
            pass
        try:
            sem_min = com_limite(20, decidir, [], ("not", f), True, False)
            n_min += 1
            if sem_min.valido != r.valido:
                erros.append((imprime(f), "com e sem minimização dão respostas diferentes"))
        except Tempo:
            pass
        # insatisfazível: a força bruta não pode achar modelo; satisfazível: o modelo precisa servir
        if r.valido:
            unsat_n += 1
            m = acha_modelo_exaustivo(f, acoes, 2) or acha_modelo_aleatorio(f, acoes, rng, 20000, 5)
            if m is not None:
                erros.append((imprime(f), f"disse INSATISFAZÍVEL mas existe modelo: val={dict(m.val)} rel={dict(m.rel)}"))
        else:
            sat_n += 1
            if 1 not in sat(r.modelo, f) or not r.modelo.deterministico():
                erros.append((imprime(f), "o modelo devolvido não satisfaz a fórmula"))
    # leis válidas
    n_leis = t_leis = 0
    for _ in range(max(20, total // 20)):
        for nome, lei in leis_validas(rng):
            n_leis += 1
            try:
                r = com_limite(20, decidir, [], lei)
            except Tempo:
                t_leis += 1
                continue
            except Exception as e:
                erros.append((f"[{nome}] {imprime(lei)}", f"exceção {type(e).__name__}: {e}"))
                continue
            if not r.valido:
                erros.append((f"[{nome}] {imprime(lei)}", "lei válida respondida como INVÁLIDA"))
            try:
                if com_limite(20, decidir, [], lei, False).valido != r.valido:
                    erros.append((f"[{nome}] {imprime(lei)}", "com poda e sem poda dão respostas diferentes"))
            except Tempo:
                pass
    # confere Modelo.avalia com a semântica escrita à parte
    n_conf = 300
    for _ in range(n_conf):
        f = gera_formula(rng, 3)
        acoes = set()
        acoes_em(f, acoes)
        m = modelo_aleatorio(rng, sorted(acoes), 5)
        if {w for w in m.mundos if m.avalia(f, w)} != sat(m, f):
            erros.append((imprime(f), "Modelo.avalia e a semântica por relações discordam"))
    print(f"leis válidas testadas: {n_leis}  estouraram o tempo: {t_leis}")
    print(f"fórmulas: {total}  satisfazíveis: {sat_n}  insatisfazíveis: {unsat_n}  "
          f"estouraram o tempo: {tempo}  ({time.time() - inicio:.1f}s)")
    print(f"conferência Modelo x relações: {n_conf} fórmulas em modelos sorteados")
    print(f"conferência com poda x sem poda: {n_poda} fórmulas")
    print(f"conferência com minimização x sem minimização: {n_min} fórmulas")
    if erros:
        print(f"\n*** {len(erros)} PROBLEMAS ***")
        for f, msg in erros[:15]:
            print(" ", f, "->", msg)
        return 1
    print("nenhum problema encontrado")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
