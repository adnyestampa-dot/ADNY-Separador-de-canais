"""Hipóteses isoladas. Não modifica nem substitui o motor instalado.

R1 usa o núcleo do snapshot MIT. R5 usa reflectâncias do snapshot MIT.
As outras rotas são implementações próprias das ideias identificadas, não
execuções integrais dos respectivos aplicativos/repositórios.
"""
from pathlib import Path
import sys,json,ast,gc,hashlib,time,copy,math
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay
from skimage.color import rgb2lab,deltaE_ciede2000
from PIL import Image
from psd_tools.psd import PSD
from psd_tools.psd.image_data import ImageData
from psd_tools.constants import Compression,Resource,AlphaChannelMode
from preparar_base import ROOT,OUT,CACHE,SOURCE,sha
sys.path.insert(0,str(ROOT/'MOTOR FINAL BETA 0.01'))
from packages.skills.fav8_plus.models import SimProcessConfig
from packages.skills.fav8_plus.engine import _nnls_projected

G=33
CONFIG=SimProcessConfig(enabled=True)
META=json.loads((CACHE/'base.json').read_text(encoding='utf-8'))
ORDER=META['order']; COLORS=[p for p in ORDER if p['role']=='chromatic']
KEYS=[p['key'] for p in COLORS]
PAL=np.array([p['rgb'] for p in COLORS]+[[252,255,255],[150,150,150],[0,0,0]],dtype=float)/255
grid=np.indices((G,G,G),dtype=float).reshape(3,-1).T/(G-1)
NODES=np.rint(grid*255)/255

