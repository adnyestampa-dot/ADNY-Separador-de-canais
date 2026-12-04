"""Catálogo e conferência final dos dez arquivos comparativos."""
from pathlib import Path
import sys,json,hashlib,html,csv,io,base64,re,gc,os
from urllib.parse import quote
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from psd_tools.psd import PSD
from psd_tools.constants import Resource
from preparar_base import ROOT,OUT,CACHE,SOURCE,sha

def main():
 sys.stdout.reconfigure(encoding='utf-8')
 entries=[json.loads((CACHE/f'teste_{i:02}.json').read_text(encoding='utf-8')) for i in range(10)]
 assessment_file=OUT/'Avaliacao do usuario.json'
 assessment=json.loads(assessment_file.read_text(encoding='utf-8')) if assessment_file.exists() else None
 repos=json.loads((ROOT/'build/pesquisa_separacao_cores_2026-12-02/inventario_fontes_codigo.json').read_text(encoding='utf-8'))
 repo_meta={r['repo']:r for r in repos}
 source=Image.open(SOURCE).convert('RGB');source.resize((720,1080),Image.Resampling.LANCZOS).save(OUT/'previas/original.jpg',quality=94)
 regions={'250':(2000,790,2440,1100),'capacete':(1100,700,1780,1410),'logo':(1750,1820,2390,2300),'perna':(1960,2530,2470,2910)}
 for name,box in regions.items():source.crop(box).save(OUT/f'previas/original-{name}.png')
 baselines=None;files=[]
 for entry in entries:
  path=OUT/entry['file'];assert path.exists() and sha(path)==entry['output_sha256']
  if entry['repo']:
   info=repo_meta[entry['repo']];entry['repository_commit']=info['head']['sha'];entry['repository_url']=f"https://github.com/{entry['repo']}/tree/{info['head']['sha']}"
  with path.open('rb') as f:psd=PSD.read(f)
  data=psd.image_data.get_data(psd.header)
  if baselines is None:baselines={i:hashlib.sha256(data[i]).hexdigest() for i in [0,1,2,3,4,11,12]}
  assert all(hashlib.sha256(data[i]).hexdigest()==h for i,h in baselines.items())
  assert psd.header.channels==13 and psd.header.width==2731 and psd.header.height==4096 and psd.header.depth==8
  files.append(dict(file=entry['file'],sha256=sha(path),fixed_planes_verified=True,bytes=path.stat().st_size))
  del psd,data;gc.collect()
 assert len(set(e['output_sha256'] for e in entries))==10
 protected=json.loads((CACHE/'hashes_antes.json').read_text(encoding='utf-8'))
 assert all(sha(Path(p))==h for p,h in protected.items())
 manifest=dict(date='2026-12-04',source=str(SOURCE),source_sha256=sha(SOURCE),total_psd=10,total_repositories=9,dimensions=[2731,4096],dpi=300,psd_channels=13,spot_channels=10,spot_solidity=100,protected_plane_indices=[0,1,2,3,4,11,12],preserved='RGB original, camiseta preta, base branca, cinza e branco brilho idênticos byte a byte em todos os PSDs.',installed_motor_modified=False,controlled_source_files_unchanged=9,
  interpretation='Projeções experimentais: R1 executa núcleo real adaptado; R5 usa Color.R real mais inversão própria; demais rotas são adaptações/conceitos identificados e não execução integral dos repositórios. Mixbox não executado nem reproduzido.',
  shared_controls='Mesma paleta/nome/ordem/solidez e resolução. Variantes contínuas em grade interpolada 33³, sem piso global de 3%, com suporte preto do motor. Canais experimentais arredondados ao byte mais próximo para não converter resíduos numéricos em tinta; controle 00 mantém a exportação nativa. Essas condições comuns são fatores adicionais: não é uma ablação causal de um parâmetro único.',
  comparison_limits='Prévia dos spots é composição simplificada por ordem e opacidade. Prévia aditiva usa a mesma fórmula e cores de prévia do motor para todas as variantes. Nenhuma é prova física calibrada. R6 e R7 são comparações espaciais/reticuladas; não comparar seu salto pixel a pixel ao de mapas contínuos como uma classificação de qualidade.',entries=entries,verified_files=files)
 if assessment:manifest['user_assessment']=assessment
 (OUT/'Manifesto dos testes.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 with (OUT/'Medidas por canal.csv').open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.writer(f,delimiter=';');writer.writerow(['teste','repositorio','canal','pixels_ativos','area_ativa_percent','max_percent','media_ativa_percent','pixels_positivos_abaixo_3_percent','pixels_solidos','pixels_alterados_vs_base','media_alteracao_pp','p99_salto_amostra_pp','par_conhecido_valor_1','par_conhecido_valor_2'])
  for e in entries:
   for k,v in e['channels'].items():
    writer.writerow([e['id'],e['repo'] or 'motor nativo',k,v['positive_pixels'],v['positive_percent_image'],v['max_percent'],v['mean_positive_percent'],v['positive_below_3_percent_pixels'],v['solid_pixels'],v['changed_pixels_vs_base'],v['mean_abs_change_pp'],v['sample_smooth_p99_jump_pp'],*v['known_pairs_percent'][0]])
 # Conferência visual geral: a montagem dos mesmos canais spot, sem RGB original sobreposto.
 thumbw,thumbh=300,450;margin=18;head=52;cols=5;rows=2
 sheet=Image.new('RGB',(cols*(thumbw+margin)+margin,rows*(thumbh+head+margin)+margin),'#e7edf1');draw=ImageDraw.Draw(sheet)
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',14)
 for e in entries:
  i=e['id'];x=margin+(i%cols)*(thumbw+margin);y=margin+(i//cols)*(thumbh+head+margin)
  im=Image.open(OUT/f'previas/{i:02}-spot.jpg').resize((thumbw,thumbh))
  name=e['name'];words=name.split();line='';lines=[]
  for word in words:
   if draw.textlength(line+' '+word,font=font)>thumbw-4:lines.append(line);line=word
   else:line=(line+' '+word).strip()
  lines.append(line)
  draw.text((x,y),f'{i:02} - '+lines[0],font=font,fill='#19384c')
  if len(lines)>1:draw.text((x,y+19),lines[1],font=font,fill='#19384c')
  sheet.paste(im,(x,y+head))
 sheet.save(OUT/'Comparativo geral.png')
 # Catálogo portátil: sem rede, sem dependências, referências de repositórios por commit.
 def esc(s):return html.escape(str(s))
 cards=[]
 for e in entries:
  r=f'<a href="{esc(e["repository_url"])}" target="_blank" rel="noopener">{esc(e["repo"])}</a>' if e['repo'] else 'Motor nativo BETA 0.04'
  c=e['channels']['red_032'];pair=c['known_pairs_percent'][0]
  cards.append(f'''<article id="teste-{e['id']}"><div class="tag">{e['id']:02} / {esc(e['kind'])}</div><h3>{esc(e['name'])}</h3><img loading="lazy" class="thumb" src="previas/{e['id']:02}-spot.jpg" alt="Montagem dos canais spot"><div class="copy"><p>{r}</p><p><b>Ideia:</b> {esc(e['idea'])}</p><p><b>Executado:</b> {esc(e['implementation'])}</p><p class="limit"><b>Limite:</b> {esc(e['limits'])}</p><p class="metric">Par conhecido do vermelho: {pair[0]:.2f}% → {pair[1]:.2f}%<br>Área positiva do vermelho: {c['positive_percent_image']:.2f}% da imagem</p><a class="button" href="{quote(e['file'])}">Abrir PSD {e['id']:02}</a></div></article>''')
 options='<option value="original">Arte RGB original</option>'+''.join(f'<option value="{e["id"]}">{e["id"]:02} - {esc(e["name"])}</option>' for e in entries)
 data=json.dumps([dict(id=e['id'],name=e['name'],kind=e['kind'],file=e['file']) for e in entries],ensure_ascii=False)
 text='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Moto - 10 testes de separação</title><style>
*{box-sizing:border-box}body{font:16px/1.6 "Segoe UI",Arial,sans-serif;color:#1b394c;background:#edf2f5;margin:0}header{background:#17354a;color:white;padding:35px max(5vw,24px)}header h1{font-size:32px;line-height:1.2;margin:8px 0}header p{max-width:1050px;color:#d8e5ec}header .meta{font-size:13px;letter-spacing:.6px;color:#a8dce0}main{max-width:1500px;margin:auto;padding:24px}section{background:white;border-radius:10px;padding:28px;margin:0 0 25px}h2{margin-top:0;font-size:25px}h3{line-height:1.3}aside{padding:15px 20px;background:#edf7f7;border-left:4px solid #14818b;margin:20px 0}.compare{display:grid;grid-template-columns:1fr 1fr;gap:20px}.pane img{display:block;width:100%;max-height:78vh;object-fit:contain;background:#101419}.pane p{margin:5px 0;color:#667e8c}.controls{display:flex;gap:12px;flex-wrap:wrap;margin:15px 0}select{padding:10px;border:1px solid #b8ced7;border-radius:6px;max-width:100%;font:inherit}.pane select{width:100%;margin-bottom:10px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}article{border:1px solid #d5e2e8;border-radius:9px;overflow:hidden;background:white}article h3{padding:0 18px;font-size:20px;min-height:52px}.tag{padding:13px 18px 0;color:#087b85;font-size:12px;font-weight:700;text-transform:uppercase}.thumb{display:block;width:100%;max-height:490px;object-fit:contain;background:black}.copy{padding:18px;font-size:14px}.copy p{margin-top:0}.limit{background:#f4f7f9;border-radius:5px;padding:12px}.metric{color:#607d8c;font-size:12px}.button{display:inline-block;background:#137e88;color:white;text-decoration:none;padding:9px 15px;border-radius:6px}a{color:#087d88;text-underline-offset:3px}.small{font-size:13px;color:#657e8c}.quick{display:flex;gap:14px;flex-wrap:wrap}footer{max-width:1500px;margin:20px auto;padding:0 24px 35px;color:#607d8c;font-size:13px}@media(max-width:1000px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:650px){.grid,.compare{grid-template-columns:1fr}main{padding:12px}section{padding:18px}header h1{font-size:25px}}
</style></head><body><header><div class="meta">ADONAY / ENSAIO COMPARATIVO / 04.12.2026</div><h1>Uma moto, dez PSDs para comparar</h1><p>Controle original + nove projeções relacionadas aos repositórios da pesquisa. Mesma arte de 2731 × 4096 px, 300 dpi, 13 canais. RGB, camiseta preta, base branca, cinza e branco brilho preservados byte a byte.</p></header><main><section><h2>Comparar lado a lado</h2><p>Comece pelo 00 e pelo 01. Depois compare as regiões do 250, capacete, logotipo e perna. As hipóteses não foram incorporadas ao motor instalado.</p><div class="controls"><label>Vista <select id="view"><option value="spot">Montagem simplificada dos canais spot</option><option value="aditivo">Prévia aditiva do motor</option><option value="250">Recorte 250 - prévia aditiva</option><option value="capacete">Recorte capacete - prévia aditiva</option><option value="logo">Recorte logotipo - prévia aditiva</option><option value="perna">Recorte perna - prévia aditiva</option></select></label></div><div class="compare"><div class="pane"><select id="a">OPTIONS</select><img id="ia" alt="Comparação A"><p id="ca"></p></div><div class="pane"><select id="b">OPTIONS</select><img id="ib" alt="Comparação B"><p id="cb"></p></div></div><aside><b>Para comparar no Photoshop:</b> o RGB contém a arte original em todos os arquivos. Oculte o composto RGB e visualize Camiseta preta + os nove spots de impressão. Mantenha a mesma visibilidade e configuração nos dez arquivos.</aside><p class="small">A montagem spot usa a mesma composição por ordem e opacidade em todos os casos. A prévia aditiva também usa uma fórmula comum. Essas imagens não são prova física calibrada. Nos recortes aditivos, áreas brancas podem parecer mais escuras porque a base não entra nessa fórmula.</p></section><section><h2>Como interpretar os testes</h2><p>Há nove repositórios na pesquisa, portanto o controle mais nove variantes totalizam dez PSDs. R1 usa o núcleo real de Separation Table com adaptador de paleta fixa; R5 usa reflectâncias do código real Spectral.js com inversão própria. As outras rotas são projeções das ideias, não execução integral de seus programas. O arquivo 08 não executa nem reproduz o algoritmo Mixbox.</p><p>As variantes contínuas usam uma tabela interpolada 33³, sem corte global de 3%, e o mesmo suporte preto do motor. As seis chapas experimentais são quantizadas pelo byte mais próximo para não converter resíduos numéricos em tinta. O controle conserva a exportação nativa. Essas mudanças comuns também influenciam o resultado; não é uma comparação causal de apenas um parâmetro.</p><p>Os testes 06 e 07 tratam distribuição espacial e retícula. Um salto por pixel neles não tem o mesmo significado que um salto no mapa contínuo. São PSDs para inspeção, não filmes já aprovados para gravação. Nenhuma variante teve tinta real ou ganho de ponto calibrados.</p><div class="quick"><a href="Manifesto%20dos%20testes.json">Ficha técnica e verificações</a><a href="Medidas%20por%20canal.csv">Medidas por canal</a><a href="Comparativo%20geral.png">Painel com as dez versões</a></div></section><section><h2>Arquivos e ideias aplicadas</h2><div class="grid">CARDS</div></section></main><footer>Os dez PSDs foram reabertos e comparados com a referência. Canais protegidos idênticos, nomes/solidez/resolução conferidos e arquivos distintos. O núcleo do motor e o executável instalado permanecem sem alterações.</footer><script>
const tests=DATA;
function imageFor(v,view){if(v==='original')return view==='spot'||view==='aditivo'?'previas/original.jpg':`previas/original-${view}.png`;let id=String(v).padStart(2,'0');return `previas/${id}-${view}.${view==='spot'||view==='aditivo'?'jpg':'png'}`;}
function refresh(){const view=document.getElementById('view').value;for(const side of ['a','b']){const v=document.getElementById(side).value;document.getElementById('i'+side).src=imageFor(v,view);document.getElementById('c'+side).textContent=v==='original'?'RGB original da arte':tests[Number(v)].name;}}
document.getElementById('a').value='0';document.getElementById('b').value='1';for(const id of ['a','b','view'])document.getElementById(id).addEventListener('change',refresh);refresh();
</script></body></html>'''
 text=text.replace('OPTIONS',options).replace('CARDS',''.join(cards)).replace('DATA',data)
 if assessment:
  selected=assessment['current_focus'];alternative=assessment['other_highlight']
  report_url=quote(os.path.relpath(ROOT/assessment['report'],OUT).replace('\\','/'))
  preference=f'''<section><h2>Escolha de Lucas — {esc(assessment['date'])}</h2><p><b>Foco atual: {selected['test_id']:02} — {esc(selected['name'])}.</b> {esc(selected['evaluation'])}.</p><p>O {alternative['test_id']:02} — {esc(alternative['name'])} também foi considerado muito bom e fica como alternativa. Os demais testes permanecem como ideias para consulta.</p><p><a href="{report_url}">Relatório de ideias e referência preservada do 09</a></p></section>'''
  text=text.replace('<main>','<main>'+preference,1)
  text=text.replace('Comece pelo 00 e pelo 01.','Compare o 00 com o 09, escolhido por Lucas como foco atual. O 01 permanece como alternativa muito boa.')
  text=text.replace("document.getElementById('b').value='1'",f"document.getElementById('b').value='{selected['test_id']}'")
  for chosen,label in [(selected['test_id'],'Foco atual: melhor resultado segundo Lucas'),(alternative['test_id'],'Muito bom: alternativa preservada')]:
   text=text.replace(f'<article id="teste-{chosen}">',f'<article id="teste-{chosen}"><aside>{label}</aside>',1)
 (OUT/'Comparar os 10 testes.html').write_text(text,encoding='utf-8')
 code=list(Path(__file__).parent.glob('*.py'))+list(Path(__file__).parent.glob('*.mjs'))+list((Path(__file__).parent/'vendor').glob('*'))
 verification=dict(total_psd=10,distinct_psd_hashes=10,dimensions=[2731,4096],dpi=300,channels=13,protected_planes_identical=True,protected_files_unchanged=True,source_sha256=sha(SOURCE),file_sha256=files,code_sha256={str(p.relative_to(Path(__file__).parent)):sha(p) for p in code})
 (OUT/'Verificacao final.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({'psd':10,'bytes':sum(e['bytes'] for e in entries),'folder':str(OUT),'catalog':str(OUT/'Comparar os 10 testes.html'),'protected':'byte-identical; engine unchanged'},ensure_ascii=False))
if __name__=='__main__':main()
