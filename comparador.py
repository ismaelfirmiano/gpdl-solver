import os
import sys

from pdl_sintaxe import ErroSintaxe, imprime, imprime_prog, ler_programa

# marcas de programa que terminou e de programa que travou
FIM = ("fim",)
FALHA = ("falha",)


# junta as proposições de um teste e recusa <p> e [p]
def proposicoes(f, acc):
    k = f[0]
    if k == "atom":
        acc.add(f[1])
    elif k == "not":
        proposicoes(f[1], acc)
    elif k in ("and", "or"):
        proposicoes(f[1], acc)
        proposicoes(f[2], acc)
    else:
        raise ErroSintaxe("os testes precisam ser fórmulas proposicionais (sem <p> nem [p]): " + imprime(f))


# junta as proposições dos testes de um programa
def proposicoes_prog(p, acc):
    k = p[0]
    if k == "seq":
        proposicoes_prog(p[1], acc)
        proposicoes_prog(p[2], acc)
    elif k == "if":
        proposicoes(p[1], acc)
        proposicoes_prog(p[2], acc)
        proposicoes_prog(p[3], acc)
    elif k == "while":
        proposicoes(p[1], acc)
        proposicoes_prog(p[2], acc)


# aparece quando falta o valor de uma proposição
class Falta(Exception):
    pass


# valor de um teste com a valoração dada
def avalia(f, val):
    k = f[0]
    if k == "atom":
        if f[1] not in val:
            raise Falta(f[1])
        return val[f[1]]
    if k == "not":
        return not avalia(f[1], val)
    if k == "and":
        return avalia(f[1], val) and avalia(f[2], val)
    return avalia(f[1], val) or avalia(f[2], val)


# anda o programa até a próxima ação, sem executar nada
def passo(cont, val):
    vistos = set()
    while cont:
        # voltou a uma continuação já vista sem ação: o programa trava
        if cont in vistos:
            return FALHA
        vistos.add(cont)
        p, resto = cont[0], cont[1:]
        k = p[0]
        if k == "act":
            return ("acao", p[1], resto)
        if k == "seq":
            cont = (p[1], p[2]) + resto
        elif k == "if":
            cont = (p[2] if avalia(p[1], val) else p[3],) + resto
        else:
            cont = (p[2], p) + resto if avalia(p[1], val) else resto
    return FIM


# fixa o valor da proposição p na árvore
def restringe(t, p, b):
    if t[0] != "no":
        return t
    if t[1] == p:
        return restringe(t[3 if b else 2], p, b)
    return ("no", t[1], restringe(t[2], p, b), restringe(t[3], p, b))


# proposições que aparecem nas perguntas da árvore
def proposicoes_da_arvore(t, acc):
    if t[0] == "no":
        acc.add(t[1])
        proposicoes_da_arvore(t[2], acc)
        proposicoes_da_arvore(t[3], acc)
    return acc


# tira as perguntas em que as duas respostas são iguais
def reduz(t):
    if t[0] != "no":
        return t
    a, b = reduz(t[2]), reduz(t[3])
    return a if a == b else ("no", t[1], a, b)


# deixa as perguntas da árvore sempre na mesma ordem
def canonica(t, ordem):
    if t[0] != "no":
        return t
    p = min(proposicoes_da_arvore(t, set()), key=ordem.get)
    a, b = canonica(restringe(t, p, False), ordem), canonica(restringe(t, p, True), ordem)
    return a if a == b else ("no", p, a, b)


# troca o estado de destino de cada ação pelo bloco dele
def troca_folhas(t, destino):
    if t[0] == "no":
        return ("no", t[1], troca_folhas(t[2], destino), troca_folhas(t[3], destino))
    return ("acao", t[1], destino[t[2]]) if t[0] == "acao" else t


# percorre duas árvores juntas, valoração por valoração
def pares_de_folhas(t1, t2, ordem, asg=()):
    if t1[0] != "no" and t2[0] != "no":
        yield dict(asg), t1, t2
        return
    p = min(proposicoes_da_arvore(t1, set()) | proposicoes_da_arvore(t2, set()), key=ordem.get)
    for b in (False, True):
        yield from pares_de_folhas(restringe(t1, p, b), restringe(t2, p, b), ordem, asg + ((p, b),))