VARIANTS=[
 dict(id=0,repo=None,slug='original-base',file='00 - Moto original base.psd',name='Motor original base',kind='Controle nativo',idea='Motor BETA 0.04 atual, preset da interface, sem alteração.',implementation='Execução integral do motor local atual.',limits='Referência de comparação; não é a imagem RGB sem separação.'),
 dict(id=1,repo='navruhtra/separation-table',slug='separation-table',file='01 - Moto - Separation Table - receitas continuas.psd',name='Separation Table: receitas contínuas',kind='Núcleo real adaptado',idea='Resolução conjunta das participações e regularização de receitas na tabela de cores, com interpolação trilinear.',implementation='Snapshot real: separateSim, solver exact e smoothMapSolve; grade 33³; n=1,7; mu=0,003; 140 iterações. O único import de paleta automática foi desativado; solvers preservados.',limits='Não executa a interface nem calibração da oficina. Branco/cinza do ajuste são variáveis auxiliares; suas chapas finais são copiadas da referência.'),
 dict(id=2,repo='CraGL/fastLayerDecomposition',slug='cragl-geometria',file='02 - Moto - CraGL - pesos geometricos RGB.psd',name='CraGL: pesos geométricos RGB',kind='Projeção própria parcial',idea='Decomposição em pesos baricêntricos de uma paleta fixa, buscando transição contínua entre receitas.',implementation='Delaunay em RGB com a paleta fixa, branco, cinza e fundo. Fora do casco, projeção de mínimos quadrados no simplex. Adaptação de geometria RGB, sem a etapa RGBXY 5D.',limits='Não é a implementação completa de RGBXY. Pesos digitais aditivos não caracterizam a sobreposição real das tintas.'),
 dict(id=3,repo='CactusQuill/ImageLayerDecomposer',slug='lab-suave',file='03 - Moto - CactusQuill - selecao Lab suave.psd',name='CactusQuill: seleção Lab suave',kind='Projeção própria corrigida',idea='Usar comparação perceptual para orientar a seleção das tintas, preservando participações parciais.',implementation='CIEDE2000 real para comparar o matiz com referências de igual L* e C*. Pertinência suave orienta o ajuste conjunto, sem seleção binária. Sigma=22 Delta E; penalidade cromática 0,008 a 0,068, acrescida de até 0,11 em neutros (C* 0 a 18); branco auxiliar favorecido nos neutros.',limits='O repositório original usa limiar binário e distância euclidiana; este teste adapta e corrige essa ideia. Não é sua saída original. A proteção de neutros é uma hipótese e deve ser comparada também em tintas suaves.'),
 dict(id=4,repo='souheyell/bwLabSP',slug='bwlab-curva',file='04 - Moto - bwLabSP - curva tonal suave.psd',name='bwLabSP: curva tonal suave',kind='Projeção própria adaptada',idea='Curva logística contínua para redistribuir tons, preservando os extremos 0% e 100%.',implementation='Curva sigmoide normalizada com inclinação 2,5 e centro 0,5 sobre as seis cores do modelo sem piso, interpoladas em LUT 33³.',limits='O projeto trata base/brilho. Aqui apenas sua ideia de curva é transferida às seis cores. Não foram alterados os brancos ou o cinza; curva sem medição de ganho real.'),
 dict(id=5,repo='rvanwijnen/spectral.js',slug='spectral-js',file='05 - Moto - SpectralJS - mistura espectral estimada.psd',name='Spectral.js: mistura espectral estimada',kind='Biblioteca real + inversão própria',idea='Investigar uma representação de pigmento multibanda em vez de somar RGB como luz.',implementation='Snapshot real Color.R em 38 bandas para a paleta e os nós; inversão própria em K/S com reflectância limitada a 0,005, ajuste não negativo no simplex e regularização pequena.',limits='Espectros estimados a partir de RGB, não medidos. O método de mistura de pigmentos não é automaticamente um modelo de seis telas sobrepostas.'),
 dict(id=6,repo='ImageOptim/libimagequant',slug='indexacao-dither',file='06 - Moto - Libimagequant ideia - indexacao com dither.psd',name='Libimagequant: indexação com dither',kind='Ideia reproduzida com Pillow',idea='Distribuição espacial de cores por quantização de paleta e difusão de erro.',implementation='Paleta fixa nas seis tintas + branco, cinza e preto, com Floyd-Steinberg do Pillow. Os seis índices de cor viram máscaras; mantém suporte preto da arte.',limits='Não executa a biblioteca Rust libimagequant. É comparação de indexação, não separação contínua nem filme final; pontos de um pixel podem não gravar.'),
 dict(id=7,repo='philgyford/python-halftone',slug='reticula-am',file='07 - Moto - Python Halftone ideia - reticula AM.psd',name='Python Halftone: retícula AM',kind='Projeção própria com área corrigida',idea='Transformar as densidades das seis tintas em pontos AM, observando a mistura reticulada.',implementation='Modelo de cores sem piso, LUT interpolada e retícula AM a 35 LPI e 22,5 graus. Função de ponto com CDF para cobertura até o sólido; não usa o círculo inscrito limitado a pi/4.',limits='Adaptação do princípio, não execução do script original. Somente as seis cores estão reticuladas a 300 dpi; brancos/cinza permanecem contínuos. PSD de inspeção, não filme pronto.'),
 dict(id=8,repo='scrtwpns/mixbox',slug='latente-absorcao',file='08 - Moto - Mixbox ideia - absorcao latente aproximada.psd',name='Mixbox: absorção latente aproximada',kind='Hipótese conceitual independente',idea='Separar em um domínio não linear de absorção, para comparar com a mistura direta em RGB.',implementation='Implementação própria em densidade óptica de três bandas: -log(RGB linear), mínimo de 0,01. Ajuste conjunto no simplex da paleta fixa. Nenhum código, LUT ou peso Mixbox utilizado.',limits='NÃO é execução nem reprodução do algoritmo Mixbox. É uma hipótese latente simplificada inspirada no tema do projeto; não caracteriza suas tintas.'),
 dict(id=9,repo='colour-science/colour',slug='rgb-linear',file='09 - Moto - Colour ideia - ajuste em RGB linear.psd',name='Colour: ajuste em RGB linear',kind='Projeção própria de ciência da cor',idea='Comparar o ajuste após a transferência sRGB para RGB linear, sem confundir valores codificados com luz linear.',implementation='EOTF sRGB por partes aplicada às cores e às bases; mesmo ajuste não negativo e ganhos atuais, com piso removido e interpolação 33³.',limits='Não executa o pacote Colour. Implementa a fórmula sRGB documentada no snapshot. RGB linear continua sendo aproximação, não modelo físico de tinta sobre tinta.'),
]

def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def srgb_linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def gray_residual(colors):
 lab=rgb2lab(colors[:,None,:]).reshape(-1,3);L=lab[:,0];C=np.hypot(lab[:,1],lab[:,2])
 gray=CONFIG.gray_gain*np.clip(1-np.abs(L-CONFIG.gray_l_mid)/CONFIG.gray_width,0,1)*smooth(1-C/CONFIG.gray_chroma_max)
 gray=np.where(gray<CONFIG.ink_floor,0,gray)
 residual=np.clip(colors-gray[:,None]*CONFIG.gray_residual_weight*(150/255),0,1)
 return lab,residual,gray
