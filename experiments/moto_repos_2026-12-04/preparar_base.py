"""Referência nativa e proteção do motor para o ensaio comparativo autorizado."""
from pathlib import Path
import ast,hashlib,json,sys,time,gc
import numpy as np
from PIL import Image
from psd_tools.psd import PSD
from psd_tools.constants import Resource
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'MOTOR FINAL BETA 0.01'))
from packages.skills.fav8_plus.adapters import ColorEngineFAV8PlusAdapter
from packages.core.models.channel_info import ChannelInfo
from packages.image.psd_spot_export import export_spot_psd
OUT=ROOT/'Testes Moto - Repositorios - 04-12-2026'
CACHE=Path(__file__).resolve().parent/'cache'
SOURCE=Path('C:/Users/PC-R7 5700/Downloads/Moto_46_Remaster_2_0_4K_300DPI.png')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 OUT.mkdir(exist_ok=True);CACHE.mkdir(exist_ok=True)
 protected=[ROOT/'MOTOR FINAL BETA 0.01/packages/skills/fav8_plus'/n for n in ('engine.py','models.py','adapters.py','highlights.py')]
 protected += [ROOT/'Interface/app.py',ROOT/'MOTOR FINAL BETA 0.01/packages/image/psd_spot_export.py',ROOT/'MOTOR FINAL BETA 0.01/packages/prepress/operations.py',ROOT/'Separador de canais/Separador de canais.exe',SOURCE]
 before={str(p):sha(p) for p in protected}
 (CACHE/'hashes_antes.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
 module=ast.parse((ROOT/'Interface/app.py').read_text(encoding='utf-8'))
 params=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PARAMETROS_MOTOR' for t in n.targets))
 (CACHE/'parametros_base.json').write_text(json.dumps(params,indent=2),encoding='utf-8')
 target=OUT/'00 - Moto original base.psd'
 if target.exists() and (CACHE/'base.json').exists():
  print('BASE_EXISTS',str(target),flush=True);return
 started=time.perf_counter();im=Image.open(SOURCE);im.load()
 print('GENERATING_NATIVE_BASE',im.size,flush=True)
 result=ColorEngineFAV8PlusAdapter().process_result(im,params)
 order=[];channels=[]
 for p in result.plates:
  channels.append(ChannelInfo(id=p.id,name=p.label,color_rgb=p.color_rgb,key=p.key,role=p.role,export_name=p.export_name,_mask=p.mask))
  order.append(dict(key=p.key,label=p.label,rgb=list(p.color_rgb),role=p.role))
 export_spot_psd(channels,target,composite=im)
 result.preview.save(CACHE/'preview_base_aditivo.png')
 meta=dict(source=str(SOURCE),source_sha256=sha(SOURCE),dimensions=list(im.size),dpi=list(im.info.get('dpi',(300,300))),order=order,psd_sha256=sha(target),seconds=time.perf_counter()-started)
 (CACHE/'base.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
 del result,channels;gc.collect()
 with target.open('rb') as f:record=PSD.read(f)
 data=record.image_data.get_data(record.header)
 assert (record.header.width,record.header.height,record.header.channels,record.header.depth)==(2731,4096,13,8)
 original=np.asarray(im.convert('RGB'))
 for i in range(3):assert data[i]==original[...,i].tobytes()
 assert all(sha(Path(p))==h for p,h in before.items())
 print('NATIVE_BASE_SAVED',target.name,round(meta['seconds'],2),meta['psd_sha256'],flush=True)
if __name__=='__main__':main()
