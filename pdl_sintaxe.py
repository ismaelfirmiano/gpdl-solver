import re


# erro de leitura da fórmula ou do programa
class ErroSintaxe(Exception):
    pass


# reconhece símbolos, proposições (maiúsculas) e ações (minúsculas)
_TOKEN = re.compile(r"\s*(?:([<>()\[\]~¬^∧∨→;?:*])|([A-Z][A-Z0-9_]*)|([a-z][a-z0-9_]*))")
# troca os símbolos bonitos pelos que o programa usa
_NORMAL = {"¬": "~", "∧": "^", "∨": "v", "→": ">"}


# quebra o texto em uma lista de símbolos
def tokenizar(texto):
    tokens, pos = [], 0
    while True:
        while pos < len(texto) and texto[pos].isspace():
            pos += 1
        if pos >= len(texto):
            return tokens
        m = _TOKEN.match(texto, pos)
        if not m:
            raise ErroSintaxe(f"caractere inesperado '{texto[pos]}' na posição {pos + 1}")
        simbolo, atomo, acao = m.groups()
        if simbolo:
            simbolo = _NORMAL.get(simbolo, simbolo)
            tokens.append((simbolo, simbolo, m.start(1)))
        elif atomo:
            tokens.append(("ATOM", atomo, m.start(2)))
        else:
            tokens.append(("v" if acao == "v" else "ACT", acao, m.start(3)))
        pos = m.end()


# lê o texto e monta a árvore, de cima para baixo
class _Leitor:
    def __init__(self, texto):
        self.t = tokenizar(texto)
        self.i = 0

    # tipo do símbolo atual (ou do k-ésimo à frente)
    def tipo(self, k=0):
        return self.t[self.i + k][0] if self.i + k < len(self.t) else None

    # levanta o erro dizendo a posição no texto
    def erro(self, msg):
        if self.i < len(self.t):
            raise ErroSintaxe(f"{msg} (posição {self.t[self.i][2] + 1}, perto de '{self.t[self.i][1]}')")
        raise ErroSintaxe(f"{msg} (fim do texto)")

    # exige um símbolo e anda para o próximo
    def come(self, tipo, msg):
        if self.tipo() != tipo:
            self.erro(msg)
        self.i += 1

    # confere que o texto acabou
    def fim(self):
        if self.i != len(self.t):
            self.erro("sobrou texto no final")

    # implicação, a de menor prioridade
    def imp(self):
        esq = self.ou()
        if self.tipo() == ">":
            self.i += 1
            return ("or", ("not", esq), self.imp())
        return esq

    # disjunção
    def ou(self):
        f = self.e()
        while self.tipo() == "v":
            self.i += 1
            f = ("or", f, self.e())
        return f

    # conjunção
    def e(self):
        f = self.un()
        while self.tipo() == "^":
            self.i += 1
            f = ("and", f, self.un())
        return f

    # negação, possibilidade, necessidade, proposição ou parênteses
    def un(self):
        t = self.tipo()
        if t == "~":
            self.i += 1
            return ("not", self.un())
        if t in ("<", "["):
            self.i += 1
            p = self.prog()
            self.come(">" if t == "<" else "]", "faltou fechar o programa")
            return ("dia" if t == "<" else "box", p, self.un())
        if t == "ATOM":
            self.i += 1
            return ("atom", self.t[self.i - 1][1])
        if t == "(":
            self.i += 1
            f = self.imp()
            self.come(")", "faltou ')'")
            return f
        self.erro("era esperada uma fórmula")

    # programa: unidades ligadas por ;
    def prog(self):
        p = self.unidade()
        while self.tipo() == ";":
            self.i += 1
            p = ("seq", p, self.unidade())
        return p

    # vê o que vem depois do parêntese que fecha, para saber se é if ou while
    def depois_do_parentese(self):
        nivel = 0
        for j in range(self.i, len(self.t)):
            nivel += {"(": 1, ")": -1}.get(self.t[j][0], 0)
            if nivel == 0:
                return self.t[j + 1][0] if j + 1 < len(self.t) else None
        self.erro("faltou ')'")

    # ação, programa entre parênteses, if ou while
    def unidade(self):
        t = self.tipo()
        if t == "ACT":
            self.i += 1
            return ("act", self.t[self.i - 1][1])
        if t == "*":
            self.erro("a estrela de Kleene não existe na PDL determinística; use (B)*(p)")
        if t != "(":
            self.erro("era esperado um programa")
        seguinte = self.depois_do_parentese()
        if seguinte not in ("?", "*"):
            self.i += 1
            p = self.prog()
            self.come(")", "faltou ')'")
            return p
        self.i += 1
        B = self.imp()
        self.come(")", "faltou ')'")
        if self.tipo() == "*":
            self.i += 1
            return ("while", B, self.unidade())
        self.i += 1
        if self.tipo() not in ("ACT", "("):
            self.erro("depois de (B)? era esperado o programa do 'então': (B)?(p):(q)")
        entao = self.unidade()
        self.come(":", "faltou ':' no condicional (B)?(p):(q)")
        return ("if", B, entao, self.unidade())