def native_continuous(colors,soft_lab=False,linear=False):
 lab,residual,gray=gray_residual(colors)
 hue=np.degrees(np.arctan2(lab[:,2],lab[:,1]))%360
 base=PAL[:7].T.copy();pen=np.array([CONFIG.lambdas.get(k,CONFIG.nnls_lambda) for k in KEYS+['top_white']])
 if soft_lab:
  C=np.hypot(lab[:,1],lab[:,2]);ref=rgb2lab(PAL[:6,None,:]).reshape(-1,3);angles=np.arctan2(ref[:,2],ref[:,1])
  neutral=1-smooth(C/18)
  pen=np.full((len(colors),7),.02);pen[:,6]=.006+.030*(1-neutral)
  for j in range(6):
   q=np.column_stack([lab[:,0],C*np.cos(angles[j]),C*np.sin(angles[j])]);de=deltaE_ciede2000(lab,q)
   membership=np.exp(-(de/22)**2);pen[:,j]=.008+.060*(1-membership)+.11*neutral
 else:
  pen=np.broadcast_to(pen,(len(colors),7)).copy()
  for key,(lo,hi,edge,lam) in CONFIG.ink_lambda_hue_relief:
   j=(KEYS+['top_white']).index(key);off=np.abs((hue-(lo+hi)/2+180)%360-180)
   inside=smooth(1-np.maximum(off-(hi-lo)/2,0)/edge);pen[:,j]+=(lam-pen[:,j])*inside
 if linear:base=srgb_linear(base);residual=srgb_linear(residual)
 x=_nnls_projected(base,residual,pen,400,True)
 density=x[:,:6]*np.array([CONFIG.gains.get(k,1) for k in KEYS])[None,:]
 if not soft_lab:
  for key,(lo,hi,edge) in CONFIG.ink_hue_gates:
   j=KEYS.index(key);off=np.abs((hue-(lo+hi)/2+180)%360-180)
   density[:,j]*=smooth(1-np.maximum(off-(hi-lo)/2,0)/edge)
 return np.clip(density,0,1).astype(np.float32)
def simplex_project(x):
 u=np.sort(x,axis=1)[:,::-1];v=(np.cumsum(u,axis=1)-1)/np.arange(1,x.shape[1]+1)
 rho=np.sum(u-v>0,axis=1)-1;theta=v[np.arange(len(x)),rho]
 return np.maximum(x-theta[:,None],0)
def simplex_fit(target,basis,iters=180,ridge=.0001):
 target=np.asarray(target,dtype=np.float64);basis=np.asarray(basis,dtype=np.float64)
 H=basis@basis.T+np.eye(len(basis))*ridge;offset=target@basis.T
 step=1/(np.linalg.eigvalsh(H).max()+1e-9)
 x=np.zeros((len(target),len(basis)));x[:,-1]=1;y=x.copy();t=1
 for _ in range(iters):
  new=simplex_project(y-step*(y@H-offset));tn=(1+np.sqrt(1+4*t*t))/2
  y=new+(t-1)/tn*(new-x);x=new;t=tn
 return x.astype(np.float32)
def geometric():
 tri=Delaunay(PAL);ids=tri.find_simplex(NODES,tol=1e-9);inside=ids>=0
 x=np.zeros((len(NODES),len(PAL)),np.float32)
 selected=ids[inside];trans=tri.transform[selected]
 b=np.einsum('nij,nj->ni',trans[:,:3,:],NODES[inside]-trans[:,3,:]);b=np.column_stack([b,1-b.sum(1)])
 rows=np.flatnonzero(inside);x[rows[:,None],tri.simplices[selected]]=b
 if (~inside).any():x[~inside]=simplex_fit(NODES[~inside],PAL)
 return np.clip(x[:,:6],0,1)
