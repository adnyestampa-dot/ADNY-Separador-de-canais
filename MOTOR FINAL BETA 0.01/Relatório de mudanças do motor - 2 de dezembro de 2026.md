# Relatório de mudanças do motor — 2 de dezembro de 2026

O motor e o aplicativo estão atualizados para a **BETA 0.04**, com a base
branca, o branco brilho fino e o cinza aprovados por Lucas. A correção que
preserva as cores em detalhes pequenos também está incorporada. Esse é o
conjunto aprovado para o modo de nove chapas fixas (`sim_process`).

## Atualização aprovada em 2 de dezembro de 2026

| Componente | Comportamento anterior | Comportamento atual aprovado |
| --- | --- | --- |
| Base branca | Curva do maior componente RGB, com corte dos tons escuros e teto de 75% | Luminosidade Lab com perfil ICC e Screen uma vez no canal spot invertido; densidade L², com transparência |
| Branco brilho | A extração mantinha preenchimentos amplos nas áreas claras | Conversão RGB adaptativa e extração dos realces finos, linhas e texturas; limite de densidade de 80% |
| Cinza | Faixa tonal e limite de croma amplos, com presença indevida em claros e cores | Centro L*=50, largura 45, croma máximo 18 constante e ganho de 45%; piso aplicado antes do desconto no RGB |
| Cores em detalhes | O filtro de cobertura eliminava chapas abaixo de 0,4% da tela | As máscaras calculadas são preservadas sem descarte global por porcentagem de área |

Uma cor identificada pelo cálculo precisa continuar na separação mesmo
quando aparece somente em uma letra, adesivo, logotipo ou detalhe do capacete.
Ocupar menos de 1% da imagem não é motivo para eliminar a chapa. O campo
antigo `min_plate_coverage` permanece aceito por compatibilidade, mas não
descarta mais canais, inclusive quando uma configuração anterior contém
um limite maior que zero.

Os controles de conversão RGB e o corte de Níveis do branco brilho variam
conforme a arte. O método fino aprovado é o padrão; os valores particulares
usados na moto não foram transformados em um preset fixo para todas as imagens.
A base branca continua com o método Lab e Screen já validado.

A atualização foi aplicada ao código e ao executável
`Separador de canais/Separador de canais.exe`. Passaram 21 testes e a
conferência completa da Moto 46. Na comparação com o PSD aprovado, as seis
chapas de cor ficaram idênticas byte a byte. As diferenças residuais dos
brancos e do cinza, os métodos e os backups estão detalhados nas seções seguintes.

## Como a base branca era separada

O método anterior usava o maior componente RGB de cada pixel, sem extrair o
canal de luminosidade Lab. Com RGB normalizado de 0 a 1:

```text
V = máximo(R, G, B)
rampa = limitar((V − 0,20) / (0,95 − 0,20), entre 0 e 1)
densidade = 0,75 × rampa^1,3
```

Depois o motor aplicava a supressão de cores próximas ao fundo da camiseta,
o recuo configurado e a transparência. A limpeza conjunta vinha em seguida.
No padrão do aplicativo, o recuo era zero pixels e o fundo era preto.

As consequências desse cálculo eram:

- A base ficava zerada quando todos os componentes RGB estavam em 51/255 ou abaixo.
- O teto de densidade era 75%, atingido quando algum componente chegava a aproximadamente 243/255.
- Vermelho puro, verde puro, azul puro e branco puro podiam receber a mesma base de 75%.
- A curva reduzia bastante a presença da base nos tons escuros.

Na comparação visual apresentada por Lucas, a base do motor tinha transições
mais cortadas no cabelo, no chapéu e na roupa do que a referência manual.

## Como a base branca é separada agora

O novo método reproduz a lógica aprovada no teste: **RGB → Lab → luminosidade
L → Screen uma vez a 100%**.

1. A conversão considera o perfil ICC embutido na arte. Na ausência de perfil,
   considera sRGB. A luminosidade é obtida em Lab D50, com intenção colorimétrica relativa.
2. O canal L é calculado em 8 bits, na resolução original, e normalizado de 0 a 1.
3. A aplicação de Screen considera a polaridade do canal spot: zero significa
   tinta cheia e 255 significa ausência de tinta.
4. A densidade é multiplicada pela transparência uma única vez.
5. O recuo configurado e a limpeza conjunta continuam no processamento.

A equivalência matemática usada no teste e no motor é:

```text
L = luminosidade Lab normalizada
C = 1 − L                         # valor do canal spot antes do Screen
Screen(C, C) = 1 − (1 − C)²
densidade de tinta = 1 − Screen(C, C) = L²
densidade final antes da limpeza = L² × alpha
```

Essa fórmula preserva preto sem tinta e branco pleno com até 100% de densidade.
Os valores intermediários são reduzidos progressivamente pelo Screen. O novo
método dispensa o corte RGB de 20%, o teto de 75% e o gamma 1,3 da curva anterior.
A supressão por proximidade ao fundo, usada nas tintas coloridas, também não é
aplicada à nova base: o comportamento dela segue a luminosidade e a transparência.

Os percentuais de densidade da máscara são diferentes da solidez de exibição
do PSD, que continua em 100% para os canais spot.

## Comparação dos métodos

| Critério | Método anterior | Método atual aprovado |
| --- | --- | --- |
| Informação de origem | Maior componente RGB | Luminosidade L do Lab com perfil ICC |
| Curva principal | Rampa com gamma 1,3 | Screen uma vez, equivalente a L² em densidade |
| Corte inicial | V ≤ 0,20 | Sem esse corte RGB |
| Densidade máxima antes do alfa | 75% | 100% |
| Transparência | Multiplicada à chapa | Multiplicada à chapa uma vez |
| Resolução | Original | Original |
| Limpeza conjunta | Aplicada após a separação | Aplicada após a separação |
| Identificador de configuração | `rgb_curve` | `lab_screen`, novo padrão |

## Validação com a arte aprovada

A referência foi `aula-23-imagem-pirata.jpg`, com **4018 × 6142 pixels**, **300 dpi**
e perfil **Adobe RGB (1998)**. O PSD de teste tinha a arte RGB original, o canal
Camiseta preta e as nove chapas spot.

O motor atualizado foi executado novamente, sem substituição temporária de
funções. Os pixels exportáveis de todas as nove chapas coincidiram, byte a byte,
com os canais do PSD aprovado. Isso inclui a base branca e o branco brilho
existente. A limpeza conjunta permaneceu ativa e não removeu componentes nessa arte.

| Medida na arte completa, incluindo o fundo | Base anterior | Base aprovada |
| --- | ---: | ---: |
| Densidade média da máscara | 10,2754% | 10,4369% |
| Maior densidade encontrada | 75% | 100% |

Essas médias descrevem a máscara desta imagem; não medem cobertura física de
tinta nem estabelecem um ganho fixo para outras artes.

Também passaram oito testes automatizados: comportamento de preto, branco e
tons escuros; luminosidade de cores saturadas; preservação das demais chapas
antes da limpeza; disponibilidade da curva anterior; transparência; leitura de
perfil ICC por imagem e caminho; erro de perfil inválido; e configuração.

Para identificar a referência aprovada:

```text
Arquivo: Nova Base Branca.psd
SHA-256: 6b581d1479ab07f0097c6553f52dfba7344ab836cb1201060b86e4287232edaa
```

## Local da alteração e comparação futura

A implementação está em `packages/skills/fav8_plus/engine.py`, e a escolha do
método está em `SimProcessConfig`, em `models.py`. O aplicativo e o comando
`separar.py` usam o novo padrão quando o modo `sim_process` está habilitado.

Para uma comparação controlada, `underbase_method="rgb_curve"` restaura o
cálculo anterior dentro desse modo. O modo FAV8 adaptativo, chamado por
`--modo-antigo`, é um caminho separado e mantém sua própria base.

O aplicativo Windows foi reconstruído com o novo motor e instalado em
`Separador de canais/Separador de canais.exe`, na raiz do projeto. O pacote
foi conferido quanto à versão BETA 0.02, ao cálculo Lab/Screen, à biblioteca
de gerenciamento de cores e aos arquivos necessários à interface.

A versão anterior do aplicativo foi preservada em
`build/base_branca_2026-12-02/anterior/Separador de canais/`. O nome da pasta
de código `MOTOR FINAL BETA 0.01` foi mantido para preservar os caminhos usados
pelo aplicativo. A revisão BETA 0.03 acrescenta a correção de preservação de detalhes.

## Primeira validação do branco brilho

A primeira referência aprovada foi o branco brilho do arquivo
`Novo Branco Brilho.psd`. O método foi usado inicialmente nos PSDs de teste.
A integração permanente ocorre na BETA 0.04, com o refinamento fino aprovado
depois na Moto 46, descrito ao final deste relatório.

