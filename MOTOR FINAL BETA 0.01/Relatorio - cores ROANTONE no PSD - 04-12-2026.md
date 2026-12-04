# BETA 0.07 — cores ROANTONE nos canais e no PSD

Lucas pediu aplicar os RGB da comparação com o catálogo somente às cores de
preenchimento dos canais. A captura, as densidades, as transições, o Branco brilho
e os nomes dos canais continuam iguais à BETA 0.06.

## Paleta de saída

| Canal | RGB de captura mantido | Código ROANTONE | RGB de saída |
|---|---|---|---|
| Base branca | 254, 254, 254 | Branco | 255, 255, 255 |
| Vermelho | 255, 0, 0 | VMF000 | 255, 30, 0 |
| Azul médio | 0, 18, 255 | AZF000 | 0, 72, 255 |
| Amarelo | 255, 198, 0 | AM000 | 255, 217, 0 |
| Rosa/magenta | 255, 0, 200 | PNK101 | 255, 68, 140 |
| Verde | 0, 150, 0 | AM801 | 21, 160, 6 |
| Turquesa | 0, 167, 167 | AZ403 | 4, 158, 182 |
| Cinza | 150, 150, 150 | AZF204 | 143, 148, 158 |
| Branco brilho | 252, 255, 255 | Branco | 255, 255, 255 |

A Camiseta preta permanece o fundo preto (0, 0, 0). Os códigos ROANTONE são
registrados na tabela de cores e não substituem os nomes dos canais.

## Implementação

`SS4_FIXED_PALETTE` continua sendo a referência do solver, dos ganhos, das faixas
de matiz e da separação em RGB linear. `ROANTONE_SPOT_COLORS` é uma tabela distinta,
aplicada somente ao montar as chapas finais, depois de calcular todas as máscaras.

Essas cores de saída acompanham os canais na interface e na exportação. No PSD,
a mudança está na informação de cor dos canais spot. O RGB da arte original,
os pixels de todas as máscaras, a ordem, a solidez e a resolução são preservados.
A referência virtual da prévia aditiva do motor também foi mantida.

## Conferência

Passaram 35 testes do motor e 6 testes do fluxo da interface. As regressões incluem
igualdade das máscaras, manutenção da paleta de captura e exportação pelo serviço
do app. O [PSD completo gerado pelo executável](../output/Moto%20-%20cores%20ROANTONE%20BETA%200.07.psd)
é comparado à BETA 0.06: todos os 13 planos devem permanecer idênticos, e apenas
o recurso de cores de exibição deve mudar.

[Verificação do PSD](../build/cores_roantone_20261204/Verificacao%20PSD%20do%20app.json),
[mapa de cores](../build/cores_roantone_20261204/Mapa%20de%20cores.json) e
[cópia do catálogo utilizado](../build/cores_roantone_20261204/roantone-catalogo%20-%20referencia.html).

## Cópia anterior

A BETA 0.06 foi salva integralmente antes das alterações, incluindo motor,
interface, aplicativo e dependências, com hashes conferidos:
[backup](../Backups/RGB-20261204-153715/) e [manifesto](../Backups/RGB-20261204-153715/Manifesto.json).