def build_lut(vid):
 target=CACHE/f'lut_{vid:02}.npy'
 if target.exists():return np.load(target)
 print('BUILD_LUT',vid,flush=True)
 if vid==1:out=np.fromfile(CACHE/'r1_coverage.f32',np.float32).reshape(-1,8)[:,:6]
 elif vid==2:out=geometric()
 elif vid==3:out=native_continuous(NODES,soft_lab=True)
 elif vid in (4,7):
  out=native_continuous(NODES)
  if vid==4:
   low=1/(1+np.exp(1.25));high=1-low
   out=(1/(1+np.exp(-2.5*(out-.5)))-low)/(high-low)
 elif vid==5:
  spectra=np.fromfile(CACHE/'r5_spectra.f32',np.float32).reshape(-1,38)
  palette=np.fromfile(CACHE/'r5_palette.f32',np.float32).reshape(-1,38)
  def ks(r):
   r=np.clip(r,.005,1);return (1-r)**2/(2*r)
  basis=ks(palette);targetKs=ks(spectra)
  scale=np.sqrt(np.mean(basis*basis,axis=0)+1)
  out=simplex_fit(targetKs/scale,basis/scale,iters=260,ridge=.0003)[:,:6]
 elif vid==8:
  b=-np.log(np.maximum(srgb_linear(PAL),.01));t=-np.log(np.maximum(srgb_linear(NODES),.01))
  out=simplex_fit(t,b,iters=220,ridge=.002)[:,:6]
 elif vid==9:out=native_continuous(NODES,linear=True)
 else:raise ValueError(vid)
 lut=np.asarray(out,dtype=np.float32).reshape(G,G,G,6)
 assert np.isfinite(lut).all() and lut.min()>=-1e-5 and lut.max()<=1.0001
 np.save(target,np.clip(lut,0,1));return np.load(target)
def interp_lut(lut,rgb):
 H,W=rgb.shape[:2];out=np.empty((H,W,6),np.float32)
 for a in range(0,H,160):
  b=min(H,a+160);coords=np.moveaxis(rgb[a:b].astype(np.float32)*((G-1)/255),-1,0)
  for j in range(6):out[a:b,:,j]=map_coordinates(lut[:,:,:,j],coords,order=1,prefilter=False,mode='nearest')
 return out
def am_screen(density,angle=22.5,lpi=35,dpi=300):
 H,W=density.shape[:2];cell=dpi/lpi;theta=np.radians(angle);c,s=np.cos(theta),np.sin(theta)
 t=(np.arange(256)+.5)/256-.5;radius=np.sort((t[:,None]**2+t[None,:]**2).ravel())
 out=np.empty_like(density);xx=np.arange(W,dtype=np.float32)[None,:]+.5
 for a in range(0,H,180):
  yy=np.arange(a,min(a+180,H),dtype=np.float32)[:,None]+.5
  u=(xx*c+yy*s)/cell;v=(-xx*s+yy*c)/cell;r=(u%1-.5)**2+(v%1-.5)**2
  threshold=np.searchsorted(radius,r)/len(radius)
  out[a:a+len(yy)]=density[a:a+len(yy)]>threshold
 return out
def index_masks(rgb):
 colors=np.rint(PAL*255).astype(np.uint8)
 palette=Image.new('P',(1,1));palette.putpalette(np.vstack([colors,np.zeros((256-len(colors),3),np.uint8)]).ravel().tolist())
 q=Image.fromarray(rgb).quantize(palette=palette,dither=Image.Dither.FLOYDSTEINBERG)
 labels=np.asarray(q);return np.stack([labels==j for j in range(6)],axis=-1).astype(np.float32)
def field(data,idx,H,W):return (255-np.frombuffer(data[idx],np.uint8).reshape(H,W)).astype(np.float32)/255
def write_psd(record,base_data,colors,path):
 values=list(base_data)
 for j,col in enumerate(COLORS):
  idx=4+next(i for i,p in enumerate(ORDER) if p['key']==col['key'])
  # Quantização por arredondamento: evita imprimir 1/255 por resíduos numéricos
  # arbitrariamente pequenos. Não há corte de 3% nas variantes contínuas.
  values[idx]=np.rint(np.clip(1-colors[:,:,j],0,1)*255).astype(np.uint8).tobytes()
 clone=copy.copy(record);clone.image_data=ImageData(compression=Compression.RAW)
 clone.image_data.set_data(values,clone.header)
 temp=path.with_suffix('.writing')
 with temp.open('wb') as f:clone.write(f)
 temp.replace(path);return values
