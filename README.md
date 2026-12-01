# Gerador de topos de bolo — Fases 1 e 2 (motor, linha de comando e janela)

Gera a folha A4 (2480 × 3508 px, 300 dpi) de um topo de bolo: 2 enfeites grandes, 8 enfeites
pequenos, a faixa de nome e idade (15 cm) e a faixa de saudação (12 cm), cada peça com uma
**linha tracejada de corte que segue a silhueta da imagem**, com borda branca de 4 mm.

## Janela (Fase 2)

    python app.py

Escolha o tema, digite nome e idade, ajuste cores, contorno e fonte; a prévia atualiza sozinha. "Embaralhar enfeites" sorteia
os 8 pequenos de novo; "Salvar em Downloads" gera o PNG em 300 dpi e mostra "Abrir pasta". A linha de comando (abaixo) continua funcionando.

## Instalação (Windows 10)

1. Instale o Python 3.10 ou mais novo (python.org), marcando "Add Python to PATH".
2. Abra o Prompt de Comando na pasta do projeto e rode:

       pip install -r requirements.txt

## Uso

    python gerar.py --listar-temas
    python gerar.py --listar-fontes
    python gerar.py --tema 1 --nome "Maria" --idade 5
    python gerar.py --tema "Espaco" --nome "Paulo André" --idade 25 --saudacao feliz --semente 7

Sem `--saida`, o arquivo vai para a pasta **Downloads** com nome único
(`topo_Maria_5_2026-10-25_134600.png`). Com `--saida pasta\` ou `--saida arquivo.png`, vai para onde você indicar.

| Opção | O que faz |
|---|---|
| `--tema` | nome (ou número) do tema; aceita parte do nome |
| `--nome`, `--idade` | idade em número ("5" vira "5 anos", "1" vira "1 ano") ou texto livre |
| `--saudacao` | `parabens` (padrão) ou `feliz` |
| `--semente` | número do sorteio dos 8 enfeites pequenos; mude para "embaralhar" |
| `--faixa-nome`, `--letra-nome`, `--faixa-saudacao`, `--letra-saudacao` | cores no formato `#RRGGBB` |
| `--fonte` | nome da fonte (veja `--listar-fontes`) |
| `--contorno-nome`, `--contorno-saudacao` | liga o contorno das letras da faixa (espessura fixa de 1 mm) e define a cor, ex.: `#1B1B1B` |
| `--dpi 100` | rascunho rápido |

A linha tracejada de corte é sempre desenhada (na prévia e no PNG). Com contorno nas letras, o programa já
desconta a espessura do contorno ao calcular o tamanho da letra.

Os avisos (letra pequena, imagem de baixa resolução, cores parecidas, imagem sem fundo
transparente) aparecem no terminal depois de gerar.

## Verificar a biblioteca (Fase 3)

    python verificar.py        (ou o link "Verificar temas" na janela)

Confere todos os temas e fontes e explica cada problema com "O que fazer". **ERRO** = o tema não pode ser usado até
corrigir; **AVISO** = funciona, mas pode sair feio. Confere: pasta vazia, falta de imagens grandes ou pequenas,
arquivos que não são PNG, PNG danificado ou vazio, fundo não transparente, resolução baixa, partes soltas na imagem,
`tema.json` com erro ou cor inválida, fonte ausente ou sem acentos, e monta uma folha de teste de cada tema.
Rode sempre depois de adicionar ou mudar um tema.

## Gerar o instalador (Fase 4)

Precisa ser feito **no Windows**, uma vez por versão, na máquina que tem o Python.

1. Instale o Inno Setup (gratuito): `winget install JRSoftware.InnoSetup`
2. Dê duplo clique em **`construir.bat`** (ou rode no Prompt de Comando, na pasta do projeto).
   Ele cria o ambiente, gera o programa com o PyInstaller (modo pasta), copia `temas`, `fontes` e `config.json`,
   testa o programa gerado e cria o instalador.
3. O resultado fica em `saida_instalador\TopoDeBolo-Instalador.exe`. É só esse arquivo que vai para o computador dos pais.

O instalador não pede senha de administrador e instala em `%LOCALAPPDATA%\TopoDeBolo`, com atalho na área de trabalho
e no menu Iniciar (inclusive atalhos para a pasta dos temas e a das fontes). Atualizar é só rodar o instalador novo:
os temas, as fontes e o `config.json` que já estão lá **não são sobrescritos** nem apagados ao desinstalar.

