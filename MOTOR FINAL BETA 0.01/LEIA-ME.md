# MOTOR FINAL — versão BETA 0.08

Cópia do motor de separação do Ponto de Trabalho Efetuado **PTE 001 — NOVO MOTOR FIEL** (14/10/2026).

- Reproduz as separações do Separation Studio 4 para camiseta preta: 9 chapas spot
  (`#1 Underbase`, `#2 Red 032`, `#3 Blue 300`, `#4 Gold 123`, `#5 Purple 253`, `#6 Green 354`,
  `#7 Turquoise 312`, `#8 Gray C8`, `#9 Top White`), sem chapa Black.
- Validação histórica anterior à mudança da base branca: semelhança com o SS4
  nas 10 imagens de **0.943** (antes: 0.501). Essa bateria não foi refeita nesta atualização.
- Código do motor: `packages/skills/fav8_plus` (nome interno do pacote mantido para não quebrar o app).
  Dependências internas copiadas junto: `packages/prepress`, `packages/image`, `packages/core`, `packages/infra`, `packages/vendor`.

## Atualização 04/12/2026 — tons individuais sob demanda

`packages/skills/fav8_plus/individual.py` oferece `separate_individual(arte, codigo)`.
Os códigos são LJ802/LJ902 (marrons), AM010/LJ700 (laranjas), AZ104/AZ700 (azuis)
e AMF404/LJ703 (pele), conforme o estudo ROANTONE aprovado para implementação.
A composição automática continua com suas nove chapas e as mesmas máscaras da BETA 0.07.

Cada pedido acrescenta apenas a tinta selecionada à base de referência do NNLS
em RGB linear e retorna somente a chapa solicitada. Não usa a imagem composta,
não recalcula as chapas que já estão no app e não depende da ordem em que os
tons foram solicitados. O RGB da tinta opcional é a referência do catálogo tanto
na nova coluna de captura quanto no preenchimento do canal.

A nova coluna usa λ=0,002 para conservar os marrons escuros. Uma afinidade
CIEDE2000 contínua fica plena até ΔE00 8 e decresce por smoothstep até 38, para
que tintas escuras não capturem indiscriminadamente cores muito mais claras.
É um parâmetro inicial de captura, não um limite de aceitação de impressão.
Neutros são protegidos por smoothstep na amplitude RGB de 0 a 0,10. A LUT 33³
usa interpolação trilinear, alfa uma vez e o knockout preto do motor. Não há
piso de 3%, limpeza espacial nem descarte por área. A exportação usa arredondamento.

O resultado começa com `visible=False`. São capturas cromáticas: os tons de pele
também podem aparecer em outros objetos de cor semelhante. AMF404 mantém a receita
com ingredientes fluorescentes registrada no catálogo; o RGB não simula fluorescência.
Os novos canais podem se sobrepor aos existentes; esta operação individual não
redistribui automaticamente as densidades das outras chapas.

## Atualização 04/12/2026 — RGB ROANTONE na saída

Os canais finais e o PSD passam a usar os RGB ROANTONE da comparação aprovada
por Lucas. `ROANTONE_SPOT_COLORS` é aplicado somente à cor das chapas finais.
`SS4_FIXED_PALETTE` e os parâmetros de captura continuam iguais à BETA 0.06.
Os nomes, a ordem, a solidez e todos os pixels dos canais são preservados.

[Tabela e conferência](Relatorio%20-%20cores%20ROANTONE%20no%20PSD%20-%2004-12-2026.md).

## Atualização 04/12/2026 — Branco brilho equilibrado

O padrão `top_white_method="rgb_balanced"` abre a captura de brilhos fracos:
reduz o corte adaptativo de Níveis, suaviza a seleção tonal e preserva caudas
desde 1%, mantendo o limite de 80%. A saída combina essa captura com o branco
brilho fino anterior, para não perder realces já capturados. As massas uniformes
continuam sendo retiradas pelo refinamento em duas escalas.