A referência manual explicada por Lucas é manter a arte em RGB, ajustar
Preto e branco pelas seis famílias de cor, copiar um canal RGB do resultado,
transformá-lo em branco spot, corrigir sua polaridade e limpar excessos com Níveis.

Os seis controles variam conforme a arte e a intensidade pretendida. Os valores
negativos mostrados nos prints são exemplos. Em Níveis, o exemplo final foi
entrada **0 / 1 / 239**, com saída **0 / 255**; o ponto de branco pode variar
normalmente de **210 a 254**, conforme o histograma.

O critério proposto para os próximos testes é analisar o potencial de realces:
preservar mais quando a arte tiver mais branco brilho útil e restringir mais
quando a intenção for um brilho discreto. A análise deve considerar intensidade,
neutralidade e distribuição, preservando também realces pequenos importantes.
Na pirata, o teste numérico utilizou análise adaptativa por família de cor e
Níveis com ponto de branco 226. A aprovação desse PSD não transforma seus
valores particulares em um preset fixo para todas as imagens.

## Preservação das cores dos detalhes

Lucas determinou que a área ocupada por uma cor não pode justificar o
descarte da chapa. Detalhes de capacete, adesivos, logotipos e letras precisam
conservar a participação das tintas que o cálculo encontrar.

No PSD de teste da Moto 46, o motor calculou densidades de até aproximadamente
80% para azul e 83% para turquesa, mas eliminou essas chapas na etapa seguinte:
o critério anterior exigia pelo menos 0,4% da tela com densidade acima de 8%.
A tela tem 11.186.176 pixels, portanto esse filtro exigia pelo menos 44.745 pixels.

| Canal antes do descarte, no teste com cinza corrigido | Pixels acima de 8% | Área da tela |
| --- | ---: | ---: |
| Azul médio | 37.233 | 0,332848% |
| Turquesa | 13.316 | 0,119040% |
| Rosa/magenta | 18.939 | 0,169307% |

O problema também foi reproduzido com o cinza original. A causa principal era
o filtro de área, que incluía o fundo preto no denominador.

Na BETA 0.03, o motor calcula as chapas e conserva suas máscaras sem esse
descarte global e sem recalcular a separação excluindo tintas por área pequena.
`min_plate_coverage` fica somente para compatibilidade de leitura e não zera
canais, inclusive quando uma configuração antiga contém um valor maior que zero.

Passaram 12 testes automatizados, incluindo quatro regressões de detalhes:
azul, turquesa e magenta em áreas menores que 0,4%; preservação da densidade ao
adicionar fundo preto; compatibilidade com o limite antigo salvo; e ausência
de azul/turquesa em uma amostra vermelha em que o cálculo não atribui essas tintas.

Na atualização BETA 0.03, o executável foi reconstruído. A versão
anterior, BETA 0.02, ficou preservada em
`build/detalhes_moto_2026-12-02/anterior/Separador de canais/`.

Foi gerado `Moto 46 - Cores e Detalhes Preservados.psd`, com 2731 × 4096 pixels
e 300 dpi. Os canais azul, turquesa e rosa/magenta foram conferidos e têm tinta,
apesar de cada um ocupar menos de 0,4% da tela. As máscaras de Base branca,
Cinza e Branco brilho foram preservadas byte a byte do PSD de referência
`Moto 46 - Teste Cinza Corrigido.psd`, para manter a comparação controlada.

## Branco brilho fino aprovado e incorporado — BETA 0.04

Na Moto 46, Lucas identificou que o primeiro branco brilho estava pesado e
preenchia áreas largas do macacão. A aprovação seguinte foi do arquivo
`Moto 46 - Branco Brilho Fino.psd`, com realces mais discretos e concentrados
nos detalhes. Essa revisão passa a ser o padrão do motor `sim_process`.

Antes, a chapa do motor instalado vinha do solver de mistura de tintas. Os
PSDs experimentais já usavam a conversão RGB adaptativa por seis famílias,
mas ela ainda mantinha grandes superfícies claras como preenchimento de brilho.

Agora o procedimento completo é:

1. Analisar uma amostra da arte para estimar seis controles negativos das
   famílias RGB e o ponto de branco de Níveis, entre 210 e 254. Esses valores
   continuam variáveis por arte; não são um preset fixo da moto.