# transforma o texto em fórmula
def ler_formula(texto):
    l = _Leitor(texto)
    if not l.t:
        raise ErroSintaxe("fórmula vazia")
    f = l.imp()
    l.fim()
    return f


# transforma o texto em programa
def ler_programa(texto):
    l = _Leitor(texto)
    if not l.t:
        raise ErroSintaxe("programa vazio")
    p = l.prog()
    l.fim()
    return p


# fórmula em texto
def imprime(f):
    k = f[0]
    if k == "atom":
        return f[1]
    if k == "lit":
        return f[1] if f[2] else "~" + f[1]
    if k == "not":
        return "~" + imprime(f[1])
    if k in ("and", "or"):
        return "(" + imprime(f[1]) + ("^" if k == "and" else "v") + imprime(f[2]) + ")"
    return ("<%s>" if k == "dia" else "[%s]") % imprime_prog(f[1]) + imprime(f[2])


# programa em texto
def imprime_prog(p):
    k = p[0]
    if k == "act":
        return p[1]
    if k == "seq":
        a, b = imprime_prog(p[1]), imprime_prog(p[2])
        return (f"({a})" if p[1][0] == "seq" else a) + ";" + (f"({b})" if p[2][0] == "seq" else b)
    if k == "if":
        return "(" + imprime(p[1]) + ")?(" + imprime_prog(p[2]) + "):(" + imprime_prog(p[3]) + ")"
    return "(" + imprime(p[1]) + ")*(" + imprime_prog(p[2]) + ")"


# forma normal negada: a negação só fica na frente das proposições
def nnf(f, neg=False):
    k = f[0]
    if k == "atom":
        return ("lit", f[1], not neg)
    if k == "not":
        return nnf(f[1], not neg)
    if k in ("and", "or"):
        if neg:
            k = "or" if k == "and" else "and"
        return (k, nnf(f[1], neg), nnf(f[2], neg))
    if neg:
        k = "box" if k == "dia" else "dia"
    return (k, f[1], nnf(f[2], neg))


# modelo com mundos, proposições verdadeiras e a relação de cada ação
class Modelo:
    def __init__(self, mundos, val, rel):
        self.mundos = list(mundos)
        self.val = val
        self.rel = rel

    # mundos alcançados pela ação a a partir de w
    def depois_de_acao(self, a, w):
        return {v for (u, v) in self.rel.get(a, ()) if u == w}

    # mundos alcançados pelo programa p a partir de w
    def depois_de(self, p, w):
        k = p[0]
        if k == "act":
            return self.depois_de_acao(p[1], w)
        # executa o primeiro programa e depois o segundo
        if k == "seq":
            return {v for t in self.depois_de(p[1], w) for v in self.depois_de(p[2], t)}
        # o teste decide qual ramo executa
        if k == "if":
            return self.depois_de(p[2] if self.avalia(p[1], w) else p[3], w)
        # while: repete o corpo enquanto o teste for verdadeiro
        vistos, pilha = {w}, [w]
        while pilha:
            s = pilha.pop()
            if self.avalia(p[1], s):
                for t in self.depois_de(p[2], s):
                    if t not in vistos:
                        vistos.add(t)
                        pilha.append(t)
        return {s for s in vistos if not self.avalia(p[1], s)}

    # diz se a fórmula vale no mundo w
    def avalia(self, f, w):
        k = f[0]
        if k == "atom":
            return f[1] in self.val[w]
        if k == "lit":
            return (f[1] in self.val[w]) == f[2]
        if k == "not":
            return not self.avalia(f[1], w)
        if k == "and":
            return self.avalia(f[1], w) and self.avalia(f[2], w)
        if k == "or":
            return self.avalia(f[1], w) or self.avalia(f[2], w)
        alvo = self.depois_de(f[1], w)
        if k == "dia":
            return any(self.avalia(f[2], t) for t in alvo)
        return all(self.avalia(f[2], t) for t in alvo)

    # confere que cada ação tem no máximo um sucessor por mundo
    def deterministico(self):
        return all(len(self.depois_de_acao(a, u)) <= 1
                   for a, pares in self.rel.items() for (u, _) in pares)
