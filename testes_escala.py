import signal
import sys
import time

from comparador import Automato
from solucionador import decidir

# letra usada para comparar programas pelo solucionador
X = ("atom", "X")


# estouro do tempo limite
class Tempo(Exception):
    pass


def _alarme(sig, frame):
    raise Tempo()


# teste Bi, ou com dupla negação
def guarda(i, dupla):
    g = ("atom", f"B{i}")
    return ("not", ("not", g)) if dupla else g


# n laços um depois do outro
def lacos_em_sequencia(n, dupla=False):
    p = None
    for i in range(n):
        w = ("while", guarda(i, dupla), ("act", f"a{i}"))
        p = w if p is None else ("seq", p, w)
    return p


# n laços um dentro do outro
def lacos_aninhados(n, dupla=False):
    p = ("act", "a")
    for i in range(n):
        p = ("while", guarda(i, dupla), ("seq", ("act", f"c{i}"), p))
    return p


# n ifs um dentro do outro
def condicionais_aninhados(n, dupla=False):
    p = ("act", "z")
    for i in range(n):
        p = ("if", guarda(i, dupla), ("seq", ("act", f"x{i}"), p), ("seq", ("act", f"y{i}"), ("act", "z")))
    return p


# tempo para provar que p e q são equivalentes
def mede(p, q, podar, limite=20, minimizar=True):
    signal.alarm(limite)
    inicio = time.time()
    try:
        for a, b in ((p, q), (q, p)):
            if not decidir([], ("or", ("not", ("dia", a, X)), ("dia", b, X)), podar, minimizar).valido:
                return "ERRO: não equivalentes"
        return f"{time.time() - inicio:.3f}s"
    except Tempo:
        return f">{limite}s"
    finally:
        signal.alarm(0)


# mede cada família com e sem poda e sem minimizar
def main():
    signal.signal(signal.SIGALRM, _alarme)
    familias = [("laços em sequência", lacos_em_sequencia, (8, 16, 32, 64)),
                ("laços aninhados", lacos_aninhados, (8, 12, 16, 24, 32)),
                ("condicionais aninhados", condicionais_aninhados, (16, 64, 128))]
    print(f"{'família':24s} {'n':>4s} {'estados':>9s} {'com poda':>10s} {'sem poda':>10s} {'sem minim.':>11s}")
    for nome, f, ns in familias:
        for n in ns:
            # q é o mesmo programa com dupla negação nos testes
            p, q = f(n), f(n, True)
            a = Automato([p])
            print(f"{nome:24s} {n:4d} {a.antes:4d}->{a.n:<4d} {mede(p, q, True):>10s} {mede(p, q, False):>10s} "
                  f"{mede(p, q, True, 20, False):>11s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
