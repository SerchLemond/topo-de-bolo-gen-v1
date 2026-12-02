# Gerador de Topo de Bolo

Programa para Windows que monta, em segundos, a **folha A4 de um topo de bolo** pronta para imprimir e recortar:
faixa com nome e idade, faixa de saudação, enfeites do tema escolhido e uma **linha de corte que acompanha o contorno
de cada figura**. Sem internet, sem placa de vídeo e **sem IA generativa**: tudo é composto por regras determinísticas
a partir de uma biblioteca de imagens organizada em pastas.

<p align="center">
  <img src="docs/janela.png" alt="Janela do programa com a prévia da folha" width="760">
</p>

<details open>
<summary><b>⚡ TL;DR — testar em 2 minutos</b></summary>

<br>

Requisitos: **Python 3.10+** (Windows, Linux ou macOS).

```bash
git clone https://github.com/SerchLemond/topo-de-bolo-gen-v1.git
cd topo-de-bolo
pip install -r requirements.txt

python app.py                                   # abre a janela com prévia
```

Sem janela, direto pela linha de comando (gera `exemplo.png` em 300 dpi):

```bash
python gerar.py --tema 1 --nome "Maria" --idade 5 --saida exemplo.png
python gerar.py --tema "Espaco" --nome "Paulo André" --idade 25 --saudacao feliz --contorno-nome "#1B1B1B" --saida exemplo2.png
```

Outros comandos úteis:

| Comando | O que faz |
|---|---|
| `python verificar.py` | confere temas e fontes e explica cada problema em português |
| `pip install shapely && python tests/test_motor.py` | roda os 20 testes automáticos |
| `construir.bat` (Windows) | gera o `.exe` e o instalador (precisa do [Inno Setup](https://jrsoftware.org/isinfo.php)) |

Vem com 4 temas de exemplo (formas genéricas) e fontes gratuitas, então funciona logo após instalar.

</details>

## Resultado

<p align="center">
  <img src="docs/exemplo_folha.png" alt="Folha A4 gerada: faixas, enfeites e linha de corte tracejada" width="420">
</p>

A folha sai em **PNG, A4, 300 dpi (2480 × 3508 px)**: 2 enfeites grandes, 8 pequenos, faixa de nome e idade (15 cm)
e faixa de saudação (12 cm). Cada peça tem uma borda branca de 4 mm e uma linha tracejada de corte ao redor.

## Funcionalidades

- **Temas por pastas**: cada subpasta de `temas/` vira um tema, com o nome da pasta. Basta soltar os PNGs.
  As duas imagens de destaque são marcadas pelo nome (`grande_1.png`) e as outras são sorteadas nos 8 lugares pequenos.
- **Linha de corte que segue a silhueta** de cada imagem (e não um retângulo), com distância mínima garantida entre peças.
- **Faixas personalizáveis**: nome e idade, "Parabéns" ou "Feliz Aniversário!", cores da faixa e das letras,
  **contorno nas letras** e escolha da fonte. O tamanho da letra se ajusta sozinho para caber, e nomes longos quebram em duas linhas.
- **Prévia ao vivo** que atualiza enquanto se digita, e botão para embaralhar os enfeites.
- **Salvar na pasta Downloads** com nome único, e abrir a pasta em um clique.
- **Avisos em português claro**: nome muito longo, cores parecidas, imagem de baixa resolução ou sem fundo transparente.
- **Verificador de biblioteca**: antes de usar um tema novo, o programa confere tudo e diz *o que está errado* e *o que fazer*.
- **Instalador para Windows** (sem precisar instalar Python), que preserva temas e fontes ao atualizar.

## Como funciona

| Etapa | Técnica |
|---|---|
| Linha de corte | O canal alfa do PNG vira uma máscara; remove-se "poeira" e sombras fracas, dilata-se 4 mm, fecha-se pequenas frestas, arredonda-se, preenchem-se buracos e extrai-se o contorno externo (OpenCV). O resultado é desenhado tracejado |
| Layout | Posições fixas em milímetros; cada peça ocupa uma "célula" (caixa + 4 mm de borda), então os contornos nunca ficam a menos de 4 mm uns dos outros nem invadem a margem de impressão |
| Faixas | Corpo + pontas mais escuras com entalhe em V, desenhadas com Pillow; o tamanho da fonte é encontrado por **busca binária** para a maior letra que cabe, comparando também a opção em 1 e 2 linhas |
| Contorno das letras | Traço de espessura fixa (1 mm) descontado da área útil antes de calcular o tamanho da letra, para nunca vazar da faixa |
| Sorteio dos enfeites | Gerador com **semente**: a mesma semente reproduz exatamente a mesma folha |
| Interface | PySide6: prévia gerada em *thread* (100 dpi) com *debounce*; o PNG final é gerado em 300 dpi ao salvar |
| Empacotamento | PyInstaller (modo pasta) + Inno Setup |

### Estrutura

```text
app.py  gerar.py  verificar.py   pontos de entrada: janela, linha de comando, verificador
topo_bolo/
  config.py        medidas e constantes (tudo em mm)
  layout.py        posição de cada peça na folha
  silhueta.py      máscara, contorno e limpeza a partir do alfa
  linha.py         desenho da linha tracejada
  fita.py          geometria e desenho das faixas
  texto.py         ajuste do tamanho da letra
  render.py        composição final da folha (Compositor)
  temas.py  fontes.py  cores.py  salvar.py  paths.py
  verificador.py   checagem de temas e fontes
  janela.py        interface PySide6
tests/             20 testes (incluem verificações geométricas com shapely)
empacotar/         receita do PyInstaller e script do instalador
temas/  fontes/    biblioteca de exemplo
```

## Testes

Os 20 testes automáticos cobrem, entre outros: tamanho e dpi do PNG, **distância mínima de 4 mm entre contornos**,
margens, borda branca real em volta de cada imagem, tratamento de poeira, sombras e buracos, reprodutibilidade do sorteio,
quebra de linha, contorno dentro da área do texto, avisos e o verificador de biblioteca.

## Desenvolvido com o Claude

Este projeto foi construído em parceria com o **[Claude](https://claude.ai)** (Anthropic), usando o Claude Code para
escrever, executar e testar o código. A divisão foi esta:

- **Eu**: defini o problema, os requisitos, as medidas, as regras do layout e as decisões de produto, revisei cada
  etapa e testei o programa em um Windows 10 real.
- **Claude**: discutiu alternativas de arquitetura, implementou o motor, a interface e o instalador, escreveu os testes,
  pesquisou fontes gratuitas com licença adequada e montou o mockup da janela antes da implementação.

O desenvolvimento foi iterativo e dividido em fases (motor e linha de comando → janela → verificador → instalador),
cada uma testada antes da seguinte.

## Documentação detalhada

Montagem de temas, `tema.json`, medidas, fontes e geração do instalador: **[docs/GUIA.md](docs/GUIA.md)**.

## Licenças

As fontes em `fontes/` e `fontes_sugeridas/` são gratuitas (OFL ou Apache 2.0) e trazem o arquivo de licença ao lado.
Os temas de exemplo usam apenas formas genéricas. O repositório ainda não define uma licença para o código.
