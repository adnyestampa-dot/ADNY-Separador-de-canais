"""Registra a escolha de Lucas e conserva a referência 09 sem alterar o motor."""
from pathlib import Path
from urllib.parse import quote
import sys,json,hashlib,shutil,html,os
from preparar_base import ROOT,OUT,CACHE,SOURCE,sha
sys.path.insert(0,str(ROOT/'MOTOR FINAL BETA 0.01'))
from packages.skills.fav8_plus.models import SimProcessConfig

def main():
 sys.stdout.reconfigure(encoding='utf-8')
 folder=ROOT/'Relatorios/Ideias de ferramentas da internet'
 focus=folder/'09 RGB linear';focus.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((OUT/'Manifesto dos testes.json').read_text(encoding='utf-8'))
 entries={e['id']:e for e in manifest['entries']}
 for i in [1,9]:assert sha(OUT/entries[i]['file'])==entries[i]['output_sha256']
 assessment={
  'date':'2026-12-04','author':'Lucas','basis':'Avaliação visual comunicada pelo usuário neste chat',
  'current_focus':{'test_id':9,'name':entries[9]['name'],'repository':'colour-science/colour','evaluation':'Melhor resultado entre os testes comparados','quote':'Esse foi o melhor resultado que teve.'},
  'other_highlight':{'test_id':1,'name':entries[1]['name'],'repository':'navruhtra/separation-table','evaluation':'Muito bom; manter como alternativa e referência comparativa'},
  'other_tests':'Preservados como ideias para consulta; o usuário não atribuiu uma avaliação individual aos demais nesta mensagem.',
  'next_direction':'Concentrar a continuidade do trabalho no teste 09, projeção própria de ciência da cor com ajuste em RGB linear.',
  'status':'Ideia preferida e referência visual registrada; ainda não integrada ao motor instalado.',
  'report':str((folder/'Relatorio de ideias de ferramentas da internet.html').relative_to(ROOT)),
  'frozen_reference':str(focus.relative_to(ROOT)),
 }
 (OUT/'Avaliacao do usuario.json').write_text(json.dumps(assessment,ensure_ascii=False,indent=2),encoding='utf-8')
 (folder/'Avaliacao e foco atual.json').write_text(json.dumps(assessment,ensure_ascii=False,indent=2),encoding='utf-8')
 # Cópias identificadas para conservar o resultado selecionado e a receita exata.
 copies=[
  (OUT/entries[9]['file'],focus/'09 - Moto - Referencia preferida RGB linear.psd'),
  (CACHE/'lut_09.npy',focus/'lut_09_referencia.npy'),
  (SOURCE,focus/'Moto 46 - Arte original.png'),
  (Path(__file__).parent/'projecoes.py',focus/'projecoes - snapshot de consulta.py'),
  (Path(__file__).parent/'preparar_base.py',focus/'preparar_base - snapshot de consulta.py'),
  (CACHE/'parametros_base.json',focus/'parametros_base.json'),
  (CACHE/'base.json',focus/'metadados_base.json'),
 ]
 artifacts=[]
 for src,dst in copies:
  if not dst.exists() or sha(dst)!=sha(src):shutil.copy2(src,dst)
  assert sha(dst)==sha(src)
  artifacts.append({'file':dst.name,'sha256':sha(dst),'bytes':dst.stat().st_size,'source':str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src)})
 cfg=SimProcessConfig(enabled=True)
 recipe={
  'test_id':9,'status':'referencia_preferida_pelo_usuario','evaluation_date':'2026-12-04',
  'name':entries[9]['name'],'repository':entries[9]['repo'],'repository_commit':entries[9]['repository_commit'],
  'implementation':entries[9]['implementation'],'provenance':'Projeção própria; não executa o pacote Colour.',
  'source_sha256':entries[9]['source_sha256'],'psd_sha256':entries[9]['output_sha256'],
  'lut':{'file':'lut_09_referencia.npy','grid':[33,33,33],'channels':6,'node_order':'r,g,b; b varia mais rapidamente','node_values':'round(255 * indice / 32) / 255','lookup':'trilinear, coordenadas RGB originais * 32/255','sha256':sha(focus/'lut_09_referencia.npy')},
  'method':{
   'input':'sRGB original da moto, perfil sRGB identificado na pesquisa',
   'gray_residual':'Regra original de cinza em Lab D65; piso de 3% mantido somente nessa variável auxiliar; descontado do RGB codificado antes da linearização. Chapa final de cinza copiada da referência.',
   'linearization':'EOTF sRGB: c/12.92 para c<=0.04045; ((c+0.055)/1.055)^2.4 nos demais valores; aplicada ao resíduo e à base de tintas.',
   'solver':'_nnls_projected do motor, 400 iterações FISTA; seis cores e branco auxiliar; mesmos ganhos, penalidades e regras de matiz do preset registrado.',
   'chromatic_floor':0.0,'black_support':'smoothstep(norm(RGB/255) / 0.06), aplicado por pixel após interpolação',
   'quantization':'round((1 - cobertura) * 255), byte spot invertido',
   'final_fixed_planes':'RGB original, camiseta preta, base branca, cinza e branco brilho copiados byte a byte do controle 00',
  },
  'sim_process_config_reference':cfg.to_dict(),
  'artifacts':artifacts,
  'source_snapshots':'As cópias .py preservam o código para consulta. Os caminhos originais constam no manifesto; não são um pacote instalável autônomo.',
 }
 (focus/'Receita preservada do teste 09.json').write_text(json.dumps(recipe,ensure_ascii=False,indent=2),encoding='utf-8')
 (folder/'Inventario das ideias.json').write_text(json.dumps({'assessment':assessment,'ideas':list(entries.values())},ensure_ascii=False,indent=2),encoding='utf-8')
 def rel(p):return quote(os.path.relpath(p,folder).replace('\\','/'))
 def esc(s):return html.escape(str(s))
 rows=[]
 for e in manifest['entries']:
  if e['id']==0:continue
  status='Foco atual: melhor resultado na avaliação de Lucas' if e['id']==9 else 'Muito bom: alternativa preservada' if e['id']==1 else 'Ideia preservada para consulta'
  repo=f'<a href="{esc(e["repository_url"])}">{esc(e["repo"])}</a>'
  rows.append(f'<tr><td><b>{e["id"]:02}</b><br>{esc(e["name"])}</td><td>{repo}<br><small>{esc(e["kind"])}</small><p>{esc(e["idea"])}</p></td><td>{esc(status)}<p><a href="{rel(OUT/e["file"])}">Abrir PSD</a></p></td></tr>')
 selected_psd=focus/'09 - Moto - Referencia preferida RGB linear.psd'
 original_report=ROOT/'output/pdf/Pesquisa - Separacao de Cores e Continuidade.pdf'
 content=f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Relatório de ideias de ferramentas da internet</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#edf2f5;color:#18374b;font:16px/1.65 "Segoe UI",Arial,sans-serif}}header{{background:#18374b;color:white;padding:35px max(5vw,24px)}}header h1{{font-size:30px;line-height:1.2;max-width:1000px}}header p{{color:#d8e6ec}}main{{max-width:1180px;margin:auto;padding:25px}}section{{background:white;padding:30px;margin-bottom:24px;border-radius:9px}}h2{{margin-top:0;color:#107d88}}aside{{background:#eaf7f4;border-left:5px solid #16866d;padding:20px 24px;margin-bottom:25px}}a{{color:#0b7d89;text-underline-offset:3px}}.button{{display:inline-block;background:#137f88;color:white;padding:9px 16px;border-radius:6px;text-decoration:none;margin:5px 10px 5px 0}}.table-wrap{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;vertical-align:top;padding:15px;border-bottom:1px solid #d9e4e9}}th{{background:#18374b;color:white}}tbody tr:nth-child(odd){{background:#f2f6f8}}small{{color:#627b88}}.facts{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}.facts div{{background:#f2f6f8;padding:18px;border-radius:6px}}footer{{padding:10px 25px 35px;color:#617987;max-width:1180px;margin:auto}}@media(max-width:650px){{main{{padding:12px}}section{{padding:20px}}.facts{{grid-template-columns:1fr}}h1{{font-size:25px}}}}
