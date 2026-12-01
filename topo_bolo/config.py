"""Constantes de layout e aparência. Todas as medidas físicas estão em milímetros."""

# --- folha -----------------------------------------------------------------
A4_W_MM, A4_H_MM = 210.0, 297.0
MARGEM_MM = 10.0            # margem de segurança da impressora
DPI_PADRAO = 300

# --- peças -----------------------------------------------------------------
BORDA_MM = 4.0              # borda branca de corte em volta de cada peça
GAP_VERTICAL_MM = 4.0       # espaço entre fileiras (entre contornos de corte)
GAP_GRANDES_MM = 8.0        # espaço entre os 2 enfeites grandes
GAP_PEQUENOS_MM = 4.0       # espaço entre enfeites pequenos
LADO_GRANDE_MM = 80.0       # caixa quadrada onde cada enfeite grande é encaixado
LADO_PEQUENO_MM = 36.0      # caixa quadrada onde cada enfeite pequeno é encaixado
N_PEQUENOS = 8

# --- fitas: (largura total com pontas, largura do corpo, altura do corpo) --
FITA_NOME = (150.0, 120.0, 34.0)
FITA_SAUDACAO = (120.0, 90.0, 24.0)
FITA_DESLOC_PONTAS_MM = 5.0     # as pontas ficam mais baixas que o corpo (efeito de dobra)
FITA_RECORTE_V_MM = 6.0         # profundidade do recorte em V das pontas
FITA_PONTA_SOB_CORPO_MM = 8.0   # quanto a ponta entra por baixo do corpo
ESCURECER_PONTAS = 0.72         # pontas = cor da faixa x este fator
TEXTO_PAD_X_MM, TEXTO_PAD_Y_MM = 6.0, 4.0
CONTORNO_LETRA_MM = 1.0         # espessura fixa do contorno das letras (por fora da letra)
FONTE_MIN_MM = 8.0              # faixa do nome: abaixo disso o programa avisa que a letra ficou pequena
FONTE_MIN_SAUDACAO_MM = 6.0     # faixa da saudação (texto fixo): só avisa se a fonte escolhida for inadequada

# --- contorno de corte (segue a silhueta da imagem) -------------------------
LIMIAR_ALFA = 32                # pixels com alfa acima disso fazem parte da imagem (0-255)
AREA_MIN_FRAGMENTO_MM2 = 2.0    # pedaços soltos menores que isso são tratados como poeira
RAIO_FECHAR_MM = 2.0            # fecha reentrâncias estreitas (tesoura não entra)
RAIO_ARREDONDAR_MM = 1.5        # arredonda pontas do contorno

# --- linha tracejada --------------------------------------------------------
COR_LINHA = (120, 120, 120)     # cinza escuro
TRACO_MM = 2.2
VAZIO_MM = 1.4
ESPESSURA_LINHA_MM = 0.25

# --- textos e cores padrão --------------------------------------------------
SAUDACOES = {"parabens": "Parabéns", "feliz": "Feliz Aniversário!"}
CORES_PADRAO = {
    "faixa_nome": "#1F5FBF",
    "letra_nome": "#FFFFFF",
    "faixa_saudacao": "#F2B705",
    "letra_saudacao": "#2B2B2B",
}
