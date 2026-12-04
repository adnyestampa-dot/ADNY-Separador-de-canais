# BETA 0.05 — captura de cores em RGB linear

Lucas escolheu o teste 09 como o melhor resultado visual na Moto 46 e pediu sua
incorporação ao motor e ao aplicativo. A BETA 0.05 passa a usar essa metodologia
nas seis chapas cromáticas. O teste 01 continua guardado como alternativa.

## Cópia anterior

Antes da primeira alteração, foram copiados o motor, a interface, o aplicativo
com suas dependências e o README. O backup contém 403 arquivos e 263.622.746 bytes.
Os hashes das cópias foram comparados aos arquivos de origem.

[Backup da BETA 0.04](../Backups/Motor%20BETA%200.04%20-%20antes%20RGB%20linear%20-%2004-12-2026%2013-28-56/)
e [manifesto dos arquivos](../Backups/Motor%20BETA%200.04%20-%20antes%20RGB%20linear%20-%2004-12-2026%2013-28-56/Manifesto%20do%20backup.json).

## Comportamento incorporado

- A transferência sRGB por partes converte o resíduo e as referências de tinta
  para RGB linear antes do ajuste não negativo com 400 iterações FISTA.
- Permanecem os ganhos, as penalidades e as faixas suaves de matiz da receita.
  O ganho precede o portão de matiz e o limite final de densidade.
- Uma tabela 33 × 33 × 33 é calculada pelo motor e interpolada por pixel.
  Não há consulta aos arquivos de experimentos nem ao pacote Colour.
- As cores não recebem o piso global de 3%, descarte por área ou limpeza espacial
  posterior que apague caudas ou pequenos detalhes. Bordas nítidas são mantidas.
- A distância à camiseta e o alfa são aplicados por pixel. O suporte do preto
  segue o mesmo comportamento do teste 09.
- A exportação arredonda somente as seis cores ao byte mais próximo. Assim,
  resíduos numéricos não viram uma tinta de 1/255, e densidades reais baixas permanecem.
  Essa política acompanha o canal pela conversão e pela cópia feita ao exportar.

O cálculo aprovado da base branca, do cinza e do branco brilho continua passando
pelo pipeline anterior. As seis cores são substituídas depois dessa etapa, conforme
o ensaio selecionado. O cinza auxiliar mantém seu piso antes de ser descontado do
RGB codificado. Isso conserva a ordem de operações da referência.

`SimProcessConfig.color_method` é serializado e aceita `rgb_linear` (padrão) ou
`srgb` (rota anterior para diagnóstico). O app define `rgb_linear` explicitamente.
O modo FAV8 adaptativo continua separado do modo `sim_process`.

## Conferência

A tabela nova coincidiu exatamente com os 215.622 valores da tabela congelada
do teste 09. Passaram 28 testes, incluindo transição com densidades abaixo de 3%,
borda nítida, detalhe de um pixel, alfa e exportação pelo serviço usado pelo app.

O resultado do teste completo do executável e a comparação dos 13 canais da moto
ficam em [Verificação PSD do app](../build/integracao_rgb_linear_2026-12-04/Verificacao%20PSD%20do%20app.json).
O [PSD gerado pelo app](../output/Moto%20-%20Motor%20BETA%200.05%20RGB%20linear.psd)
permite repetir a inspeção no Photoshop.

O autoteste oculto foi ajustado para registrar os eventos sem avaliar JavaScript
em uma janela que não dispara o evento de exibição do WebView2. Ele também aguarda
o término da separação e tem prazo para concluir o salvamento. A comunicação da
janela normal foi mantida.

O método usa a transferência sRGB do ensaio escolhido. Não foi adicionada uma
calibração física de tintas, tecido ou ganho de ponto.

## Restaurar a versão anterior

Com o app fechado, restaurar do backup as pastas `MOTOR FINAL BETA 0.01`,
`Interface` e `Separador de canais` em conjunto. O manifesto permite conferir
os arquivos anteriores; a pesquisa e os PSDs comparativos continuam preservados.

## Resultado da instalação

O executável foi substituído no mesmo caminho do app. Os 322 arquivos da instalação
coincidem com o build validado. Somente o executável precisou ser trocado; as
dependências permaneceram idênticas.

O próprio app abriu a Moto 46, separou e salvou o PSD. O arquivo completo é
idêntico byte a byte ao teste 09, incluindo RGB, dez canais spot, nomes, solidez
e resolução. SHA-256 do PSD: `dc66e3074cf3dec06f50d73bb5c84609132d593ddae046a5060dfc4a74b68689`.

SHA-256 do executável instalado: `4ed3cfafd96f4ff3f917df3f97eeeae185cbda81020a66b139f5bd94e5fa1c99`.

[Manifesto da instalação](../build/integracao_rgb_linear_2026-12-04/Instalacao%20verificada.json).