# autômato mínimo de um conjunto de programas
class Automato:

    def __init__(self, programas, minimizar=True):
        programas = list(programas)
        props = set()
        for p in programas:
            proposicoes_prog(p, props)
        self.props = sorted(props)
        self.ordem = {p: i for i, p in enumerate(self.props)}

        # numera cada continuação nova que aparece
        ids, fila = {}, []

        def id_de(cont):
            if cont not in ids:
                ids[cont] = len(fila)
                fila.append(cont)
            return ids[cont]

        # monta a árvore de decisão de uma continuação
        def arvore(cont, val):
            try:
                r = passo(cont, val)
            except Falta as e:
                p = e.args[0]
                return ("no", p, arvore(cont, {**val, p: False}), arvore(cont, {**val, p: True}))
            return ("acao", r[1], id_de(r[2])) if r[0] == "acao" else r

        # descobre os estados a partir dos programas, um por um
        comeco = [id_de((p,)) for p in programas]
        bruto, i = [], 0
        while i < len(fila):
            bruto.append(canonica(arvore(fila[i], {}), self.ordem))
            i += 1
        self.antes = len(fila)

        # refina os blocos até o número de blocos parar de crescer
        if minimizar:
            bloco, nb = [0] * len(fila), 1
            while True:
                tabela = {}
                novo = [tabela.setdefault((bloco[e], reduz(troca_folhas(bruto[e], bloco))), len(tabela))
                        for e in range(len(fila))]
                if len(tabela) == nb:
                    break
                bloco, nb = novo, len(tabela)
        else:
            bloco, nb = list(range(len(fila))), len(fila)
        # guarda um estado de cada bloco
        rep = {}
        for e, b in enumerate(bloco):
            rep.setdefault(b, e)
        self.n = nb
        self.trans = [reduz(troca_folhas(bruto[rep[b]], bloco)) for b in range(nb)]
        self.inicio = {p: bloco[c] for p, c in zip(programas, comeco)}
        self.fim = {b for b in range(nb) if self.trans[b] == FIM}

    # lista os caminhos da árvore: a condição e o que acontece
    def casos(self, q):
        def rec(t, cubo):
            if t[0] != "no":
                return [(cubo, t)]
            return (rec(t[2], cubo + (("lit", t[1], False),))
                    + rec(t[3], cubo + (("lit", t[1], True),)))
        return rec(self.trans[q], ())

    # busca em largura por pares de estados até achar uma diferença
    def diferenca(self, q1, q2):
        pai = {(q1, q2): None}
        fila = [(q1, q2)]
        for (a, b) in fila:
            for asg, s1, s2 in pares_de_folhas(self.trans[a], self.trans[b], self.ordem):
                if s1[0] != s2[0] or (s1[0] == "acao" and s1[1] != s2[1]):
                    caminho, par = [], (a, b)
                    while pai[par] is not None:
                        par, vv, acao = pai[par]
                        caminho.append((vv, acao))
                    return caminho[::-1], asg, s1, s2
                if s1[0] == "acao" and (s1[2], s2[2]) not in pai:
                    pai[(s1[2], s2[2])] = ((a, b), asg, s1[1])
                    fila.append((s1[2], s2[2]))
        return None


# diz se dois programas escritos em texto são equivalentes
def equivalentes(texto1, texto2):
    p1, p2 = ler_programa(texto1), ler_programa(texto2)
    aut = Automato([p1, p2])
    return aut.inicio[p1] == aut.inicio[p2]


# valoração em texto
def texto_val(val):
    return ", ".join(f"{p}={'V' if b else 'F'}" for p, b in sorted(val.items())) or "(qualquer valor)"


# imprime o autômato a partir do estado q0
def mostra(aut, q0, titulo):
    print(f"\n--- {titulo} ({aut.n} estados no total) ---")
    vistos, fila = {q0}, [q0]
    for q in fila:
        for cubo, s in aut.casos(q):
            cond = "^".join(imprime(l) for l in cubo) or "sempre"
            if s[0] == "acao":
                print(f"  {q} --[se {cond}: executa {s[1]}]--> {s[2]}")
                if s[2] not in vistos:
                    vistos.add(s[2])
                    fila.append(s[2])
            else:
                print(f"  {q} --[se {cond}: {'termina' if s == FIM else 'trava'}]")


# lê o arquivo com dois programas e compara
def main(argv):
    nome = argv[0] if argv else input("Nome do arquivo de teste: ")
    caminho = nome if os.path.exists(nome) else os.path.join("Testes", "Comparador", nome)
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    except FileNotFoundError:
        print("Não foi possível abrir o arquivo.")
        return 2
    if len(linhas) < 2:
        print("Erro: o arquivo precisa ter pelo menos 2 programas (um por linha).")
        return 2
    try:
        p1, p2 = ler_programa(linhas[0]), ler_programa(linhas[1])
        aut = Automato([p1, p2])
        sozinho = [Automato([p]) for p in (p1, p2)]
    except ErroSintaxe as e:
        print(f"ERRO NA ENTRADA: {e}")
        return 2
    print(f"Comparando:\n1) {linhas[0]}\n2) {linhas[1]}")
    print(f"Proposições dos testes: {', '.join(aut.props) or '(nenhuma)'}")
    for i, a in enumerate(sozinho, 1):
        print(f"Programa {i}: {a.antes} estados antes de minimizar, {a.n} depois")
    mostra(aut, aut.inicio[p1], "programa 1 (autômato mínimo compartilhado)")
    mostra(aut, aut.inicio[p2], "programa 2 (autômato mínimo compartilhado)")
    # procura onde os programas diferem
    dif = aut.diferenca(aut.inicio[p1], aut.inicio[p2])
    print("\n" + "=" * 60)
    if dif is None:
        print("Os programas são equivalentes? SIM")
    else:
        print("Os programas são equivalentes? NÃO")
        caminho_d, v, s1, s2 = dif
        if caminho_d:
            print("Depois de:", " ".join(f"[{texto_val(vv)}] executa {a};" for vv, a in caminho_d))
        fala = lambda s: f"executa {s[1]}" if s[0] == "acao" else ("termina" if s == FIM else "trava")
        print(f"com {texto_val(v)}: o programa 1 {fala(s1)} e o programa 2 {fala(s2)}.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))