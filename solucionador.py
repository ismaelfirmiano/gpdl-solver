import sys

from comparador import FALHA, FIM, Automato
from pdl_sintaxe import ErroSintaxe, Modelo, ler_formula, nnf

# a busca é recursiva e pode ficar funda
sys.setrecursionlimit(20000)
INF = float("inf")


# junta os programas que não são ações simples
def programas_em(f, acc):
    if f[0] in ("and", "or"):
        programas_em(f[1], acc)
        programas_em(f[2], acc)
    elif f[0] in ("dia", "box"):
        if f[1][0] != "act":
            acc.add(f[1])
        programas_em(f[2], acc)


# um autômato só para todos os programas; as fórmulas passam a usar os estados
def reduzir(formulas, minimizar=True):
    progs = set()
    for f in formulas:
        programas_em(f, progs)
    aut = Automato(sorted(progs, key=repr), minimizar)

    def troca(f):
        if f[0] in ("and", "or"):
            return (f[0], troca(f[1]), troca(f[2]))
        if f[0] in ("dia", "box"):
            p = f[1] if f[1][0] == "act" else ("est", aut.inicio[f[1]])
            return (f[0], p, troca(f[2]))
        return f
    return aut, [troca(f) for f in formulas]


# um jeito de completar um mundo: letras, <a>, [a] e eventualidades
class Tipo:
    __slots__ = ("lits", "dias", "caixas", "evs", "pend")

    def __init__(self, lits, dias, caixas, evs):
        self.lits = lits
        self.dias = dias
        self.caixas = caixas
        self.evs = evs
        self.pend = {E: (a, f) for (E, a, f) in evs}

    # identifica o tipo, para usar em conjuntos
    def chave(self):
        return (self.lits, self.dias, self.caixas, self.evs)


