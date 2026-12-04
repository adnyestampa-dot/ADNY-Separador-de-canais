# Separador ADNY

Aplicativo para Windows que separa artes em canais spot para simulado serigráfico
e exporta PSD para revisão no Photoshop. **Aplicativo 0.4.0 · MOTOR FINAL BETA 0.08**.

- [Baixar para Windows 64 bits](https://github.com/adnyestampa-dot/ADNY-Separador-de-canais/releases/download/v0.4.0/Separador-de-canais-Windows-x64.zip)
- [Página do projeto](https://adnyestampa-dot.github.io/ADNY-Separador-de-canais/)
- [Código-fonte desta versão](https://github.com/adnyestampa-dot/ADNY-Separador-de-canais/tree/v0.4.0)
- [Notas e arquivos da versão](https://github.com/adnyestampa-dot/ADNY-Separador-de-canais/releases/tag/v0.4.0)

## Como usar

1. Extraia **todo** o ZIP e abra `Separador de canais.exe`. Mantenha `_internal` ao lado dele.
2. Em **Arquivo > Abrir arte**, carregue a imagem; clique em **Gerar composição** para separar.
3. Para acrescentar um tom, selecione sua amostra à esquerda e clique em **Gerar**.
   O canal entra abaixo do Branco brilho, com a visualização desligada.
4. Use os olhos para comparar e arraste os canais da direita para definir sua ordem.
5. **Arquivo > Salvar PSD** exporta todos os canais gerados na ordem escolhida.
   **Limpar** retorna à tela inicial.
6. Revise os canais no Photoshop ou PhotoCraft e prepare a retícula e os registros.

Requer Windows 10/11 de 64 bits e Microsoft Edge WebView2. O aplicativo roda no
computador; o site apresenta o projeto e oferece os downloads.

## O que está no código-fonte

| Pasta | Conteúdo |
|---|---|
| `Interface/` | App Python/pywebview, interface HTML/CSS/JS, testes do fluxo e especificação PyInstaller |
| `MOTOR FINAL BETA 0.01/` | Motor atual BETA 0.08, modelos, serviços, exportador PSD, perfil e testes |
| `experiments/` | Código dos estudos históricos e avisos das dependências usadas nos ensaios |
| `docs/` | Página pública do GitHub Pages e demonstração histórica da arara |
| `scripts/` | Comando de build para Windows |
| `publicacao/` | Manifesto dos arquivos e registro da validação desta versão |

O nome histórico da pasta `MOTOR FINAL BETA 0.01` foi mantido para preservar os
caminhos do app. O motor dentro dela é BETA 0.08. Os scripts em `experiments/`
registram ensaios anteriores e podem exigir as artes e tabelas locais desses ensaios;
não são dependências para executar ou reconstruir o aplicativo atual.

## Separação atual

As seis cores padrão usam o ajuste em **RGB linear** aprovado no teste 09, com LUT
33³ interpolada e transições sem piso cromático de 3%. Base branca e cinza preservam
o método aprovado; Branco brilho usa a captura equilibrada de realces fracos.
As cores de apresentação e do PSD usam os RGB da tabela ROANTONE do projeto.

Há oito tons opcionais: LJ802/LJ902, AM010/LJ700, AZ104/AZ700 e AMF404/LJ703.
Eles são extraídos individualmente da arte original, sem recalcular as chapas já
geradas. O mesmo tom não é duplicado. A ordem manual vale na prévia e no PSD;
Camiseta preta permanece como fundo. Os canais ocultos na prévia também são salvos.

## Executar a partir do código

Use Python 3.12 de 64 bits no Windows. Na raiz do repositório:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Interface/app.py
```

## Testar e reconstruir

```powershell
$env:PYTHONPATH = (Resolve-Path 'MOTOR FINAL BETA 0.01').Path
.\.venv\Scripts\python.exe -B -m unittest discover -s 'MOTOR FINAL BETA 0.01/tests' -v
.\.venv\Scripts\python.exe -B -m unittest discover -s Interface/tests -v
.\scripts\build_windows.ps1 -Python (Resolve-Path '.venv/Scripts/python.exe').Path
```

O build sai em `dist/Separador de canais/`. Distribua o executável junto com
`_internal`; somente o EXE não contém todas as bibliotecas necessárias.

## Validação publicada

Passaram **40 testes do motor e 11 do fluxo**, além do ensaio de arraste da interface.
O executável empacotado gerou os oito tons opcionais e um PSD com ordem modificada.
O PSD padrão da moto original, em 2731 × 4096 pixels, permaneceu idêntico à BETA 0.07.
A conferência dos oito canais opcionais foi feita também na moto reduzida a 720 × 1080.

Os ZIPs e seus SHA-256 ficam em [Releases](https://github.com/adnyestampa-dot/ADNY-Separador-de-canais/releases/tag/v0.4.0).