A mudança é aplicada depois da limpeza conjunta e afeta somente Branco brilho.
`top_white_method="rgb_fine"` conserva o resultado da BETA 0.05 para comparação.

Detalhes: [Branco brilho equilibrado](Relatorio%20-%20Branco%20brilho%20equilibrado%20-%2004-12-2026.md).

## Atualização 04/12/2026 — cores em RGB linear, teste 09

O padrão `sim_process.color_method="rgb_linear"` incorpora a projeção escolhida
por Lucas: EOTF sRGB aplicada ao resíduo e às tintas, ajuste conjunto não negativo,
ganhos e portões de matiz do preset e interpolação trilinear de uma tabela 33³.
A tabela é gerada pelo próprio motor, sem depender das pastas dos experimentos.

As seis cores preservam densidades abaixo de 3% e detalhes isolados, sem descarte
por área nem limpeza posterior que corte a transição. O suporte de camiseta e
o alfa são aplicados por pixel. Ganhos vêm antes do portão de matiz e do teto final.
O PSD arredonda os seis canais cromáticos ao byte mais próximo para evitar tinta
criada apenas por resíduos numéricos.

Base branca, cinza e branco brilho mantêm o cálculo e a limpeza aprovados na
BETA 0.04. `color_method="srgb"` conserva a rota cromática anterior para diagnóstico;
`ink_floor` continua atuando no cinza auxiliar e nessa rota anterior.

Veja [o registro da integração e do backup](Relatorio%20de%20mudancas%20do%20motor%20-%204%20de%20dezembro%20de%202026.md).

## Atualização 02/12/2026 — base branca Lab com Screen

A base branca do modo `sim_process` agora usa a luminosidade Lab D50 da arte,
respeitando seu perfil ICC (sRGB quando ausente), seguida de uma aplicação de
Screen a 100% no canal spot invertido. A densidade resultante é `L² × alpha`,
com `L` normalizado entre 0 e 1. O processamento ocorre na resolução original.

O padrão é `underbase_method="lab_screen"`. A curva RGB anterior continua
disponível para comparação por `underbase_method="rgb_curve"`; seus controles
`underbase_max`, `underbase_v0`, `underbase_v1` e `underbase_gamma` valem somente
nesse método anterior. `underbase_choke_px` continua disponível nos dois métodos.

O modo FAV8 adaptativo (`--modo-antigo`) mantém seu cálculo próprio. No modo
`sim_process`, o branco brilho fino e o cinza aprovados estão incorporados na BETA 0.04.

Detalhes e validação: [Relatório de mudanças do motor — 2 de dezembro de 2026](Relatório%20de%20mudanças%20do%20motor%20-%202%20de%20dezembro%20de%202026.md).

Testes: `python -B -m unittest discover -s tests -v`, nesta pasta.

## Atualização 02/12/2026 — preservação de cores em detalhes

O modo `sim_process` não descarta mais chapas pela porcentagem ocupada na
imagem. Azul, turquesa, magenta e as demais tintas conservam suas máscaras
calculadas mesmo quando aparecem apenas em letras, logotipos ou pequenos detalhes.

O campo `min_plate_coverage` permanece aceito por compatibilidade com arquivos
de configuração anteriores, mas não é usado para eliminar chapas. Isso vale
também para configurações antigas que tragam `0.004` ou outro limite de área.

A mudança corrige o descarte indevido observado na arte Moto 46: azul com
aproximadamente 0,333% da imagem, turquesa com 0,119% e magenta com 0,169% eram
zerados pelo limite anterior de 0,4%, apesar de haver detalhes visíveis dessas cores.

## Atualização 02/12/2026 — branco brilho fino e cinza aprovados

O padrão `top_white_method="rgb_fine"` analisa as seis famílias RGB da arte,
ajusta a conversão monocromática e o corte de Níveis e retira massas largas
da chapa para destacar linhas, texturas e pequenos reflexos. A densidade final
fica limitada a 80%. O refinamento vem depois da limpeza conjunta e não muda
as máscaras das demais tintas. O cálculo mantém a resolução original.