# a busca do tableau
class Busca:
    def __init__(self, aut):
        self.aut = aut
        # mundos do ramo que está sendo explorado
        self.caminho = []
        self.indice = {}
        self.n = 0
        # memória para não repetir trabalho
        self.tipos_de = {}
        self.falhos = set()
        self.certos = {}
        self.vivos = None
        self.nos_do_grafo = 0

    # fórmula que sobra depois de uma ação; se o programa acabou, só g
    def passo_f(self, kind, q, g):
        return g if q in self.aut.fim else (kind, ("est", q), g)

    # aplica as regras que não criam mundo e devolve todos os tipos possíveis
    def tipos(self, req):
        if req in self.tipos_de:
            return self.tipos_de[req]
        saida = {}

        # alfa tem as fórmulas sem ramo; beta tem as que dividem o ramo
        def sat(lits, dias, caixas, evs, alfa, beta, vistos):
            while alfa:
                f, alfa = alfa[-1], alfa[:-1]
                k = f[0]
                # P e ~P no mesmo mundo fecham o ramo
                if k == "lit":
                    if ("lit", f[1], not f[2]) in lits:
                        return
                    lits = lits | {f}
                # o e coloca as duas partes no mesmo mundo
                elif k == "and":
                    alfa += (f[2], f[1])
                # <a> e [a] guardam a fórmula para quando o mundo filho for criado
                elif k != "or" and f[1][0] == "act":
                    if k == "dia":
                        dias = dias | {(f[1][1], f[2])}
                    else:
                        caixas = caixas | {(f[1][1], f[2])}
                else:
                    beta += (f,)
            # sem mais divisões, o tipo está pronto
            if not beta:
                t = Tipo(lits, dias, caixas, evs)
                saida[t.chave()] = t
                return
            f, beta = beta[-1], beta[:-1]
            if f in vistos:
                return sat(lits, dias, caixas, evs, (), beta, vistos)
            vistos = vistos | {f}
            # o ou divide o ramo em dois
            if f[0] == "or":
                if f[1] in lits or f[2] in lits:
                    return sat(lits, dias, caixas, evs, (), beta, vistos)
                for lado in (f[1], f[2]):
                    sat(lits, dias, caixas, evs, (lado,), beta, vistos)
                return
            # <q>g ou [q]g com q estado: escolhe um caso do autômato
            kind, q, g = f[0], f[1][1], f[2]
            for cubo, s in self.aut.casos(q):
                nl = lits
                # o caso contradiz as letras do mundo
                if any(("lit", l[1], not l[2]) in nl for l in cubo):
                    continue
                nl = nl | set(cubo)
                if s == FIM:
                    sat(nl, dias, caixas, evs, (g,), beta, vistos)
                elif s == FALHA:
                    if kind == "box":
                        sat(nl, dias, caixas, evs, (), beta, vistos)
                else:
                    psi = self.passo_f(kind, s[2], g)
                    if kind == "dia":
                        ne = evs | {(f, s[1], psi)} if psi != g else evs
                        sat(nl, dias | {(s[1], psi)}, caixas, ne, (), beta, vistos)
                    else:
                        sat(nl, dias, caixas | {(s[1], psi)}, evs, (), beta, vistos)

        v = frozenset()
        sat(v, v, v, v, tuple(sorted(req, key=repr)), (), v)
        self.tipos_de[req] = list(saida.values())
        return self.tipos_de[req]

    # um mundo novo por ação com <ação>, com todas as fórmulas dessa ação
    def filhos(self, tipo):
        return [(a, frozenset({g for (b, g) in tipo.dias if b == a} |
                              {g for (b, g) in tipo.caixas if b == a}))
                for a in sorted({a for (a, _) in tipo.dias})]

    # monta o grafo dos mundos possíveis e tira os tipos que não servem
    def podar(self, raiz):
        nos, fila = {raiz: self.tipos(raiz)}, [raiz]
        for req in fila:
            for t in nos[req]:
                for (_, filho) in self.filhos(t):
                    if filho not in nos:
                        nos[filho] = self.tipos(filho)
                        fila.append(filho)
        self.nos_do_grafo = len(nos)
        tipo = {t.chave(): t for ts in nos.values() for t in ts}
        filho_de = {k: dict(self.filhos(t)) for k, t in tipo.items()}
        chaves = {req: [t.chave() for t in ts] for req, ts in nos.items()}
        vivos = set(tipo)

        # um mundo está vivo se algum tipo dele ainda serve
        def viva(req):
            return any(k in vivos for k in chaves[req])

        while True:
            # vê quais eventualidades conseguem ser cumpridas
            cumpridas, cresceu = set(), True
            while cresceu:
                cresceu = False
                for k in vivos:
                    for E, (a, psi) in tipo[k].pend.items():
                        if (k, E) not in cumpridas and any(
                                k2 in vivos and (psi not in tipo[k2].pend or (k2, psi) in cumpridas)
                                for k2 in chaves[filho_de[k][a]]):
                            cumpridas.add((k, E))
                            cresceu = True
            # morre o tipo com filho sem tipo vivo ou com eventualidade sem cumprir
            mortos = {k for k in vivos
                      if not all(viva(r) for r in filho_de[k].values())
                      or any((k, E) not in cumpridas for E in tipo[k].pend)}
            if not mortos:
                break
            vivos -= mortos
        self.vivos = vivos
        return viva(raiz)

    # confere se alguma eventualidade dá a volta no ciclo sem ser cumprida
    def laco_ruim(self, i, acao):
        ciclo = self.caminho[i:]
        acoes = [m["acao"] for m in ciclo[:-1]] + [acao]
        passos = [{E: (a, psi) for (E, a, psi) in m["tipo"].evs} for m in ciclo]
        for E in passos[0]:
            j, atual, vistos = 0, E, set()
            while (j, atual) not in vistos:
                vistos.add((j, atual))
                p = passos[j].get(atual)
                if p is None or p[0] != acoes[j]:
                    break
                atual, j = p[1], (j + 1) % len(ciclo)
            else:
                return True
        return False

    # procura um modelo para um mundo que precisa satisfazer req
    def explorar(self, req):
        # respostas que já se conhecem
        if req in self.falhos:
            return None, INF
        if req in self.certos:
            return self.certos[req], INF
        self.n += 1
        meu_id, minha_pos = self.n, len(self.caminho)
        dep_falha = INF
        for tipo in self.tipos(req):
            if self.vivos is not None and tipo.chave() not in self.vivos:
                continue
            entrada = {"req": req, "tipo": tipo, "acao": None, "id": meu_id}
            self.caminho.append(entrada)
            self.indice[req] = minha_pos
            ok, dep_ok, dep_fal, arestas, mundos = True, INF, INF, [], {}
            for (a, req_filho) in self.filhos(tipo):
                entrada["acao"] = a
                i = self.indice.get(req_filho)
                # voltou a um mundo do caminho: forma um ciclo
                if i is not None:
                    if self.laco_ruim(i, a):
                        ok, dep_fal = False, i
                        break
                    dep_ok = min(dep_ok, i)
                    arestas.append((a, self.caminho[i]["id"]))
                    continue
                res, d = self.explorar(req_filho)
                if res is None:
                    ok, dep_fal = False, d
                    break
                dep_ok = min(dep_ok, d)
                arestas.append((a, res[0]))
                mundos.update(res[1])
            self.caminho.pop()
            del self.indice[req]
            if ok:
                mundos[meu_id] = {"atomos": {f[1] for f in tipo.lits if f[2]}, "arestas": arestas}
                resultado = (meu_id, mundos)
                if dep_ok >= minha_pos:
                    self.certos[req] = resultado
                return resultado, dep_ok
            dep_falha = min(dep_falha, dep_fal)
        if dep_falha >= minha_pos:
            self.falhos.add(req)
        return None, dep_falha


