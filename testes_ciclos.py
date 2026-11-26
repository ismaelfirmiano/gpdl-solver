import random
import signal
import sys

import testes_automaticos as T
from solucionador import Busca, decidir, nnf, reduzir
from pdl_sintaxe import imprime

sys.setrecursionlimit(20000)


# estouro do tempo limite
class Tempo(Exception):
    pass


def _alarme(sig, frame):
    raise Tempo


# sorteia um laço
def gera_laco(rng):
    return ("while", T.gera_guarda(rng), T.gera_prog(rng, 1))


# sorteia <p>f ou [p]f, quase sempre com laço
def gera_exigencia(rng):
    p = gera_laco(rng) if rng.random() < 0.7 else T.gera_prog(rng, 2)
    f = T.gera_formula(rng, 1)
    return (("dia" if rng.random() < 0.6 else "box"), p, f)


# junta algumas exigências em uma fórmula
def gera(rng):
    f = gera_exigencia(rng)
    for _ in range(rng.randint(1, 4)):
        g = gera_exigencia(rng) if rng.random() < 0.7 else T.gera_formula(rng, 2)
        f = ("and", f, ("not", g) if rng.random() < 0.3 else g)
    return f


# compara a busca com poda, sem poda e a resposta final
def main(argv):
    n = int(argv[0]) if argv else 1000
    rng = random.Random(int(argv[1]) if len(argv) > 1 else 1)
    signal.signal(signal.SIGALRM, _alarme)
    feitos = divergencias = insat = com_modelo = 0
    for _ in range(n):
        f = gera(rng)
        try:
            signal.alarm(10)
            aut, formulas = reduzir([nnf(f)])
            raiz = frozenset(formulas)
            com_poda = Busca(aut)
            viva = com_poda.podar(raiz)
            achou, _ = com_poda.explorar(raiz)
            sem_poda, _ = Busca(aut).explorar(raiz)
            r = decidir([f], ("atom", "ZZ"))
            signal.alarm(0)
        except (Tempo, RecursionError):
            signal.alarm(0)
            continue
        feitos += 1
        # as três respostas precisam ser iguais
        if not (viva == (achou is not None) == (sem_poda is not None)):
            divergencias += 1
            print("DIVERGÊNCIA:", imprime(f))
        # insatisfazível: nenhum modelo pequeno pode satisfazer a fórmula
        if r.valido:
            insat += 1
            if T.acha_modelo_exaustivo(f, ["a", "b"], 2) is not None:
                com_modelo += 1
                print("INSATISFAZÍVEL COM MODELO:", imprime(f))
    print(f"fórmulas: {feitos}; divergências entre poda e buscas: {divergencias}; "
          f"insatisfazíveis: {insat}; dessas, com modelo pequeno: {com_modelo}")
    return 1 if divergencias or com_modelo else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