Se algo falhar no computador dos pais: o programa guarda os erros em `registro_de_erros.txt` (na pasta dele), e
`TopoDeBolo.exe --autoteste` escreve em `autoteste.txt` se a janela, os temas e as fontes carregaram.
Se o antivírus reclamar do `.exe` (alarme falso comum em programas feitos com PyInstaller), adicione a pasta como exceção.

## Como montar um tema

Cada subpasta de `temas/` é um tema. O nome da pasta é o nome do tema (um prefixo como `01 - `
só serve para ordenar e não aparece).

    temas/
    └── 01 - Flamengo/
        ├── grande_1.png      ← os 2 enfeites grandes: o nome do arquivo contém "grande"
        ├── grande_2.png
        ├── bola.png          ← os demais .png são os enfeites pequenos (sorteados; podem repetir)
        ├── escudo.png
        ├── ...
        └── tema.json         ← opcional: cores iniciais das faixas e das letras

`tema.json`:

    { "faixa_nome": "#C42B3A", "letra_nome": "#FFFFFF",
      "faixa_saudacao": "#1F4FA8", "letra_saudacao": "#FFE14D",
      "contorno_nome": "#1B1B1B" }

`contorno_nome` e `contorno_saudacao` são opcionais: se existirem, as letras daquela faixa nascem com contorno
nessa cor; sem eles, não há contorno.

Regras para as imagens:

* **PNG com fundo transparente de verdade.** Sem transparência o contorno vira um retângulo (o programa avisa).
* **Resolução**: a 300 dpi, 1 cm = 118 px. Grande: pelo menos ~950 px no lado maior. Pequeno: pelo menos ~430 px.
* Cada imagem deve ser **uma peça só**. Partes a menos de 8 mm uma da outra se juntam num contorno só.
* Sombras muito fracas e pontinhos soltos (poeira) são ignorados; buracos pequenos dentro da imagem são preenchidos.
* Tema com menos de 2 imagens "grande" ou sem nenhuma pequena é ignorado, com aviso.

## Fontes

Coloque arquivos `.ttf` ou `.otf` na pasta `fontes/`; eles aparecem como opção. O programa avisa se
a fonte não tem acentos do português. A fonte padrão é a primeira da lista, ou a definida em
`config.json` (na pasta do projeto):

    { "fonte_padrao": "DejaVu Sans Bold" }

**Licença:** confirme que cada fonte permite uso comercial (as do Google Fonts permitem) e guarde o
arquivo de licença dela na pasta `fontes/`. As fontes DejaVu que acompanham o projeto são provisórias.

`fontes_sugeridas/` traz 8 fontes gratuitas já testadas (Fredoka, Lilita One, Baloo 2, Chewy, Bangers, Bebas Neue, Lobster, Montserrat ExtraBold), cada uma com sua licença. O programa não lê essa pasta: copie para `fontes/` as que quiser usar.

## Medidas (em mm)

| Peça | Medida |
|---|---|
| Enfeites grandes | caixa de 80 × 80 (a imagem é encaixada mantendo a proporção) |
| Enfeites pequenos | caixa de 36 × 36 |
| Faixa de nome e idade | 150 de largura total (corpo de 120) |
| Faixa de saudação | 120 de largura total (corpo de 90) |
| Borda branca de corte | 4 |
| Distância mínima entre contornos | 4 |
| Margem de segurança da impressora | 10 |

Ao imprimir, escolha **tamanho real / 100%** (sem "ajustar à página"), senão as medidas mudam.
As constantes ficam em `topo_bolo/config.py`.

## Testes

    pip install shapely
    python tests/test_motor.py

Conferem tamanho e dpi do PNG, distância mínima de 4 mm entre contornos, margens, borda branca real
em volta de cada imagem, poeira, sombra fraca, buracos, sorteio, quebra de linha e avisos.

`tools/gerar_temas_exemplo.py` recria os temas de exemplo (formas genéricas, sem personagens ou marcas).

## Estrutura

    gerar.py              linha de comando
    topo_bolo/            motor (layout, silhueta, fitas, fontes, temas, composição, salvar)
    tests/  tools/        testes e gerador de temas de exemplo
    temas/  fontes/       bibliotecas (exemplos incluídos)

## Próximas fases

2. (feita) Janela com prévia, embaralhar, paleta de cores, contorno, fonte e salvar em Downloads.
3. (feita) Verificador de biblioteca.
4. (pronta para testar) Empacotar em `.exe` com instalador — veja "Gerar o instalador".