# resposta do solucionador
class Resultado:

    def __init__(self, valido, modelo, aut, mundos_criados):
        self.valido = valido
        self.modelo = modelo
        self.aut = aut
        self.mundos_criados = mundos_criados


# o argumento é válido se as premissas e a conclusão negada não têm modelo
def decidir(premissas, conclusao, podar=True, minimizar=True):
    ler = lambda f: ler_formula(f) if isinstance(f, str) else f
    prem = [ler(p) for p in premissas]
    concl = ler(conclusao)
    aut, formulas = reduzir([nnf(p) for p in prem] + [nnf(concl, True)], minimizar)
    busca = Busca(aut)
    raiz = frozenset(formulas)
    # a poda já mostrou que não há modelo
    if podar and not busca.podar(raiz):
        return Resultado(True, None, aut, busca.n)
    res, _ = busca.explorar(raiz)
    if res is None:
        return Resultado(True, None, aut, busca.n)

    raiz, mundos = res
    # numera os mundos do modelo a partir do 1
    nomes, fila = {raiz: 1}, [raiz]
    for u in fila:
        for (_, v) in mundos[u]["arestas"]:
            if v not in nomes:
                nomes[v] = len(nomes) + 1
                fila.append(v)
    val = {nomes[u]: set(mundos[u]["atomos"]) for u in nomes}
    rel = {}
    for u in nomes:
        for (a, v) in mundos[u]["arestas"]:
            rel.setdefault(a, set()).add((nomes[u], nomes[v]))
    modelo = Modelo(sorted(val), val, rel)
    # confere o contra-exemplo antes de devolver
    if not (all(modelo.avalia(p, 1) for p in prem) and not modelo.avalia(concl, 1)
            and modelo.deterministico()):
        raise RuntimeError("erro interno: o contra-exemplo encontrado não passou na conferência")
    return Resultado(False, modelo, aut, busca.n)


# imprime os mundos e as relações do contra-exemplo
def mostra_contra_exemplo(m):
    print("\nContra-exemplo (conferido):")
    print("Mundo | Proposições verdadeiras (as que não aparecem são falsas)")
    for w in m.mundos:
        print(f"  {w}   | {', '.join(sorted(m.val[w])) or '(nenhuma)'}")
    setas = [f"{u} --{a}--> {v}" for a in sorted(m.rel) for (u, v) in sorted(m.rel[a])]
    print("Relações:", "; ".join(setas) or "(nenhuma)")
    print("As premissas são verdadeiras e a conclusão é falsa no mundo 1.")


# lê as premissas e a conclusão do arquivo ou do teclado
def ler_entrada(args):
    if args:
        with open(args[0], encoding="utf-8") as f:
            linhas = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
        if not linhas:
            raise ErroSintaxe("o arquivo está vazio")
        return linhas[:-1], linhas[-1]
    n = int(input("Quantidade de premissas: "))
    return [input(f"Premissa {i + 1}: ") for i in range(n)], input("Conclusão: ")


# linha de comando do solucionador
def main(argv):
    minimizar = "--sem-minimizar" not in argv
    argv = [a for a in argv if a != "--sem-minimizar"]
    try:
        prem, concl = ler_entrada(argv)
        print("\n--- PROCESSANDO ---")
        r = decidir(prem, concl, minimizar=minimizar)
    except ErroSintaxe as e:
        print(f"\nERRO NA ENTRADA: {e}")
        return 2
    except FileNotFoundError:
        print("\nNão foi possível abrir o arquivo.")
        return 2
    print(f"Programas reduzidos: {r.aut.antes} estados antes de minimizar, {r.aut.n} depois"
          f"{'' if minimizar else ' (minimização desligada)'}. "
          f"Mundos criados: {r.mundos_criados}.")
    if r.valido:
        print("\n>>> ARGUMENTO VÁLIDO (todos os ramos foram fechados).")
    else:
        print("\n>>> ARGUMENTO INVÁLIDO.")
        mostra_contra_exemplo(r.modelo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