2. Calcular a chapa monocromática na resolução original, quantizar em 8 bits,
   aplicar Níveis no sentido do canal spot e aplicar a transparência.
3. Executar a limpeza conjunta com essa chapa. Assim, a retirada posterior de
   preenchimento do branco brilho não muda a limpeza da base, do cinza e das cores.
4. Extrair cristas, linhas e pequenos realces pela diferença entre a chapa e
   duas aberturas morfológicas elípticas. Para lado maior de 4096 pixels, os
   raios são 4 e 9 pixels; outras resoluções usam escala proporcional.
5. Combinar o detalhe fino e o médio com proteção tonal dos realces, piso de
   3% e limite de densidade de 80%. O resultado não acrescenta brilho onde
   não havia tinta na chapa de origem.

Essa etapa retira preenchimento amplo; não é somente uma redução uniforme
da opacidade. A conversão por seis famílias é uma aproximação numérica do
procedimento manual de Lucas, e não uma execução do filtro nativo do Photoshop.

O padrão é `top_white_method="rgb_fine"`. Para diagnóstico,
`"rgb_adaptive"` conserva a chapa antes do refinamento espacial e `"nnls"`
conserva a extração anterior do solver. A presença da tinta branca no solver
continua necessária ao cálculo das cores; sua máscara de impressão é
substituída pela nova extração, sem recalcular as cores para absorver o brilho retirado.

### Cinza aprovado no mesmo conjunto

Os parâmetros usados no teste de cinza aprovado também passam ao padrão:
centro de luminosidade 50, largura 45, limite de croma 18 constante,
inclinação de croma zero e ganho de 45%. O piso de tinta é aplicado antes
do desconto do cinza no RGB. A remoção do descarte global por área da
BETA 0.03 continua ativa para todas as chapas.

### Conferência da integração

Foi executado o motor permanente, pelo adaptador e pelo preset real do
aplicativo, sobre a Moto 46 completa: 2731 × 4096 pixels, 300 dpi. Não foram
usados patches de funções nem cópia de canais de referência para formar a saída.
O PSD foi reaberto e conferido quanto ao RGB original, às dez chapas spot,
à solidez de 100%, à resolução e aos pixels exportados de todas as máscaras.

| Comparação com o PSD de branco brilho fino aprovado | Resultado |
| --- | --- |
| RGB, Camiseta preta e seis chapas cromáticas | Idênticos byte a byte |
| Branco brilho | 12 pixels diferentes; diferença máxima de 2 níveis em 255 |
| Base branca | 439 pixels diferentes; diferença máxima de 5 níveis em 255 |
| Cinza | 3 pixels diferentes; diferença máxima de 9 níveis em 255 |

Os arquivos de teste anteriores congelavam base e cinza de referências
anteriores à restauração das cores. A execução integrada usa a limpeza
conjunta do conjunto completo. As diferenças residuais de baixa densidade
não representam troca do método de base ou do cinza aprovado.

Na moto, a área do branco brilho com densidade acima de 8% caiu de
20,9683% para 3,9552% da tela. A densidade média caiu de 9,8810% para
1,2966%, e a máxima passou a 80%. Essas medidas descrevem essa arte,
sem estabelecer cobertura física de tinta para outras imagens.

Passaram 21 testes: base branca, transparência e ICC; cores pequenas;
cinza neutro e desconto coerente com o piso; retirada de massas planas;
preservação de linhas e pequenos reflexos; proteção das outras chapas;
análise variável por arte; polaridade/quantização spot e configuração.

A implementação do brilho está em `packages/skills/fav8_plus/highlights.py`
e sua integração em `engine.py`. A conferência integral ficou registrada em
`build/brilho_fino_integracao_2026-12-02/verificacao_motor.json`.

O aplicativo Windows foi reconstruído e instalado em
`Separador de canais/Separador de canais.exe`, com motor BETA 0.04. O código
empacotado foi conferido quanto aos padrões de base, brilho e cinza; a função
de refinamento extraída do executável foi executada com massas planas,
traço estreito e pequeno ponto de brilho. OpenCV, gerenciamento de cores,
interface e perfil de ajuste estão incluídos. A janela do aplicativo não foi
aberta nesta conferência.

A versão anterior, BETA 0.03, está preservada em
`build/brilho_fino_integracao_2026-12-02/anterior/Separador de canais/`.
O registro do pacote ficou em
`build/brilho_fino_integracao_2026-12-02/verificacao_pacote.json`.
