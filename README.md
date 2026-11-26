# Solucionador de PDL determinística

Programa em Python que decide se uma conclusão segue de premissas na lógica dinâmica
proposicional (PDL) determinística, pelo método dos tableaux. Os programas das fórmulas
(`a`, `p;q`, `if`, `while`) são primeiro transformados em um autômato mínimo, e esse
mesmo autômato serve para comparar se dois programas são equivalentes.

O projeto tem dois programas que podem ser usados separadamente:

- **solucionador** (`solucionador.py`): diz se um argumento é válido e, se não for, mostra um contra-exemplo;
- **comparador** (`comparador.py`): diz se dois programas são equivalentes e, se não forem, mostra onde eles diferem.

Só usa a biblioteca padrão do Python 3 (testado no 3.10).

## Sumário

1. [Arquivos](#1-arquivos)
2. [Sintaxe](#2-sintaxe)
3. [Como usar o solucionador](#3-como-usar-o-solucionador)
4. [Como usar o comparador](#4-como-usar-o-comparador)
5. [Testes](#5-testes)
6. [Estrutura do código](#6-estrutura-do-código)
7. [Estruturas de dados](#7-estruturas-de-dados)
8. [Passo a passo: minimização do autômato](#8-passo-a-passo-minimização-do-autômato)
9. [Passo a passo: o solucionador trabalhando sobre o autômato](#9-passo-a-passo-o-solucionador-trabalhando-sobre-o-autômato)
10. [Limitações](#10-limitações)

## 1. Arquivos

| Arquivo | Para que serve |
|---|---|
| `pdl_sintaxe.py` | leitura e impressão de fórmulas e programas, forma normal negada e a classe `Modelo` (que confere contra-exemplos) |
| `comparador.py` | transforma programas em um autômato mínimo compartilhado; dois programas são equivalentes se começam no mesmo estado; também funciona sozinho na linha de comando |
| `solucionador.py` | reduz os programas com o comparador e roda o tableau; devolve "válido" ou um contra-exemplo conferido |
| `testes_automaticos.py` | testes aleatórios do solucionador |
| `testes_comparador.py` | testes aleatórios do comparador (e do comparador contra o solucionador) |
| `testes_ciclos.py` | testes aleatórios de fórmulas com laços, para a poda e a busca |
| `testes_escala.py` | mede o tempo em famílias de programas que crescem |
| `testes_arquivos.py` | roda todos os arquivos de `Testes/` e confere o resultado esperado (dado pelo nome do arquivo) |
| `Testes/Solucionador/` | 20 arquivos de entrada do solucionador, de 0 a 6 premissas |
| `Testes/Comparador/` | 20 arquivos de entrada do comparador, com dois programas cada |

## 2. Sintaxe

- proposições: letras maiúsculas, que podem ter números e `_` (`P`, `Q1`, `FALSO`);
- ações atômicas: letras minúsculas (`a`, `b`, `acao1`). A letra `v` sozinha é o "ou" e não pode ser nome de ação;
- fórmulas: `~P` negação, `P^Q` conjunção, `PvQ` disjunção (o `v` é minúsculo), `P>Q` implicação. Também são aceitos `¬ ∧ ∨ →`;
- `<p>P` possibilidade e `[p]P` necessidade, em que `p` é um programa;
- programas:
  - `a` ação atômica;
  - `p;q` sequência;
  - `(B)?(p):(q)` se B então p senão q;
  - `(B)*(p)` enquanto B faça p;
  - parênteses agrupam programas, como em `(a;b);c`;
- o teste `B` dos programas precisa ser uma fórmula proposicional (sem `<p>` nem `[p]`);
- precedência, da mais forte para a mais fraca: `~`, `^`, `v`, `>`. A implicação associa à direita.

Exemplos: `<a>(P^<c>Q)`, `[(B)*(a)]P`, `<(B)?(a;c):(b)>P`, `B>[a;b]Q`.

Não existe união nem estrela de Kleene. Escrever `a*` dá um erro explicando isso.

## 3. Como usar o solucionador

Um argumento é **válido** se, em todo modelo em que as premissas são verdadeiras, a conclusão também é verdadeira. O programa procura um modelo com as premissas verdadeiras e a conclusão falsa. Se não existe, o argumento é válido. Se existe, ele é mostrado como contra-exemplo.

### Perguntando no terminal

```
python3 solucionador.py
```

Ele pergunta a quantidade de premissas, cada premissa e a conclusão.

### Usando um arquivo

```
python3 solucionador.py Testes/Solucionador/01_valido.in
```

O arquivo tem uma premissa por linha, e **a última linha é a conclusão**. Linhas em branco e linhas que começam com `#` são ignoradas.

Exemplo (`Testes/Solucionador/01_valido.in`):

```
<(B)*(a)>P
<(B)*(a)>(~B ^ P)
```

Saída:

```
--- PROCESSANDO ---
Programas reduzidos: 1 estados antes de minimizar, 1 depois. Mundos criados: 0.

>>> ARGUMENTO VÁLIDO (todos os ramos foram fechados).
```

### Um contra-exemplo

Arquivo com `<a>P`, `<b>Q` e a conclusão `P`:

```
--- PROCESSANDO ---
Programas reduzidos: 0 estados antes de minimizar, 0 depois. Mundos criados: 3.

>>> ARGUMENTO INVÁLIDO.

Contra-exemplo (conferido):
Mundo | Proposições verdadeiras (as que não aparecem são falsas)
  1   | (nenhuma)
  2   | P
  3   | Q
Relações: 1 --a--> 2; 1 --b--> 3
As premissas são verdadeiras e a conclusão é falsa no mundo 1.
```

O contra-exemplo é conferido por `Modelo` (premissas verdadeiras e conclusão falsa no mundo 1, e cada ação com no máximo um sucessor por mundo) antes de ser mostrado.

### Descobrir se uma fórmula é satisfazível

O solucionador só responde "válido" ou "inválido". Para saber se uma fórmula `f` tem modelo, use `f` como premissa e uma proposição que não aparece em `f` (por exemplo `FALSO`) como conclusão:

```
<a>P
<a>~P
FALSO
```

- resposta **válido**: `f` não tem modelo (é insatisfazível). Aqui isso acontece porque cada ação leva a no máximo um mundo, então ⟨a⟩P e ⟨a⟩¬P não valem juntas;
- resposta **inválido**: `f` tem modelo, e o contra-exemplo mostrado é um modelo de `f`.

### Para medir sem a minimização

```
python3 solucionador.py --sem-minimizar arquivo.in
```

A resposta é a mesma, e só mudam o número de estados e o tempo.

### Dentro de outro programa Python

```python
from solucionador import decidir

r = decidir(["<a>P", "[a]Q"], "<a>(P^Q)")      # premissas (lista) e conclusão
print(r.valido)             # True ou False
print(r.mundos_criados)     # quantos mundos a busca visitou
print(r.aut.antes, r.aut.n) # estados do autômato antes e depois de minimizar
r.modelo                    # contra-exemplo (um Modelo) se r.valido for False

decidir(prem, concl, podar=False)       # desliga a poda
decidir(prem, concl, minimizar=False)   # desliga a minimização
```

## 4. Como usar o comparador

O comparador diz se dois programas fazem o mesmo: para toda valoração das proposições dos testes, eles executam as mesmas ações, na mesma ordem, e terminam (ou travam) do mesmo jeito.

```
python3 comparador.py 01_equivalentes.in
```

O arquivo tem **um programa por linha** (só as duas primeiras linhas são usadas). Se o nome não existir na pasta atual, ele procura em `Testes/Comparador/`.

`Testes/Comparador/01_equivalentes.in`:

```
(B)?(a;(C)?(c):(c)):(b;c)
(B)?(a;c):(b;c)
```

Saída:

```
Comparando:
1) (B)?(a;(C)?(c):(c)):(b;c)
2) (B)?(a;c):(b;c)
Proposições dos testes: B, C
Programa 1: 4 estados antes de minimizar, 3 depois
Programa 2: 3 estados antes de minimizar, 3 depois

--- programa 1 (autômato mínimo compartilhado) (3 estados no total) ---
  0 --[se ~B: executa b]--> 1
  0 --[se B: executa a]--> 1
  1 --[se sempre: executa c]--> 2
  2 --[se sempre: termina]
...
============================================================
Os programas são equivalentes? SIM
============================================================
```

Cada linha `q --[se condição: executa a]--> r` quer dizer: no estado `q`, se a condição vale, o programa executa `a` e vai para o estado `r`. `termina` quer dizer que o programa acabou e `trava` quer dizer que ele não consegue continuar (por exemplo, um laço que não executa nenhuma ação).

Quando os programas são diferentes, o comparador mostra uma valoração e o ponto em que um executa uma ação e o outro não:

`Testes/Comparador/17_diferentes.in` (`(B)*(a)` contra `a`):

```
Os programas são equivalentes? NÃO
com B=F: o programa 1 termina e o programa 2 executa a.
```

Se os programas já tinham executado alguma ação igual antes de diferir, a saída começa com `Depois de: [B=V] executa a; ...` e mostra o caminho percorrido.

Os arquivos de `Testes/Comparador/` têm o resultado esperado no nome (`_equivalentes` ou `_diferentes`):

| Arquivo | Programa 1 | Programa 2 | Resultado |
|---|---|---|---|
| `01_equivalentes.in` | `(B)?(a;(C)?(c):(c)):(b;c)` | `(B)?(a;c):(b;c)` | equivalentes |
| `02_equivalentes.in` | `(B)*(a);(B)*(a)` | `(B)*(a)` | equivalentes |
| `03_equivalentes.in` | `(B)?(a;(C)?(c):(c)):(b;c)` | `(~B)?(b;c):(a;c)` | equivalentes |
| `04_equivalentes.in` | `(B)?((B)?(a):(b)):(c)` | `(B)?(a):(c)` | equivalentes |
| `05_diferentes.in` | `(B)*((C)*(a))` | `(B)*(a)` | diferentes |
| `06_diferentes.in` | `(B)?(a):(b)` | `(C)?(a):(b)` | diferentes |
| `07_diferentes.in` | `(B)?(a;(C)?(c):(c)):(b;c)` | `(B)?(a;c):(c;c)` | diferentes |
| `08_diferentes.in` | `(B)*(a);(B)*(a)` | `(B)*(a;a)` | diferentes |
| `09_diferentes.in` | `(B)*(a)` | `a` | diferentes |
| `10_equivalentes.in` | `(a;b);c` | `a;(b;c)` | equivalentes |
| `11_equivalentes.in` | `(B)?(a):(a)` | `a` | equivalentes |
| `12_equivalentes.in` | `(B)?(a):(b)` | `(~B)?(b):(a)` | equivalentes |
| `13_equivalentes.in` | `(B^C)?(a):(b)` | `(B)?((C)?(a):(b)):(b)` | equivalentes |
| `14_equivalentes.in` | `(BvC)?(a):(b)` | `(B)?(a):((C)?(a):(b))` | equivalentes |
| `15_equivalentes.in` | `(B)*((B)?(a):(b))` | `(B)*(a)` | equivalentes |
| `16_diferentes.in` | `a;b` | `b;a` | diferentes |
| `17_diferentes.in` | `a;b` | `a` | diferentes |
| `18_diferentes.in` | `(B)*(a)` | `(B)*(b)` | diferentes |
| `19_diferentes.in` | `(BvC)?(a):(b)` | `(B^C)?(a):(b)` | diferentes |
| `20_diferentes.in` | `a;a;a` | `a;a` | diferentes |

No código: `from comparador import equivalentes; equivalentes("a;b", "a;(b)")`.

## 5. Testes

Todos os testes aleatórios recebem **a quantidade de casos e a semente** nessa ordem (`python3 arquivo.py quantidade semente`). Com a mesma semente os casos sorteados são sempre os mesmos, então um problema pode ser repetido. Sem argumentos, usam os valores padrão (entre parênteses). No fim, mostram "nenhum problema encontrado" ou a lista de problemas, e o código de saída é 1 se houve problema.

| Comando | Testa | Padrão |
|---|---|---|
| `python3 testes_automaticos.py 500 1` | o **solucionador** | 500 fórmulas, semente 1 |
| `python3 testes_comparador.py 300 1` | o **comparador** (e confere com o solucionador) | 300 pares, semente 1 |
| `python3 testes_ciclos.py 1000 1` | a **poda e a busca** em fórmulas com laços | 1000 fórmulas, semente 1 |
| `python3 testes_escala.py` | só mede o **tempo**; não tem semente | |

### `testes_automaticos.py` (solucionador)

1. Sorteia fórmulas com as proposições `P`, `Q` e as ações `a`, `b` (profundidade até 4, metade delas conjunções de várias fórmulas) e pergunta ao solucionador se cada uma é satisfazível (premissas vazias e conclusão igual a ¬f).
2. **Se ele disse satisfazível**, o modelo devolvido é conferido por `sat`, uma avaliação escrita à parte, por relações, sem usar a classe `Modelo`.
3. **Se ele disse insatisfazível**, o teste procura um modelo por força bruta: todos os modelos com até 2 mundos e 20 mil modelos sorteados com até 5 mundos. A força bruta não prova que não há modelo, mas qualquer modelo encontrado mostra um erro.
4. Confere que a resposta é a mesma com e sem a poda e com e sem a minimização.
5. Testa 17 leis válidas conhecidas (como ⟨p;q⟩φ ↔ ⟨p⟩⟨q⟩φ, o desdobramento do `while` e o axioma K), com instâncias sorteadas. Todas precisam ser respondidas como válidas.
6. Confere `Modelo.avalia` contra `sat` em 300 modelos sorteados.

Cada chamada tem limite de 20 segundos, e as que estouram são só contadas.

### `testes_comparador.py` (comparador)

Sorteia pares de programas. Nas posições pares, o segundo programa é uma reescrita do primeiro com regras conhecidas (trocar os ramos e negar o teste, `~~B`, `B^B`, reassociar a sequência, passar a sequência para dentro do `if`, `(B)*(p)` contra `(B)*(p);(B)*(p)`), então o resultado esperado é "equivalentes". Nas ímpares, o par é sorteado e não se sabe a resposta. Para cada par ele confere:

- todo programa é equivalente a ele mesmo;
- a resposta do comparador é igual à do solucionador, que decide se `<p>X → <q>X` e `<q>X → <p>X` são válidas para uma proposição nova `X`;
- se o comparador diz "equivalentes", nenhum modelo sorteado separa os programas;
- se diz "diferentes", um modelo sorteado separa os programas.

### `testes_ciclos.py` (poda e busca)

Sorteia fórmulas com laços e exigências ⟨p⟩f e [p]f, para exercitar os ciclos de mundos. Confere a resposta com a poda, sem a poda e contra modelos pequenos por força bruta. Mostra quantas fórmulas foram sorteadas, quantas divergências houve e quantas eram insatisfazíveis.

### `testes_escala.py` (tempo)

Mede o tempo para provar que um programa é equivalente a ele mesmo reescrito com dupla negação nas condições, em três famílias que crescem com `n`: laços em sequência, laços aninhados e condicionais aninhados. Mostra o tempo com poda, sem poda e sem minimizar, com limite de 20 segundos por medida.

### `testes_arquivos.py` (arquivos de `Testes/`)

```
python3 testes_arquivos.py
```

Roda o solucionador em cada arquivo de `Testes/Solucionador/` e o comparador em cada arquivo de `Testes/Comparador/`, e confere com o resultado que está no nome do arquivo (`_valido` ou `_invalido`, `_equivalentes` ou `_diferentes`). Os resultados esperados foram pensados à mão, e não tirados do programa. Mostra "todos os arquivos deram o resultado esperado" ou a lista dos que falharam.

Para rodar um arquivo só, use os comandos das seções 3 e 4.

**`Testes/Solucionador/`** tem 20 arquivos, com tamanhos diferentes: 2 sem premissa nenhuma (a conclusão sozinha é a fórmula testada), vários com 1, 2 ou 3 premissas, e um com 6. Há fórmulas sobre um mundo só, sobre dois mundos ligados (`<a>(P^<b>Q)`) e sobre cadeias de três ou quatro mundos (`<a><b><c>P`), misturando `<a>`, `[a]`, laços (`(B)*(a)`), condicionais e programas em sequência. Os casos mostram principalmente:

- o determinismo: ⟨a⟩P e ⟨a⟩Q valem juntas no mesmo sucessor, e ⟨a⟩P com ⟨a⟩¬P não tem modelo;
- ações diferentes: ⟨a⟩P e ⟨b⟩¬P podem valer juntas, porque cada ação tem seu mundo;
- o `[a]` que vale por vazio (sem sucessor por `a`) e o `<a>` que exige o sucessor;
- laços: ⟨while⟩ que nunca termina, desdobramento do laço e `[while]` sobre um laço sem fim.

| Arquivo | Premissas | Conclusão | Resultado |
|---|---|---|---|
| `01_valido.in` | `<(B)*(a)>P` | `<(B)*(a)>(~B ^ P)` | válido |
| `02_valido.in` | `<a>P`; `<a>Q` | `<a>(P^Q)` | válido |
| `03_valido.in` | `<a>P`; `<a>~P` | `FALSO` | válido |
| `04_valido.in` | `<a>(P^<b>Q)`; `[a][b]R` | `<a><b>(Q^R)` | válido |
| `05_valido.in` | `<a><b><c>P`; `[a][b][c]Q` | `<a><b><c>(P^Q)` | válido |
| `06_valido.in` | `<a;b>P` | `<a><b>P` | válido |
| `07_valido.in` | `<(B)*(a)>P`; `B` | `<a><(B)*(a)>P` | válido |
| `08_valido.in` | `<(B)*(a)>B` | `Z` | válido |
| `09_valido.in` | `B`; `[(B)*(a)]B` | `[(B)*(a)]P` | válido |
| `10_valido.in` | (nenhuma) | `<a>(P^Q) > (<a>P ^ <a>Q)` | válido |
| `11_valido.in` | `<a>(P^<b>(Q^<c>R))`; `[a][b][c]S`; `[a]<b>T` | `<a><b><c>(R^S)` | válido |
| `12_valido.in` | `<a>P`; `<b>Q`; `<c>R`; `[a]S`; `[b]S`; `[c]S` | `<a>S^<b>S^<c>S` | válido |
| `13_invalido.in` | `B`; `[a]B` | `<(B)*(a)>P` | inválido |
| `14_invalido.in` | `<a>P`; `<b>Q` | `P` | inválido |
| `15_invalido.in` | `<a>P`; `<b>~P` | `FALSO` | inválido |
| `16_invalido.in` | `P>[a]Q`; `~P`; `<a>R` | `<a>(Q^R)` | inválido |
| `17_invalido.in` | `<(B)?(a):(b)>P`; `~B` | `<a>P` | inválido |
| `18_invalido.in` | `<(B)?(a):(b)>P`; `<c>Q` | `Z` | inválido |
| `19_invalido.in` | `<(B)*(a)>P` | `Z` | inválido |
| `20_invalido.in` | (nenhuma) | `<a>P > [b]P` | inválido |

**`Testes/Comparador/`** tem 20 arquivos, 10 de programas equivalentes e 10 de programas diferentes. Os equivalentes usam reescritas conhecidas: associar a sequência, `(B)?(a):(a)` igual a `a`, trocar os ramos e negar o teste, `B^C` e `BvC` como `if` aninhados, e um laço cujo corpo é um `if` com o teste do laço. Os diferentes trocam a ordem das ações, mudam o teste, o corpo do laço ou o número de ações.

## 6. Estrutura do código

### `pdl_sintaxe.py`

| Nome | O que faz |
|---|---|
| `ErroSintaxe` | exceção levantada com a posição do erro na entrada |
| `tokenizar(texto)` | quebra o texto em símbolos; troca `¬ ∧ ∨ →` por `~ ^ v >` |
| `_Leitor` | leitor por descida recursiva. `imp`, `ou`, `e` e `un` tratam as fórmulas (cada um na sua precedência); `prog` e `unidade` tratam os programas; `depois_do_parentese` olha o que vem depois de um `(...)` para saber se é um grupo, um `if` (`?`) ou um `while` (`*`) |
| `ler_formula(texto)` | devolve a fórmula como árvore; `A>B` já vira `¬A ∨ B` |
| `ler_programa(texto)` | devolve o programa como árvore |
| `imprime(f)`, `imprime_prog(p)` | fazem o caminho contrário, de árvore para texto |
| `nnf(f, neg=False)` | forma normal negada: a negação só fica na frente de proposições, e `~<p>f` vira `[p]~f` (e o contrário) |
| `Modelo` | modelo de Kripke para conferir resultados (seção 7) |

### `comparador.py`

| Nome | O que faz |
|---|---|
| `FIM`, `FALHA` | marcas de "o programa terminou" e "o programa travou" |
| `proposicoes(f, acc)`, `proposicoes_prog(p, acc)` | juntam as proposições dos testes; recusam teste com `<p>` ou `[p]` |
| `Falta` | exceção levantada quando um teste precisa de uma proposição ainda sem valor |
| `avalia(f, val)` | valor de um teste dada uma valoração |
| `passo(cont, val)` | anda o programa até a próxima ação (seção 7) |
| `restringe`, `reduz`, `canonica`, `troca_folhas` | operações sobre as árvores de decisão dos estados |
| `pares_de_folhas` | percorre duas árvores ao mesmo tempo, valoração por valoração |
| `Automato` | constrói e minimiza o autômato (seção 8); tem `casos(q)` e `diferenca(q1, q2)` |
| `equivalentes(t1, t2)` | recebe dois programas em texto e diz se são equivalentes |
| `mostra(aut, q0, titulo)` | imprime o autômato a partir de um estado |
| `main(argv)` | linha de comando do comparador |

### `solucionador.py`

| Nome | O que faz |
|---|---|
| `programas_em(f, acc)` | junta os programas não atômicos de uma fórmula |
| `reduzir(formulas, minimizar)` | monta um autômato só para todos os programas e troca cada programa por `("est", q)` nas fórmulas |
| `Tipo` | uma das maneiras de saturar um mundo (seção 7) |
| `Busca` | a busca do tableau |
| `Busca.tipos(req)` | satura um mundo: aplica `^`, `v` e os casos dos estados; devolve a lista de tipos |
| `Busca.filhos(tipo)` | os mundos novos de um tipo, um por ação |
| `Busca.podar(raiz)` | monta o grafo de todos os mundos possíveis e elimina os tipos que não servem |
| `Busca.laco_ruim(i, acao)` | diz se um ciclo deixa alguma fórmula ⟨p⟩f sem ser cumprida |
| `Busca.explorar(req)` | busca em profundidade por um modelo; guarda respostas já conhecidas |
| `Resultado` | guarda `valido`, `modelo`, `aut` e `mundos_criados` |
| `decidir(premissas, conclusao, podar, minimizar)` | função principal |
| `mostra_contra_exemplo`, `ler_entrada`, `main` | entrada e saída da linha de comando |

### Arquivos de teste

`testes_automaticos.py`: `gera_formula`, `gera_conjuncao`, `gera_guarda` e `gera_prog` sorteiam fórmulas, guardas e programas; `rel(m, p)` e `sat(m, f)` são a semântica escrita à parte; `acha_modelo_exaustivo`, `modelo_aleatorio` e `acha_modelo_aleatorio` procuram modelos; `leis_validas` gera as leis; `com_limite` aplica o limite de tempo. `testes_comparador.py`: `reescreve` e `diferem`. `testes_ciclos.py`: `gera_laco`, `gera_exigencia` e `gera`. `testes_escala.py`: `lacos_em_sequencia`, `lacos_aninhados`, `condicionais_aninhados` e `mede`.

## 7. Estruturas de dados

Tudo é feito com tuplas do Python, o que permite usá-las como chave de dicionário e conjunto.

**Fórmulas** (`ler_formula`):

```
("atom", "P")            P
("not", f)               ~f
("and", f, g)            f^g
("or", f, g)             fvg           (f>g vira ("or", ("not", f), g))
("dia", p, f)            <p>f
("box", p, f)            [p]f
```

Depois do `nnf`, `atom` e `not` viram `("lit", "P", True)` para P e `("lit", "P", False)` para ~P.

**Programas** (`ler_programa`):

```
("act", "a")             a
("seq", p, q)            p;q
("if", B, p, q)          (B)?(p):(q)
("while", B, p)          (B)*(p)
```

`B` é uma fórmula proposicional.

**Estado do autômato.** Um estado é "o que ainda falta executar", uma tupla de programas (a continuação). `(p,)` é o programa p inteiro, `(c,)` é "falta só c" e `()` é "acabou". A função `passo(cont, val)`, dada uma valoração das proposições, anda a continuação sem executar ação nenhuma, avaliando testes e abrindo sequências, até chegar a uma de três coisas:

- `("acao", a, resto)`: a próxima ação é `a`, e `resto` é o que falta depois;
- `FIM`: não falta mais nada;
- `FALHA`: o programa voltou a uma continuação que já tinha visto sem executar nenhuma ação (por exemplo `while (P v ~P) do ...` com corpo que não faz nada); ele nunca termina e também nunca executa uma ação.

**Árvore de decisão de um estado.** O que o estado faz depende só dos testes. Então cada estado guarda uma árvore:

```
("no", "B", se_B_falso, se_B_verdadeiro)      pergunta o valor de B
("acao", "a", destino)                        executa a e vai para o estado destino
FIM  /  FALHA
```

Se `passo` precisa de uma proposição sem valor, levanta `Falta`, e a árvore abre um nó para ela. `canonica` ordena as perguntas (sempre as mesmas proposições na mesma ordem) e tira os nós em que as duas respostas dão o mesmo resultado. É por isso que dois programas parecidos acabam com árvores iguais.

**`Automato`**:

| Campo | Significado |
|---|---|
| `props` | proposições dos testes, em ordem |
| `antes` | número de estados antes de minimizar |
| `n` | número de estados depois de minimizar |
| `trans[q]` | árvore de decisão do estado `q` |
| `inicio[p]` | estado inicial do programa `p` |
| `fim` | estados cuja árvore é `FIM` |
| `casos(q)` | lista de pares `(cubo, folha)`, um por caminho da árvore. O cubo é a lista das proposições (literais) daquele caminho e a folha é a ação, `FIM` ou `FALHA` |

**Fórmulas no solucionador.** `reduzir` troca cada programa não atômico de uma fórmula pelo seu estado: `<(B)*(a)>P` vira `("dia", ("est", 0), P)`. Programas atômicos continuam como `("act", "a")`.

**Mundo e `req`.** Um mundo ainda não saturado é representado pelo conjunto de fórmulas que ele precisa satisfazer (`req`, um `frozenset`). Dois mundos com o mesmo `req` são tratados como o mesmo mundo.

**`Tipo`.** `Busca.tipos(req)` abre todas as escolhas (`v` e os casos dos estados), e cada escolha completa é um `Tipo`:

| Campo | Significado |
|---|---|
| `lits` | proposições e negações que valem no mundo |
| `dias` | pares `(ação, fórmula)` de cada `<ação>fórmula` |
| `caixas` | pares `(ação, fórmula)` de cada `[ação]fórmula` |
| `evs` | eventualidades: fórmulas `<q>g` que exigem que o programa termine (e o que falta delas depois da ação) |

Um tipo que tem `P` e `~P` em `lits` é descartado na hora, e esse é o ramo que fecha.

**Mundos criados.** `filhos(tipo)` cria **um mundo por ação** que aparece em `dias`. Esse mundo novo recebe todas as fórmulas das `dias` e das `caixas` dessa ação, juntas. Como cada ação leva a no máximo um mundo, ⟨a⟩P e ⟨a⟩Q no mesmo mundo valem os dois no mesmo sucessor.

**`Modelo` e relações.**

```python
Modelo(mundos, val, rel)
mundos   # [1, 2, 3]
val      # {1: set(), 2: {"P"}, 3: {"Q"}}     proposições verdadeiras em cada mundo
rel      # {"a": {(1, 2)}, "b": {(1, 3)}}     pares (de, para) de cada ação
```

`depois_de(p, w)` calcula os mundos que o programa `p` alcança a partir de `w`; `avalia(f, w)` avalia uma fórmula e `deterministico()` confere que cada ação tem no máximo um sucessor por mundo.

## 8. Passo a passo: minimização do autômato

Programa de `01_equivalentes.in`: `(B)?(a;(C)?(c):(c)):(b;c)`

**1. Estados.** A construção começa pelo programa inteiro e vai descobrindo os estados novos:

| Estado | Continuação | Quer dizer |
|---|---|---|
| 0 | `(if ...)` | o programa inteiro |
| 1 | `(c)` | já executou `b`; falta `c` |
| 2 | `((C)?(c):(c))` | já executou `a`; falta o `if` do C |
| 3 | `()` | acabou |

**2. Árvores de decisão.**

- estado 0: pergunta `B`. Se falso, executa `b` e vai para 1. Se verdadeiro, executa `a` e vai para 2;
- estado 1: executa `c` e vai para 3;
- estado 2: pergunta `C`, mas as duas respostas executam `c` e vão para 3. `canonica` tira a pergunta, então a árvore é "executa `c` e vai para 3";
- estado 3: `FIM`.

O programa tem 4 estados antes de minimizar:

```
0 --[se ~B: executa b]--> 1
0 --[se B: executa a]--> 2
1 --[se sempre: executa c]--> 3
2 --[se sempre: executa c]--> 3
3 --[se sempre: termina]
```

**3. Minimização por refinamento.** Todos os estados começam no mesmo bloco. A cada rodada, dois estados continuam juntos só se estão no mesmo bloco **e** têm a mesma árvore, depois de trocar cada destino pelo bloco dele.

- Rodada 1 (todos no bloco 0): as árvores ficam
  - estado 0: pergunta `B` (b → bloco 0, a → bloco 0);
  - estados 1 e 2: "executa c → bloco 0";
  - estado 3: `FIM`.
  
  Os estados 1 e 2 têm a mesma árvore, então ficam juntos. Resultado: 3 blocos `{0}`, `{1, 2}` e `{3}`.
- Rodada 2: com os blocos novos, o estado 0 vai para o bloco `{1, 2}` nas duas respostas, e 1 e 2 continuam com a mesma árvore ("executa c → bloco `{3}`"). Ainda são 3 blocos, então o processo para.

**4. Resultado.** 3 estados:

```
0 --[se ~B: executa b]--> 1
0 --[se B: executa a]--> 1
1 --[se sempre: executa c]--> 2
2 --[se sempre: termina]
```

O estado 1 de agora junta os antigos 1 e 2: nos dois falta executar `c`, não importa o valor de `C`.

**5. Comparar programas.** Os programas são colocados todos no mesmo autômato, e o programa 2 de `01_equivalentes.in` (`(B)?(a;c):(b;c)`) cai nos mesmos três estados. Dois programas são equivalentes quando os estados iniciais ficam no mesmo bloco. Se ficam em blocos diferentes, `diferenca` faz uma busca em largura por pares de estados até achar um par em que um executa uma ação e o outro não, e devolve a valoração e o caminho até lá.

## 9. Passo a passo: o solucionador trabalhando sobre o autômato

Exemplo: o argumento com a premissa `<(B)*(a)>B` e a conclusão `Z` (uma proposição que não aparece na premissa). Ele pergunta se a premissa tem modelo.

**1. Redução.** O programa `(B)*(a)` vira um autômato de 1 estado (estado 0):

```
0 --[se ~B: termina]
0 --[se B: executa a]--> 0
```

A premissa vira `<est 0>B`, e a conclusão negada é `~Z`. O mundo inicial precisa satisfazer `{<est 0>B, ~Z}`.

**2. Saturação do mundo 1.** O solucionador abre a fórmula `<est 0>B` pelos casos do estado 0:

- **caso ~B, termina:** o programa acaba aqui, então B vale neste mundo. O mundo ficaria com `~B` (do caso) e com `B`. É uma contradição, e esse tipo é descartado;
- **caso B, executa a:** o mundo recebe `B` e a fórmula `<a><est 0>B` (então `dias = {(a, <est 0>B)}`). A fórmula `<est 0>B` é uma eventualidade, porque exige que o laço termine.

**3. Criação do mundo.** `filhos` cria um mundo para a ação `a`, o mundo 2, que precisa satisfazer `{<est 0>B}`.

**4. Mundo 2.** Os mesmos dois casos: ~B fecha (B e ~B) e B pede `<a><est 0>B`. O filho por `a` precisa satisfazer `{<est 0>B}`, que é o próprio mundo 2. O ramo voltou a um mundo que já está no caminho, e forma um ciclo.

**5. Conferência do ciclo.** `laco_ruim` anda pelo ciclo com a eventualidade `<est 0>B`. Em nenhum mundo do ciclo ela é cumprida, porque o único jeito de terminar o laço é o caso ~B, que fecha. Então o ciclo não vale como modelo, esse ramo fecha, e como não resta outro tipo, a premissa não tem modelo.

Na prática a **poda** já decide isso antes da busca: ela monta o grafo de todos os mundos (aqui, só `{<est 0>B, ~Z}` e `{<est 0>B}`), procura nele as eventualidades que nenhum caminho cumpre, e elimina os tipos que ficam sem saída. Como a raiz morre, o solucionador responde "VÁLIDO" sem criar nenhum mundo (`Mundos criados: 0`).

**Comparação com a necessidade.** Em `[(B)*(a)]B` o mesmo ciclo é aceito, porque `[ ]` não exige que o laço termine. Com a premissa `B` e `[(B)*(a)]B`, a conclusão `[(B)*(a)]P` é válida: com B verdadeiro, o laço só termina num mundo com ~B, mas a premissa pede B em todo mundo alcançado, então o laço nunca termina e `[ ]P` vale por vazio.

**Exemplo com contra-exemplo.** Premissa `<(B)*(a)>P` e conclusão `Z`. Aqui o caso ~B fecha o laço sem executar nada, com `P`. O primeiro tipo que a busca tenta é o do caso ~B, que já dá um modelo de um só mundo:

```
Mundo | Proposições verdadeiras (as que não aparecem são falsas)
  1   | P
Relações: (nenhuma)
```

**Mundos e determinismo.** Se um mundo tem `<a>P` e `<a>Q`, os dois vão para o mesmo mundo filho, com `{P, Q}`. Por isso `<a>P` e `<a>~P` juntos fecham. Se as ações são diferentes (`<a>P` e `<b>Q`), cada uma tem o seu filho (seção 3, contra-exemplo).

## 10. Limitações

- A correção de cada regra do tableau está provada no texto do trabalho. A correção do solucionador inteiro (ciclos, eventualidades e poda) e a completude só foram testadas;
- a resposta "válido" não vem com certificado;
- o tempo não foi analisado e pode ser exponencial: duas fórmulas com programas de dois casos geram até quatro ramos, e assim por diante;
- as condições dos programas precisam ser fórmulas proposicionais (sem `<p>` nem `[p]`);
- a junção de fórmulas e a memória do autômato mínimo não foram implementadas;
- os testes aleatórios foram escritos pelo mesmo autor do programa, e são pequenos.