def validate(path,baseline,expected):
 with path.open('rb') as f:r=PSD.read(f)
 assert (r.header.width,r.header.height,r.header.channels,r.header.depth)==(2731,4096,13,8)
 data=r.image_data.get_data(r.header)
 fixed=[0,1,2,3]+[4+i for i,p in enumerate(ORDER) if p['role']!='chromatic']
 assert all(data[i]==baseline[i] for i in fixed)
 assert all(data[i]==expected[i] for i in range(13))
 names=[str(x).rstrip('\0') for x in r.image_resources[Resource.ALPHA_NAMES_UNICODE].data]
 assert names==['Camiseta preta','Base branca','Vermelho','Azul médio','Amarelo','Rosa/magenta','Verde','Turquesa','Cinza','Branco brilho']
 info=r.image_resources[Resource.RESOLUTION_INFO].data;assert info.horizontal==info.vertical==300*65536
 assert all(a.opacity==100 and a.mode==AlphaChannelMode.SPOT for a in r.image_resources[Resource.DISPLAY_INFO].data.alpha_channels)
 return dict(header_valid=True,rgb_original_byte_identical=True,fixed_spots_byte_identical=True,spot_names_valid=True,spot_solidity=100,dpi=300,all_13_planes_match_expected=True)
def previews(data,assets,vid):
 W,H=META['dimensions'];size=(720,1080)
 low=[]
 for i in range(9):
  raw=Image.frombytes('L',(W,H),data[i+4]).resize(size,Image.Resampling.BOX)
  low.append(1-np.asarray(raw,dtype=np.float32)/255)
 add=np.zeros((size[1],size[0],3),np.float32);over=add.copy()
 for p,m in zip(ORDER,low):
  ink=np.array(p['rgb'],np.float32)/255
  over=over*(1-m[...,None])+ink*m[...,None]
  if p['role']=='underbase':continue
  if p['key'] in dict(CONFIG.preview_ink_rgb):ink=np.array(dict(CONFIG.preview_ink_rgb)[p['key']],np.float32)/255
  elif p['role']=='neutral':ink*=CONFIG.gray_residual_weight
  add+=ink*m[...,None]
 for name,a in [('aditivo',add),('spot',over)]:
  Image.fromarray(np.rint(np.clip(a,0,1)*255).astype(np.uint8)).save(assets/f'{vid:02}-{name}.jpg',quality=94)
 # Crop composto a resolução nativa, mesma fórmula para todos.
 regions={'250':(2000,790,2440,1100),'capacete':(1100,700,1780,1410),'logo':(1750,1820,2390,2300),'perna':(1960,2530,2470,2910)}
 for name,(x0,y0,x1,y1) in regions.items():
  crop=np.zeros((y1-y0,x1-x0,3),np.float32)
  for i,p in enumerate(ORDER):
   if p['role']=='underbase':continue
   m=field(data,i+4,H,W)[y0:y1,x0:x1]
   ink=np.array(dict(CONFIG.preview_ink_rgb).get(p['key'],p['rgb']),np.float32)/255
   crop+=m[...,None]*ink
  Image.fromarray(np.rint(np.clip(crop,0,1)*255).astype(np.uint8)).save(assets/f'{vid:02}-{name}.png')
def metrics(data,base_data,rgb,vid):
 H,W=rgb.shape[:2];result={}
 rng=np.random.default_rng(20261204);yy=rng.integers(0,H-1,180000);xx=rng.integers(0,W,180000)
 dif=np.max(np.abs(rgb[yy,xx].astype(np.int16)-rgb[yy+1,xx].astype(np.int16)),axis=1);sel=(dif>0)&(dif<=4)
 for j,p in enumerate(COLORS):
  idx=4+next(i for i,q in enumerate(ORDER) if q['key']==p['key']);raw=np.frombuffer(data[idx],np.uint8).reshape(H,W)
  baseline=np.frombuffer(base_data[idx],np.uint8).reshape(H,W)
  density=(255-raw).astype(np.float32)/255;active=density[density>0]
  delta=np.abs(raw[yy[sel],xx[sel]].astype(float)-raw[yy[sel]+1,xx[sel]].astype(float))/255*100
  coords=[(2209,2767,2209,2768),(1368,972,1369,972),(2146,2134,2146,2135)]
  result[p['key']]={
   'positive_pixels':int(len(active)),'positive_percent_image':float(len(active)/density.size*100),'max_percent':float(density.max()*100),
   'mean_positive_percent':float(active.mean()*100) if len(active) else 0,
   'positive_below_3_percent_pixels':int(((density>0)&(density<.03)).sum()),'solid_pixels':int((raw==0).sum()),
   'changed_pixels_vs_base':int((raw!=baseline).sum()),'mean_abs_change_pp':float(np.abs(raw.astype(np.int16)-baseline).mean()/255*100),
   'sample_smooth_pairs':int(sel.sum()),'sample_smooth_p99_jump_pp':float(np.quantile(delta,.99)),'sample_smooth_max_jump_pp':float(delta.max()),
   'known_pairs_percent':[[float(density[y,x]*100),float(density[y2,x2]*100)] for x,y,x2,y2 in coords]}
 return result
