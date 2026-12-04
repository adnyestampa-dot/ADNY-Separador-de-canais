// Executa apenas as funções matemáticas dos snapshots MIT já auditados.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'../..');
const cache=path.join(here,'cache');
const G=33;
const base=JSON.parse(fs.readFileSync(path.join(cache,'base.json'),'utf8'));
const chromatic=base.order.filter(x=>x.role==='chromatic');
const palette=chromatic.map(x=>x.rgb).concat([[252,255,255],[150,150,150]]);
const frozen=path.join(root,'build/pesquisa_separacao_cores_2026-12-02/fontes_codigo');
const vendor=path.join(here,'vendor');fs.mkdirSync(vendor,{recursive:true});
const source1=path.join(frozen,'navruhtra/separation-table');
// A seleção automática de paleta não é usada: as tintas são as seis fixas do motor.
// O único import de quickhull é substituído por erro explícito, sem tocar nos solvers.
const r1Source=fs.readFileSync(path.join(source1,'src/engine.js'),'utf8');
const importLine='import { quickhull } from "./vendor/quickhull.js";';
if(!r1Source.includes(importLine))throw new Error('Snapshot R1 mudou');
fs.writeFileSync(path.join(vendor,'separation-table-engine.mjs'),r1Source.replace(importLine,'const quickhull = () => { throw new Error("Automatic palette is intentionally disabled in this experiment"); };'));
fs.copyFileSync(path.join(source1,'LICENSE'),path.join(vendor,'separation-table-LICENSE.txt'));
const E=await import('./vendor/separation-table-engine.mjs');
const require=createRequire(import.meta.url);
const S=require(path.join(frozen,'rvanwijnen/spectral.js/spectral.js'));
fs.copyFileSync(path.join(frozen,'rvanwijnen/spectral.js/LICENSE'),path.join(vendor,'spectral-js-LICENSE.txt'));
const P=G**3,px=new Uint8Array(P*3),alpha=new Uint8Array(P).fill(255);
let k=0;
for(let r=0;r<G;r++)for(let g=0;g<G;g++)for(let b=0;b<G;b++){
 px[k++]=Math.round(255*r/(G-1));px[k++]=Math.round(255*g/(G-1));px[k++]=Math.round(255*b/(G-1));
}
function binary(name,a){fs.writeFileSync(path.join(cache,name),Buffer.from(a.buffer,a.byteOffset,a.byteLength));}
if(!fs.existsSync(path.join(cache,'r1_coverage.f32'))){
 console.log('R1_CORE_START',G);
 E.setSolver('exact');
 const cov=E.separateSim({px,alpha,W:G,H:G*G,inkLabs:palette.map(c=>E.rgb2lab(...c)),garmentLab:E.rgb2lab(0,0,0),n:1.7,smooth:.03,hw:{},base:null,opts:{lutG:G,smoothMap:{mu:.003,kappa:0,hid:0,iters:140}}});
 binary('r1_coverage.f32',cov);console.log('R1_CORE_SAVED',cov.length);
}
if(!fs.existsSync(path.join(cache,'r5_spectra.f32'))){
 console.log('SPECTRAL_FEATURES_START',P);
 const spectra=new Float32Array(P*38);
 // Color recebe sRGB 0..255 (sRGB_to_lRGB divide por 255 internamente).
 const white=new S.Color([255,255,255]).R, black=new S.Color([0,0,0]).R;
 if(Math.min(...white)<.9 || Math.max(...black)>1e-8)throw new Error('Spectral input scale smoke check failed');
 for(let i=0;i<P;i++)spectra.set(new S.Color(Array.from(px.subarray(i*3,i*3+3))).R,i*38);
 const inkSpectra=new Float32Array(palette.concat([[0,0,0]]).length*38);
 palette.concat([[0,0,0]]).forEach((c,i)=>inkSpectra.set(new S.Color(c).R,i*38));
 binary('r5_spectra.f32',spectra);binary('r5_palette.f32',inkSpectra);
 console.log('SPECTRAL_FEATURES_SAVED',spectra.length);
}
fs.writeFileSync(path.join(cache,'features_repos.json'),JSON.stringify({grid:G,node_order:'r,g,b; b fastest',palette,fields_r1:8,spectral_bands:38,r1:{solver:'actual snapshot: separateSim + smoothMapSolve',adapter:'Only unused quickhull import disabled; fixed palette, no automatic palette selection',n:1.7,mu:.003,iterations:140,base:null},r5:{source:'actual snapshot: Color.R',input_scale:'sRGB 0..255',endpoint_smoke_check:true,measured:false},installed_motor_modified:false},null,2));
