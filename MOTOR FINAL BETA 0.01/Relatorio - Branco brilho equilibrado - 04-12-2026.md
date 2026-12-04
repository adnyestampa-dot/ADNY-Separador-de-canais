# BETA 0.06 — Branco brilho equilibrado

A pedido de Lucas, o padrão do Branco brilho passa a capturar mais realces fracos.
A seleção anterior eliminava a parte baixa da máscara com uma rampa a partir de
25%, depois aplicava um piso de 3%. Isso podia apagar quase toda a informação em
artes com pouco brilho.

## Mudança

O preset `top_white_method="rgb_balanced"` é o novo padrão do motor e está explícito
no app. Ele mantém a seleção RGB das famílias de cor e usa uma segunda captura:

- O corte adaptativo de Níveis cai para 55% do corte anterior (exemplo: 45 níveis
  passa a 25 níveis), com mínimo de 1 nível.
- A rampa tonal começa em 5%, com transição suave ao longo de 40 pontos percentuais.
- A escala média do refinamento aumenta de 9 para 12 pixels em uma arte de 4096 px;
  seu peso passa de 0,55 para 0,70 e o ganho de 1,25 para 1,30.
- O piso final cai de 3% para 1%, preservando mais caudas fracas.
- O teto de densidade continua em 80%, e o refinamento continua retirando massas
  uniformes. A saída é o máximo entre o branco fino anterior e a captura mais
  aberta: os realces anteriores nunca são reduzidos por essa mudança.

O ajuste entra depois da limpeza conjunta. O cálculo anterior que alimenta a união
continua intacto, evitando alterar base branca, cinza ou as seis cores RGB linear.
`top_white_method="rgb_fine"` mantém a BETA 0.05 disponível para comparação.

## Comparação da captura e refinamento

A tabela mede área com qualquer densidade positiva no canal; não é porcentagem
média de tinta nem medição física de impressão. Foi comparado o cálculo direto das
máscaras em resolução original. A preservação dos demais canais é verificada
separadamente no PSD completo da moto.

| Arte | Área positiva anterior | Área positiva equilibrada | Pixels anteriores perdidos |
|---|---:|---:|---:|
| Retrato | 3.67% | 9.93% | 0 |
| Moto | 5.53% | 13.14% | 0 |
| Carro neon | 0.13% | 1.29% | 0 |

[Comparativo visual](../build/brilho_equilibrado_20261204/Comparativo%20branco%20brilho.png)
e [medidas completas](../build/brilho_equilibrado_20261204/Comparativo%20branco%20brilho.json).

## Conferência e cópia anterior

Passaram 31 testes do motor e 6 testes do fluxo da interface. As regressões cobrem
linhas neutras fracas antes zeradas, preservação dos realces existentes, teto de
80%, alfa, cores saturadas e igualdade das outras chapas após a limpeza conjunta.

O executável passa pelo fluxo Abrir, Gerar composição, Salvar PSD e Limpar. A
[verificação do PSD](../build/brilho_equilibrado_20261204/Verificacao%20PSD%20do%20app.json)
compara os 13 canais com a referência da moto: só Branco brilho pode mudar.

[PSD gerado pelo app](../output/Moto%20-%20Branco%20brilho%20equilibrado%20BETA%200.06.psd).

A versão anterior completa foi salva antes das alterações:
[backup](../Backups/Brilho-20261204-144934/) e [manifesto](../Backups/Brilho-20261204-144934/Manifesto.json).
A cópia inclui motor, interface, aplicativo e dependências, com hashes conferidos.

O fluxo manual de Gerar composição e Limpar e o nome Separador ADNY são mantidos.