def sanity():
 # Projeção convexa e interpolação não devem produzir NaN, negativos ou exceder o teto.
 x=np.array([[1.,2.,-1.],[.2,.3,.1],[0,0,0]])
 z=simplex_project(x);assert np.allclose(z.sum(1),1) and (z>=0).all()
 ramp=np.linspace(0,1,1001);a=2.5;low=1/(1+np.exp(a/2));s=(1/(1+np.exp(-a*(ramp-.5)))-low)/(1-2*low)
 assert np.all(np.diff(s)>=0) and abs(s[0])<1e-9 and abs(s[-1]-1)<1e-9
 assert np.allclose(srgb_linear(np.array([0.,.04045,1.])),[0,.00313080495356,1])
 probe=np.broadcast_to(np.linspace(0,1,G)[:,None,None,None],(G,G,G,6)).copy().astype(np.float32)
 src=np.zeros((1,256,3),np.uint8);src[0,:,0]=np.arange(256)
 o=interp_lut(probe,src);assert np.allclose(o[0,:,0],np.arange(256)/255,atol=1e-6)
 assert not am_screen(np.zeros((16,16),np.float32)).any()
 assert am_screen(np.ones((16,16),np.float32)).all()
 print('SANITY_CHECKS_OK',flush=True)
def run(selected=None):
 sanity();assets=OUT/'previas';assets.mkdir(exist_ok=True)
 rgb=np.asarray(Image.open(SOURCE).convert('RGB'));H,W=rgb.shape[:2]
 with (OUT/VARIANTS[0]['file']).open('rb') as f:record=PSD.read(f)
 base_data=record.image_data.get_data(record.header)
 protected=json.loads((CACHE/'hashes_antes.json').read_text(encoding='utf-8'))
 support=smooth(np.linalg.norm(rgb.astype(np.float32)/255,axis=2)/CONFIG.knockout_tolerance)
 records=[]
 for v in VARIANTS:
  vid=v['id'];f=OUT/v['file'];meta=CACHE/f'teste_{vid:02}.json'
  if selected is not None and vid not in selected:continue
  if meta.exists() and f.exists():
   records.append(json.loads(meta.read_text(encoding='utf-8')));print('ALREADY_VERIFIED',vid,flush=True);continue
  start=time.perf_counter();print('TEST_START',vid,v['name'],flush=True)
  if vid==0:data=base_data
  else:
   density=index_masks(rgb) if vid==6 else interp_lut(build_lut(vid),rgb)
   density*=support[...,None]
   if vid==7:
    for j in range(6):density[:,:,j]=am_screen(density[:,:,j])
   assert np.isfinite(density).all() and density.min()>=0 and density.max()<=1
   data=write_psd(record,base_data,density,f);del density;gc.collect()
  verification=validate(f,base_data,data)
  previews(data,assets,vid)
  channel_stats=metrics(data,base_data,rgb,vid)
  if vid:assert any(s['changed_pixels_vs_base']>0 for s in channel_stats.values())
  result={**v,'source_sha256':META['source_sha256'],'output_sha256':sha(f),'bytes':f.stat().st_size,'seconds':time.perf_counter()-start,'verification':verification,'channels':channel_stats,'quantization':'native engine truncation (control)' if vid==0 else 'nearest uint8 inverted spot; original RGB and fixed spots copied as bytes'}
  meta.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');records.append(result)
  print('TEST_SAVED',vid,f.name,round(result['seconds'],1),flush=True)
  if vid:del data;gc.collect()
 assert all(sha(Path(p))==h for p,h in protected.items()),'Arquivo protegido alterado'
 print('PROTECTED_FILES_UNCHANGED',len(protected),flush=True)
 return records
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8')
 selected=set(map(int,sys.argv[1:])) if len(sys.argv)>1 else None
 run(selected)
