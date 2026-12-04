# Separador ADNY — interface

App de Windows 10/11 com a tela em **HTML/CSS/JS**, mostrada numa janela própria pelo
**WebView2** (via `pywebview`). Não abre navegador nem precisa de servidor ou internet.
Usa o motor de `..\MOTOR FINAL BETA 0.01` (separação + gerador de PSD).
O exe pronto fica em `..\Separador de canais\Separador de canais.exe`.

Motor atual: **BETA 0.08**, usando por padrão o RGB linear do teste 09.
As seis cores usam interpolação contínua 33³; base branca e cinza conservam a
referência aprovada. Branco brilho usa `rgb_balanced` para captar mais realces fracos.
As cores das barras, da composição e dos canais spot do PSD usam a paleta ROANTONE;
essa cor de saída não altera a captura nem os nomes dos canais.
O executável inclui o motor, portanto precisa
ser reconstruído quando o código do motor é atualizado.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `app.py` | Abre a janela, diálogos de Abrir/Salvar, roda o motor, prepara as camadas dos canais e salva o PSD |
| `web/index.html` | Estrutura da tela |
| `web/estilo.css` | Visual (cards, barras dos canais, retícula CMYK de fundo, barra de status) |
| `web/app.js` | Monta a imagem gerada (camadas empilhadas na ordem de impressão), zoom/arrasto e lista de canais |
| `web/CREDITOS.md` | Referências do Uiverse usadas no visual (licença MIT) |
| `separador_canais.spec` | Build do exe (PyInstaller) |

## Tela

- **Barra superior:** menu Arquivo → Abrir arte (Ctrl+O), Salvar PSD (Ctrl+S).
- **Gerar composição:** botão ao lado de Arquivo. Abrir uma arte mostra somente
  a original; o motor só é chamado ao clicar nesse botão.
- **Limpar:** botão ao lado de Gerar composição. Remove a arte, a composição,
  os canais, as informações e o zoom da sessão, retornando à tela inicial.
  Um resultado pendente de uma geração anterior não pode restaurar o trabalho limpo.
- **Menu esquerdo — Tons individuais:** oito amostras agrupadas em pares
  (Marrons, Laranjas, Azuis e Pele), com nome e código ROANTONE. Selecione um tom e
  clique em **Gerar**. Requer composição gerada; não roda automaticamente e não
  duplica um tom já acrescentado. O novo canal entra abaixo do Branco brilho com
  o olho desligado. Os demais canais e suas visibilidades são preservados.
- **Centro:** card da imagem original e card da imagem gerada. Roda do mouse = zoom nas duas
  juntas, arrastar = mover, duplo clique ou Ctrl+0 = enquadrar.
- **Menu direito — Canais:** Camiseta preta + 9 chapas, cada uma numa barra na cor da tinta,
  com miniatura, cobertura (%) e o olho para mostrar/ocultar. Sem a Camiseta preta o fundo
  fica transparente (xadrez).
  Arraste um canal para cima/baixo para mudar a ordem, inclusive as chapas padrão;
  a prévia e o PSD usam essa ordem. Camiseta preta continua fixa como fundo.
  O puxador aceita também Alt + seta para cima/baixo pelo teclado.
- **Barra de status:** mensagens, barra de carregamento e dados da arte
  (largura × altura em px, dpi, tamanho em cm e tamanho do arquivo).

A imagem gerada na tela usa no máximo 2400 px no lado maior (para ligar/desligar canais na
hora); o PSD sai sempre na resolução cheia e com o dpi da arte, com todas as chapas.

## Regras

- Todo o front em português do Brasil, primeira letra maiúscula e o resto minúsculo.
- Parâmetros do motor: `PARAMETROS_MOTOR` em `app.py` (mesmo preset do app anterior).
- Captura cromática atual: `sim_process.color_method="rgb_linear"`.

## Rodar e gerar o exe

```powershell
& "D:\novo SPN\separation_platform\.venv\Scripts\python.exe" app.py
```

```powershell
& "D:\novo SPN\separation_platform\.venv\Scripts\pyinstaller.exe" --noconfirm --distpath .. separador_canais.spec
```

Requer `pywebview` (instala `pythonnet`) além das bibliotecas do motor.
Autoteste do exe: defina `SEPARADOR_AUTOTESTE_PSD=<saida.psd>` e rode o exe com o caminho da
arte; ele abre (janela oculta), verifica que não houve geração automática, chama Gerar,
salva, limpa a sessão e fecha, registrando os passos em `<saida.psd>.log`.
`SEPARADOR_AUTOTESTE_TONS=LJ802,LJ902,AM010,LJ700,AZ104,AZ700,AMF404,LJ703`
inclui os oito tons no ensaio, verifica que começaram ocultos e muda a ordem
antes de salvar. Não muda o fluxo da janela normal.

Testes do fluxo: `python -B -m unittest discover -s tests -v`, dentro de `Interface`.