`top_white_method="rgb_adaptive"` permite comparar a chapa antes de retirar
o preenchimento; `"nnls"` usa o cálculo anterior do solver. Os controles RGB e
o ponto de branco continuam variando por arte. A conversão por famílias é uma
aproximação numérica do procedimento manual, sem chamar o filtro do Photoshop.

O cinza passa a usar os parâmetros aprovados: centro L*=50, largura 45,
limite de croma 18 constante e ganho máximo 45%. O piso de tinta é aplicado
antes do desconto de cinza no RGB, evitando descontar tinta que será zerada.

Na execução completa da Moto 46, as seis chapas cromáticas coincidiram byte
a byte com o PSD aprovado. O branco brilho teve somente 12 pixels diferentes
em 11.186.176, com diferença máxima de 2 níveis em 255. Os 21 testes passaram.

## Correção 01/12/2026 — Purple 253 (Roxo) cortando rosas/magentas

- Antes: λ=0.08 no Purple 253 em todos os matizes → o canal zerava até no magenta puro
  (Red+Blue saía sempre mais barato). Agora o λ cai para 0.02 só na faixa de matiz Lab
  285°–10° (violeta, magenta, rosas, fúcsia), com borda suave de 15°; vermelhos, carmim,
  coral e peles continuam com 0.08 (`SS4_INK_LAMBDA_HUE_RELIEF` em `models.py`).
- Chapa descartada por cobertura mínima agora tem as cores recalculadas sem ela
  (antes a tinta dela sumia daqueles pixels).
- Aplicado também no `SeparationScreen_Brasil_BETA_0.01.exe` (só os módulos `models` e `engine`
  do motor foram trocados).

## Estrutura de entrega do PSD (01/12/2026)

1. RGB (Vermelho, Verde, Azul) = **arte original** aberta no app (referência para comparar
   com as chapas). Antes era uma simulação montada das próprias chapas (ΔE ~10 da arte).
   O app guarda a arte sem transparência, então PNG transparente entra como o app a mostra.
2. **Camiseta preta**: canal spot fixo, cor 0,0,0, solidez 100%, cheio na imagem toda.
3. Chapas na ordem de prensa: Base branca, Vermelho, Azul médio, Amarelo, Rosa/magenta,
   Verde, Turquesa, Cinza, Branco brilho (`PSD_CHANNEL_NAMES` em `packages/image/psd_spot_export.py`,
   pela key da tinta; canal sem key usa o próprio nome).

No exe: `psd_spot_export`, `export_service` e, em `scf8_presenter._write_psd`, a imagem
enviada ao PSD passou de `result_document` (prova) para `active_document` (arte aberta).Nomes: gravados com o NUL final (padrão do Photoshop); antes o Photoshop cortava a
última letra de cada canal ("#1 Underbas", "Base branc").
Resolução: o PSD sai com o mesmo tamanho em pixels e o mesmo dpi da arte que entrou
(300 entra → 300 sai; 72 → 72; arte sem dpi → não grava, o Photoshop mostra 72).

## Usar

Requer Python 3.12 com `numpy`, `pillow`, `scipy`, `scikit-image`, `psd-tools`, `opencv-python`
(o ambiente do projeto já tem: `D:\novo SPN\separation_platform\.venv\Scripts\python.exe`).

```powershell
& "D:\novo SPN\separation_platform\.venv\Scripts\python.exe" separar.py arte.png
```

Gera `arte_separations.psd`, que abre no Photoshop com as chapas na janela Channels.
`--modo-antigo` usa o FAV8 adaptativo (para camiseta clara).

## Original e backups

- Projeto: `D:\novo SPN\separation_platform`
- Backups do PTE: `D:\novo SPN\separation_platform\pontos_de_trabalho\PTE_001_NOVO_MOTOR_FIEL\`