</style></head><body><header><p>ADONAY / REGISTRO DE IDEIAS / 04.12.2026</p><h1>Relatório de ideias de ferramentas da internet</h1><p>Pesquisa de separação de cores, nove repositórios e dez testes com a mesma moto. Avaliação visual e escolha de Lucas registradas para orientar a continuidade.</p></header><main><section><aside><h2>Foco atual: 09 — ajuste em RGB linear</h2><p>Lucas escolheu o <b>09, projeção própria de ciência da cor com ajuste em RGB linear</b>, como o melhor resultado entre as versões comparadas.</p><p>O <b>01, núcleo real adaptado do Separation Table com receitas contínuas</b>, também foi considerado muito bom e permanece como alternativa de comparação. A preferência atual é pelo 09.</p></aside><a class="button" href="{rel(selected_psd)}">Abrir referência preservada 09</a><a class="button" href="{rel(OUT/'Comparar os 10 testes.html')}">Abrir comparação dos testes</a><p>A partir desta avaliação, o próximo trabalho deve se concentrar no 09. Os demais ensaios continuam guardados como ideias; esta escolha não promoveu uma nova versão do motor instalado.</p></section><section><h2>Ideia selecionada e receita preservada</h2><p>O teste 09 aplica a transferência sRGB por partes para trabalhar o ajuste em RGB linear. Mantém o ajuste não negativo e os ganhos registrados, usa interpolação trilinear de uma tabela 33³ e não aplica o piso global de 3% às seis cores. É uma projeção própria orientada pela ciência da cor, não uma execução do pacote Colour.</p><div class="facts"><div><b>Resultado de referência</b><p>Moto de 2731 × 4096 px, 300 dpi e 13 canais. RGB, camiseta preta, base branca, cinza e branco brilho preservados em relação ao controle.</p></div><div><b>Como retomar</b><p>Usar a cópia do PSD 09 e a tabela congelada como referência. A receita JSON registra a ordem das operações, os parâmetros, os códigos de consulta e os hashes.</p></div></div><p><a href="{rel(focus/'Receita preservada do teste 09.json')}">Receita completa do 09</a> · <a href="{rel(folder/'Avaliacao e foco atual.json')}">Avaliação e foco atual</a></p></section><section><h2>Ideias de ferramentas preservadas</h2><div class="table-wrap"><table><thead><tr><th>Teste</th><th>Origem e ideia</th><th>Avaliação registrada</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p><small>As fichas dos testes distinguem código executado e adaptações. A classificação de preferência acima registra a avaliação visual de Lucas na moto; não é uma medição de impressão.</small></p></section><section><h2>Pesquisa e arquivos de apoio</h2><p><a href="{rel(original_report)}">Pesquisa técnica completa de 2 de dezembro</a> · <a href="{rel(OUT/'Manifesto dos testes.json')}">Manifesto dos dez testes</a> · <a href="{rel(folder/'Inventario das ideias.json')}">Inventário das ideias e avaliação</a></p><p>Os nove repositórios continuam disponíveis para consulta. O 01 fica registrado como uma boa alternativa, e o 09 passa a ser a referência principal para as próximas decisões sobre as cores.</p></section></main><footer>Registro em 4 de dezembro de 2026. PSDs anteriores e motor instalado preservados.</footer></body></html>'''
 report=folder/'Relatorio de ideias de ferramentas da internet.html'
 report.write_text(content,encoding='utf-8')
 protected=json.loads((CACHE/'hashes_antes.json').read_text(encoding='utf-8'))
 assert all(sha(Path(p))==h for p,h in protected.items())
 result={'date':'2026-12-04','report':str(report),'focus_test':9,'other_highlight':1,'frozen_psd_sha256':sha(selected_psd),'frozen_lut_sha256':sha(focus/'lut_09_referencia.npy'),'preserved_artifacts':len(artifacts),'motor_unchanged':True}
 (folder/'Verificacao do registro.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
