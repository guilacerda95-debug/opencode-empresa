/* Escritório 3D isométrico do painel OpenCode Empresa.
   Three.js r147 (MIT) + móveis low-poly da Kenney Furniture Kit (CC0, www.kenney.nl).
   Tudo local em /vendor e /ativos; nenhuma requisição externa em execução. */
const ESC3D=(()=>{
'use strict';
const temTHREE=typeof THREE!=='undefined';
const BASE='/ativos/moveis/';
const EQ=[{cx:-0.3,cz:-5.0},{cx:7.6,cz:-5.0}];
const DIR={x:-7.9,z:-5.75};
const CORREDOR_Z=0.35;
/* ===== fallback quando o WebGL/Three não carrega ===== */
function fallback(reais,aviso){
  let box=document.getElementById('ofFb');
  const tela=document.getElementById('tela');if(!tela)return;
  if(!box||!box.isConnected){
    tela.replaceChildren();box=document.createElement('div');box.id='ofFb';box.className='of-fb';
    const h=document.createElement('p');h.className='of-fbt';box.append(h);
    const l=document.createElement('div');l.className='of-fbl';box.append(l);
    const d=document.createElement('p');d.className='of-fbd';d.textContent='Sem WebGL: mostrando a lista dos agentes.';box.append(d);
    tela.append(box);
  }
  box.querySelector('.of-fbt').textContent=aviso||'Escritório 3D indisponível neste ambiente.';
  const l=box.querySelector('.of-fbl');l.replaceChildren();
  (reais||[]).forEach(a=>{
    const b=document.createElement('button');b.type='button';b.className='pji';
    b.textContent=(a.papel||'Agente')+' · '+(ESTADO3[a.estado]||a.estado||'');
    b.onclick=()=>{if(typeof abrirAgente==='function')abrirAgente(a.id)};
    l.append(b);
  });
}
const ESTADO3={trabalhando:'Trabalhando',esperando:'Esperando a equipe',pronto:'Entregou',livre:'Livre',atencao:'Precisa de atenção',parado:'Interrompido'};
if(!temTHREE)return {montar:(reais,o)=>fallback(reais,o&&o.aviso),parar(){},acordar(){},selecionar(){}};

/* ===== configuração do escritório ===== */
const ROUPAS_POR_TIPO={diretor:'topo','tech-lead':'topo',orquestrador:'topo','code-review':'topo',desenvolvedor:'medio',qa:'medio','design-review':'medio',executor:'barato',explorador:'barato'};
const NIVEL_COR={topo:{camisa:'#6d55d9',detalhe:'#c4b5fd'},medio:{camisa:'#1b8fa8',detalhe:'#67e8f9'},barato:{camisa:'#b07c28',detalhe:'#fde68a'},outro:{camisa:'#55556e',detalhe:'#cbd5e1'}};
const PELES=['#f1c7a0','#dba67c','#c4885c','#8d5b3d','#f6d7bd'];
const CABELOS=['#241c35','#1c2233','#4b3524','#33241a','#7a4a21','#111322','#9a6b2c','#6b6f80'];
const PAPEL_NOME={diretor:'Diretor',orquestrador:'Orquestrador','tech-lead':'Tech Lead',desenvolvedor:'Desenvolvedor',executor:'Executor',explorador:'Explorador','code-review':'Code Review',qa:'QA','design-review':'Design Review'};
const AMB_TIPOS=['desenvolvedor','desenvolvedor','qa','design-review','code-review','tech-lead','executor','explorador','orquestrador'];
const SLOTS=[],SLOT_POR_CHAVE={};
(function(){
  const add=s=>{SLOTS.push(s);SLOT_POR_CHAVE[s.key]=s};
  const mesaZ=0.72;   /* cadeira atras da mesa, de frente para a camera (+z) */
  add({key:'dir',eq:-1,idx:-1,desk:{x:DIR.x,z:DIR.z},seat:{x:DIR.x,z:DIR.z-mesaZ},
       aten:{x:DIR.x+0.62,z:DIR.z-mesaZ},lane:{x:DIR.x+1.6,z:DIR.z-mesaZ},corredor:DIR.x+1.6});
  EQ.forEach((c,ei)=>{
    for(let i=0;i<6;i++){
      const col=i%3,row=(i/3)|0,x=c.cx+(col-1)*2.3,z=c.cz+(row?1.25:-1.25),laneX=c.cx+[-1.15,1.15,3.42][col];
      add({key:ei+':'+i,eq:ei,idx:i,col,row,desk:{x,z},seat:{x,z:z-mesaZ},
           aten:{x:x+0.56,z:z-mesaZ},lane:{x:laneX,z:z-mesaZ},corredor:laneX});
    }
  });
})();
const ALT_MESA=0.84, ALT_TELA=1.11;
const VEL_AG=1.85, ENTREGA={x:-6.95,z:-4.2};
const PASSEIOS=[{x:3.2,z:6.2},{x:-1.8,z:6.2},{x:10.6,z:3.4},{x:10.6,z:5.4},{x:-6.2,z:3.8},{x:-6.2,z:6.8},{x:-10.4,z:3.9}];
const MOVEIS={desk:1.6,chairDesk:.52,chairRounded:.52,computerScreen:.62,computerKeyboard:.44,computerMouse:.11,laptop:.42,
  bookcaseClosed:.95,bookcaseOpen:.95,bookcaseOpenLow:.95,plantSmall1:.5,plantSmall2:.5,plantSmall3:.5,pottedPlant:.62,
  loungeSofaLong:1.75,loungeChair:.8,loungeChairRelax:.78,loungeSofaOttoman:.62,tableCoffee:1.3,tableCoffeeSquare:.95,
  kitchenCoffeeMachine:.34,kitchenFridge:.82,kitchenCabinet:.86,kitchenCabinetDrawer:.86,kitchenCabinetUpper:.86,kitchenSink:.86,
  stoolBar:.4,lampRoundFloor:.42,lampRoundTable:.28,televisionModern:1.12,cabinetTelevision:1.5,
  cardboardBoxClosed:.5,cardboardBoxOpen:.5,trashcan:.3,sideTable:.55,speakerSmall:.22,books:.3};
const PAL_MOB={wood:'#a77a55',woodDark:'#7b583e',metal:'#7c88b6',metalMedium:'#5b678f',metalDark:'#2d3350',
  metalLight:'#d8def2',carpet:'#5564c6',carpetDarker:'#3d4791',carpetWhite:'#e7eaff',plant:'#3fcf9c',
  glass:'#8fd8ff',lamp:'#fff1b8',_defaultMat:'#9aa3c7'};
let tela=null,cv=null,lbl=null,zonaBox=null,hud=null,msgBox=null;
let renderer=null,scene=null,camera=null,mundo=null,luzSol=null,ceuMesh=null,ceuT=0;
let iniciado=false,rodando=false,reduz=false,falhou=false,ultimoQuadro=0,tAcum=0,ultimoCeu=0;
let modelos={},ent=[],gato=null,selId=null,reaisPend=[],avisoPend='',anelSel=null;
let tAnim=0;
const materialCache=new Map(),MAT_BASE=new Map();
const Y=new THREE.Vector3(),V=new THREE.Vector3(),RAY=new THREE.Raycaster();
const camAlvo=new THREE.Vector3(0,1.15,0);
function M(c,o){
  const k=c+'|'+(o?JSON.stringify(o):'');
  let m=materialCache.get(k);
  if(!m){m=new THREE.MeshStandardMaterial(Object.assign({color:c,roughness:.86,metalness:.02},o||{}));materialCache.set(k,m)}
  return m;
}
function B(c){return new THREE.MeshBasicMaterial({color:c})}
function bx(w,h,d,x,y,z,m,mae,nsombra){
  const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);
  o.position.set(x,y,z);if(!nsombra){o.castShadow=true;o.receiveShadow=true}
  if(mae)mae.add(o);return o;
}
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0}

/* ===== carga dos móveis Kenney (OBJ+MTL) ===== */
function carregarModelo(nome){
  return new Promise(res=>{
    if(!THREE.MTLLoader||!THREE.OBJLoader||!MOVEIS[nome])return res();
    const ml=new THREE.MTLLoader();ml.setPath(BASE);
    ml.load(nome+'.mtl',m=>{
      m.preload();
      /* paleta do painel no lugar das cores saturadas originais */
      Object.keys(m.materials).forEach(k=>{
        const mm=m.materials[k];if(!mm)return;
        const nm=(mm.name||k).toLowerCase(),cor=PAL_MOB[nm];
        if(cor&&mm.color)mm.color.setStyle(cor);
        if(mm.specular)mm.specular.setRGB(.08,.08,.12);
        if(mm.shininess!=null)mm.shininess=18;
        if(nm==='lamp'&&mm.emissive)mm.emissive.setStyle('#b45309');
        if(nm==='glass'){mm.transparent=true;mm.opacity=.45;mm.depthWrite=false}
      });
      const ol=new THREE.OBJLoader();ol.setMaterials(m);ol.setPath(BASE);
      ol.load(nome+'.obj',g=>{
        g.updateMatrixWorld(true);
        const bb=new THREE.Box3().setFromObject(g),sz=bb.getSize(new THREE.Vector3()),ct=bb.getCenter(new THREE.Vector3());
        const esc=1/Math.max(sz.x,sz.z,0.001);
        const proto=new THREE.Group(),env=new THREE.Group();proto.add(env);env.add(g);
        g.position.set(-ct.x,-bb.min.y,-ct.z);
        env.scale.setScalar(esc);proto.scale.setScalar(MOVEIS[nome]||1);
        g.traverse(o=>{
          if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;
          const ms=Array.isArray(o.material)?o.material:[o.material];
          ms.forEach(mm=>{if(mm&&mm.map){mm.map.encoding=THREE.sRGBEncoding}});
        });
        proto.userData={h:sz.y*esc};
        res(proto);
      },undefined,()=>res());
    },undefined,()=>res());
  });
}
function por(nome,x,z,w,o){
  o=o||{};const pr=modelos[nome];if(!pr)return null;
  const m=pr.clone(true);m.position.set(x,o.y||0,z);m.rotation.y=o.ry||0;
  m.scale.multiplyScalar((w||MOVEIS[nome])/MOVEIS[nome]);
  if(o.rx)m.rotation.x=o.rx;if(o.rz)m.rotation.z=o.rz;
  mundo.add(m);return m;
}
function altura(nome,w){const pr=modelos[nome];return pr?pr.userData.h*(w||MOVEIS[nome])/MOVEIS[nome]:0}

/* ===== cenário: piso, paredes, janelas com céu, divisórias, rugs e gato ===== */
function texturaPiso(){
  const c=document.createElement('canvas');c.width=1024;c.height=768;const x=c.getContext('2d');
  x.fillStyle='#20203e';x.fillRect(0,0,1024,768);
  const tw=1024/24,th=768/18,cs=['#232344','#20203f','#25254a','#1f1f3d','#242447'];
  for(let j=0;j<18;j++)for(let i=0;i<24;i++){x.fillStyle=cs[(i*7+j*13+j*i)%5];x.fillRect(i*tw,j*th,tw,th)}
  x.strokeStyle='#171731';x.lineWidth=1.5;
  for(let i=0;i<=24;i++){x.beginPath();x.moveTo(i*tw,0);x.lineTo(i*tw,768);x.stroke()}
  for(let j=0;j<=18;j++){x.beginPath();x.moveTo(0,j*th);x.lineTo(1024,j*th);x.stroke()}
  const t=new THREE.CanvasTexture(c);t.anisotropy=4;t.encoding=THREE.sRGBEncoding;return t;
}
function texturaCeu(){
  const c=document.createElement('canvas');c.width=320;c.height=144;const x=c.getContext('2d');
  const d=new Date(),hr=d.getHours()+d.getMinutes()/60;let top,bot,sol,noite=false;
  if(hr>=5.5&&hr<8){top='#2b3a7a';bot='#f59e0b';sol='#fde68a'}
  else if(hr>=8&&hr<17){top='#2f6fd6';bot='#9fd7fb';sol='#fef9c3'}
  else if(hr>=17&&hr<19.5){top='#4c1d95';bot='#fb7185';sol='#fde68a'}
  else{top='#080d26';bot='#1b1946';sol='#e2e8f0';noite=true}
  const g=x.createLinearGradient(0,0,0,144);g.addColorStop(0,top);g.addColorStop(1,bot);x.fillStyle=g;x.fillRect(0,0,320,144);
  if(noite){for(let i=0;i<52;i++){x.globalAlpha=(i%3)?.35:.85;x.fillStyle='#fff';x.fillRect((i*67)%318,(i*37)%76,1.6,1.6)}x.globalAlpha=1}
  x.fillStyle=sol;x.beginPath();x.arc(noite?246:238,noite?32:38,noite?8:13,0,7);x.fill();
  if(!noite){x.fillStyle='rgba(255,255,255,.45)';for(let i=0;i<3;i++)x.fillRect(26+i*82,20+(i%2)*15,30,5)}
  let px=0,i=0;
  while(px<320){const bw=16+(i*11)%22,bh=22+(i*17)%46;x.fillStyle=noite?'#0c1130':'#2d4275';x.fillRect(px,144-bh,bw,bh);
    if(noite){for(let j=0;j<4;j++){x.fillStyle=(i+j)%2?'#fcd34d':'#93c5fd';x.fillRect(px+3+(j%2)*7,144-bh+5+((j/2)|0)*9,3,3)}}px+=bw+2;i++}
  const t=new THREE.CanvasTexture(c);t.encoding=THREE.sRGBEncoding;return t;
}
function criarGato(){
  const g=new THREE.Group(),cor='#e8a14a',escuro='#b86b28';
  const corpo=M(cor,{roughness:.9}),escM=M(escuro,{roughness:.9});
  bx(0.46,0.21,0.23,0,0.22,0,corpo,g);
  bx(0.23,0.21,0.23,0.31,0.33,0,corpo,g);
  bx(0.07,0.1,0.07,0.26,0.47,0.065,escM,g);bx(0.07,0.1,0.07,0.26,0.47,-0.065,escM,g);
  const olho=B(0x151524);bx(0.02,0.04,0.05,0.428,0.35,0.05,olho,g,true);bx(0.02,0.04,0.05,0.428,0.35,-0.05,olho,g,true);
  bx(0.05,0.03,0.05,0.435,0.29,0,escM,g,true);
  const rabo=new THREE.Group();rabo.position.set(-0.23,0.28,0);g.add(rabo);
  bx(0.06,0.06,0.32,0,0.02,-0.16,escM,rabo);
  [[-0.15,0.075],[0.15,0.075],[-0.15,-0.075],[0.15,-0.075]].forEach(([x,z])=>bx(0.07,0.15,0.07,x,0.075,z,escM,g));
  g.traverse(o=>{if(o.isMesh)o.castShadow=true});
  return {g,rabo,x:1.6,z:3.4,ang:0,alvoX:4.5,alvoZ:3.8,espera:1,fase:0,rota:null,rotaI:0};
}
function construirCenario(){
  const parede=M('#1b1c38',{roughness:.95}),div=M('#22234a',{roughness:.95}),neon=B('#7c3aed'),neon2=B('#22d3ee');
  bx(24.7,0.4,18.7,0,-0.2,0,M('#0f1022',{roughness:1}),mundo);
  const chao=new THREE.Mesh(new THREE.PlaneGeometry(24,18),new THREE.MeshStandardMaterial({map:texturaPiso(),roughness:.93,metalness:.02}));
  chao.rotation.x=-Math.PI/2;chao.position.y=0.003;chao.receiveShadow=true;mundo.add(chao);
  /* moldura neon do piso (corte isométrico) */
  [[0,9.4,24.9,0.12,'#5b21b6'],[0,-9.46,24.9,0.12,'#5b21b6']].forEach(([x,z,w,d,c])=>bx(w,0.07,d,x,0.02,z,B(c),mundo,true));
  [[12.4,0,0.12,18.9,'#5b21b6'],[-12.38,0,0.12,18.9,'#5b21b6']].forEach(([x,z,w,d,c])=>bx(w,0.07,d,x,0.02,z,B(c),mundo,true));
  /* parede do fundo (z=-9.15) com 3 janelas */
  const jan=[-9.6,-6.2,-2.0,1.4,5.9,9.3];
  [[-12,-9.6],[-6.2,-2.0],[1.4,5.9],[9.3,12]].forEach(([a,b])=>bx(b-a,3.0,0.3,(a+b)/2,1.5,-9.15,parede,mundo));
  for(let i=0;i<3;i++){
    const x0=jan[i*2],x1=jan[i*2+1],cx=(x0+x1)/2,l=x1-x0;
    bx(l,1.0,0.3,cx,0.5,-9.15,parede,mundo);bx(l,0.5,0.3,cx,2.75,-9.15,parede,mundo);
    const ceu=new THREE.Mesh(new THREE.PlaneGeometry(l-0.06,1.48),new THREE.MeshBasicMaterial({map:texturaCeu()}));
    ceu.position.set(cx,1.75,-9.0);mundo.add(ceu);ceuMesh=ceu;
    const fr=M('#3d3d72',{roughness:.6});
    bx(0.08,1.56,0.14,x0,1.75,-8.93,fr,mundo);bx(0.08,1.56,0.14,x1,1.75,-8.93,fr,mundo);
    bx(l+0.08,0.08,0.14,cx,2.51,-8.93,fr,mundo);bx(l+0.16,0.1,0.26,cx,0.97,-8.88,fr,mundo);
    bx(0.06,1.5,0.1,cx,1.75,-8.94,fr,mundo);
  }
  bx(24.3,0.09,0.38,0,3.04,-9.15,neon,mundo,true);
  bx(23.2,0.035,0.42,0,3.0,-9.15,neon2,mundo,true);
  /* parede oeste (x=-12.15) */
  bx(0.3,3.0,18.3,-12.15,1.5,0,parede,mundo);
  bx(0.38,0.09,18.3,-12.15,3.04,0,neon,mundo,true);
  [[-8.6,-5.6],[-2.4,0.6],[3.8,6.8]].forEach(([a,b])=>bx(0.08,2.1,0.5,-11.97,1.55,(a+b)/2,M('#292a58'),mundo));
  bx(0.05,1.8,0.14,-11.91,1.55,-7.1,neon2,mundo,true);bx(0.05,1.8,0.14,-11.91,1.55,-1.0,neon2,mundo,true);
  /* divisórias baixas entre as salas */
  [-4.15,3.65].forEach(x=>{
    bx(0.16,1.9,4.4,x,0.95,-6.8,div,mundo);
    bx(0.22,0.07,4.4,x,1.93,-6.8,B('#7c3aed'),mundo,true);
    bx(0.3,0.12,4.5,x,0.06,-6.8,M('#3b3b6e'),mundo);
  });
  /* tapetes de zoneamento com borda */
  const tapete=(x,z,w,d,cor,borda)=>{
    bx(w,0.02,d,x,0.012,z,M(cor),mundo).receiveShadow=true;
    [[x,z-d/2,0.05,d,0],[x,z+d/2,0.05,d,0]].forEach(([a,b2,ww,dd])=>bx(ww,0.024,dd+0.03,a,0.016,b2,B(borda),mundo,true));
    [[x-w/2,z,0.05,d,0],[x+w/2,z,0.05,d,0]].forEach(([a,b2,ww,dd])=>bx(ww,0.024,dd,a,0.016,b2,B(borda),mundo,true));
  };
  tapete(EQ[0].cx,-5.1,7.2,6.6,'#222a54','#34408a');
  tapete(EQ[1].cx,-5.1,7.2,6.6,'#252657','#3c3a95');
  tapete(-7.9,-5.2,7.4,6.9,'#2b2458','#493a9e');
  bx(22,0.015,1.25,0,0.013,0.35,M('#28284f'),mundo).receiveShadow=true;
  [[0,9.3,22.1,0.035],[0,-8.6,22.1,0.035],[-11.05,0.35,0.035,1.28],[11.05,0.35,0.035,1.28]].forEach(([x,z,w,d])=>bx(w,0.02,d,x,0.022,z,B('#3c3c7c'),mundo,true));
  /* tapete redondo do lounge */
  const tapeteC=new THREE.Mesh(new THREE.CircleGeometry(2.3,48),M('#28234f'));
  tapeteC.rotation.x=-Math.PI/2;tapeteC.position.set(0.8,0.021,4.15);tapeteC.receiveShadow=true;mundo.add(tapeteC);
  const anel=new THREE.Mesh(new THREE.RingGeometry(2.02,2.3,56),B('#443a8c'));
  anel.rotation.x=-Math.PI/2;anel.position.set(0.8,0.026,4.15);mundo.add(anel);
  const anel2=new THREE.Mesh(new THREE.RingGeometry(1.98,2.02,56),B('#22d3ee'));
  anel2.rotation.x=-Math.PI/2;anel2.position.set(0.8,0.03,4.15);mundo.add(anel2);
  /* azulejo da copa */
  bx(6.0,0.018,7.3,8.78,0.011,5.15,M('#1d2747'),mundo).receiveShadow=true;
  [[8.78,1.48,6.1,0.04],[8.78,8.82,6.1,0.04],[5.76,5.15,0.04,7.35],[11.8,5.15,0.04,7.35]].forEach(([x,z,w,d])=>bx(w,0.022,d,x,0.021,z,B('#2c4377'),mundo,true));
  /* faixa da biblioteca */
  bx(7.5,0.015,6.6,-8.35,0.011,5.45,M('#231f3e'),mundo).receiveShadow=true;
  /* quadros brancos das equipes e quadro na sala do diretor */
  EQ.forEach(c=>{
    const qx=c.cx;
    bx(0.08,1.25,0.08,qx-1.0,0.625,-8.62,M('#3d3d6e'),mundo);bx(0.08,1.25,0.08,qx+1.0,0.625,-8.62,M('#3d3d6e'),mundo);
    bx(2.34,1.24,0.07,qx,1.75,-8.66,M('#4b4b86'),mundo);
    bx(2.2,1.1,0.08,qx,1.75,-8.63,M('#eef0fb',{roughness:.6}),mundo);
    [[-0.72,1.98,0.34,0.2,'#fcd34d'],[-0.36,1.86,0.26,0.13,'#22d3ee'],[0.08,2.0,0.32,0.2,'#a78bfa'],[0.5,1.7,0.28,0.13,'#34d399'],[0.72,1.98,0.26,0.17,'#f472b6']].forEach(([dx,dy,ww,hh,cor])=>{
      bx(ww,hh,0.02,qx+dx,dy,-8.585,B(cor),mundo,true);
    });
    bx(0.62,0.05,0.02,qx-0.35,1.45,-8.585,B('#94a3b8'),mundo,true);bx(0.8,0.05,0.02,qx+0.2,1.36,-8.585,B('#94a3b8'),mundo,true);
  });
  bx(1.9,1.15,0.07,-7.9,2.0,-8.97,M('#4b4b86'),mundo);
  bx(1.74,0.99,0.08,-7.9,2.0,-8.93,M('#2f2b7a',{roughness:.6}),mundo);
  bx(1.2,0.1,0.02,-7.9,2.14,-8.88,B('#a78bfa'),mundo,true);bx(0.8,0.1,0.02,-8.1,1.9,-8.88,B('#7c3aed'),mundo,true);
  bx(0.46,0.06,0.02,-7.4,2.14,-8.88,B('#22d3ee'),mundo,true);
  /* luminárias suspensas (barras finas) */
  const barra=M('#15162c',{roughness:.7});
  [-0.3,7.6].forEach(cx=>{
    [-1,1].forEach(d=>{
      bx(2.1,0.06,0.14,cx+d*1.3,3.42,-5.0,barra,mundo,true);
      bx(1.95,0.025,0.09,cx+d*1.3,3.385,-5.0,B('#f3e8ff'),mundo,true);
    });
  });
  bx(2.2,0.06,0.14,-7.9,3.42,-4.9,barra,mundo,true);bx(2.05,0.025,0.09,-7.9,3.385,-4.9,B('#f3e8ff'),mundo,true);
  gato=criarGato();gato.g.position.set(gato.x,0,gato.z);mundo.add(gato.g);
}

/* ===== inicialização: canvas, cena, câmera ortográfica isométrica, luzes ===== */
function iniciar(){
  tela=document.getElementById('tela');if(!tela||iniciado||falhou)return !falhou;
  reduz=typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  cv=document.createElement('canvas');cv.id='of3d';cv.setAttribute('role','img');cv.setAttribute('aria-label','Escritório 3D dos agentes');tela.append(cv);
  lbl=document.createElement('div');lbl.id='pixlbl';tela.append(lbl);
  zonaBox=document.createElement('div');zonaBox.id='ofzona';zonaBox.setAttribute('aria-hidden','true');tela.append(zonaBox);
  hud=document.createElement('div');hud.id='ofhud';hud.innerHTML='<span class="lg"><b class="b-at">!</b> atenção</span><span class="lg"><b class="b-es">…</b> esperando</span><span class="lg"><b class="b-ok">✓</b> entregue</span><span class="dica">Clique em uma pessoa para ver o andamento.</span>';tela.append(hud);
  msgBox=document.createElement('div');msgBox.id='ofaviso';msgBox.hidden=true;tela.append(msgBox);
  try{renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true,powerPreference:'high-performance'})}
  catch(e){falhou=true;cv.remove();return false}
  iniciado=true;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5));
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  renderer.outputEncoding=THREE.sRGBEncoding;renderer.setClearColor(0x000000,0);
  scene=new THREE.Scene();mundo=new THREE.Group();scene.add(mundo);
  camera=new THREE.OrthographicCamera(-12,12,10,-10,0.1,200);
  camera.position.copy(camAlvo).add(new THREE.Vector3(1,1,1).normalize().multiplyScalar(72));camera.lookAt(camAlvo);
  scene.add(new THREE.HemisphereLight(0xd7dcff,0x2a2347,0.92));
  luzSol=new THREE.DirectionalLight(0xfff0dc,1.18);luzSol.position.set(14,24,10);luzSol.castShadow=true;
  luzSol.shadow.mapSize.set(2048,2048);
  const sc=luzSol.shadow.camera;sc.left=-21;sc.right=21;sc.top=19;sc.bottom=-19;sc.near=1;sc.far=75;luzSol.shadow.bias=-0.0005;luzSol.shadow.normalBias=0.025;
  scene.add(luzSol);
  const preenche=new THREE.DirectionalLight(0x7f9cff,0.4);preenche.position.set(-14,10,-6);scene.add(preenche);
  construirCenario();
  const anel=new THREE.Mesh(new THREE.RingGeometry(.36,.46,28),B('#a78bfa'));anel.rotation.x=-Math.PI/2;anel.position.y=.035;anel.visible=false;mundo.add(anel);anelSel=anel;
  Promise.all(Object.keys(MOVEIS).map(n=>carregarModelo(n).then(p=>{if(p)modelos[n]=p}))).then(()=>{
    if(falhou)return;construirMoveis();sujo=true;
    if(reduz)quadro(0);else acordar();
  });
  zonaBox.innerHTML='<span class="zl" data-a="dir">Diretoria</span><span class="zl" data-a="e0">Equipe 1</span><span class="zl" data-a="e1">Equipe 2</span><span class="zl" data-a="lou">Lounge</span><span class="zl" data-a="cop">Copa</span><span class="zl" data-a="bib">Biblioteca</span>';
  addEventListener('resize',ajustar);
  if(typeof ResizeObserver==='function'){try{new ResizeObserver(ajustar).observe(tela)}catch(e){}}
  document.addEventListener('visibilitychange',acordar);
  cv.addEventListener('pointermove',sobreCanvas);
  cv.addEventListener('click',cliqueCanvas);
  cv.addEventListener('pointerleave',()=>{if(cv)cv.style.cursor=''});
  ajustar();
  if(reduz){rodando=false;quadro(0);return true}
  rodando=true;ultimoQuadro=performance.now();requestAnimationFrame(laco);return true;
}
let sujo=true;
function ajustar(){
  if(!renderer||!tela)return;
  const w=Math.max(160,tela.clientWidth||320),h=Math.max(160,tela.clientHeight||320);
  renderer.setSize(w,h,false);
  const asp=w/h,meiaH=Math.max(10.9,16.8/asp);
  camera.left=-meiaH*asp;camera.right=meiaH*asp;camera.top=meiaH;camera.bottom=-meiaH;
  camera.lookAt(camAlvo);camera.updateProjectionMatrix();sujo=true;posicionar();
  if(reduz&&iniciado)quadro(0);
}
/* ===== personagens low-poly procedurais ===== */
const COR_ESTADO={trabalhando:'#22d3ee',esperando:'#fcd34d',atencao:'#f87171',pronto:'#34d399',parado:'#94a3b8',livre:'#62628a'};
const SIMBOLO={trabalhando:'',esperando:'…',atencao:'!',pronto:'✓',parado:'‖',livre:''};
const matsBolha={},matsLed={};
function matBolha(s){
  if(matsBolha[s])return matsBolha[s];
  const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');
  x.fillStyle={'!':'#f87171','…':'#fcd34d','✓':'#34d399','‖':'#94a3b8'}[s]||'#a78bfa';
  x.beginPath();x.arc(32,27,21,0,7);x.fill();x.beginPath();x.moveTo(22,44);x.lineTo(32,60);x.lineTo(40,44);x.closePath();x.fill();
  x.fillStyle='#14142a';x.font='700 32px "Segoe UI",Arial,sans-serif';x.textAlign='center';x.textBaseline='middle';x.fillText(s,32,28);
  const t=new THREE.CanvasTexture(c);t.encoding=THREE.sRGBEncoding;
  return matsBolha[s]=new THREE.SpriteMaterial({map:t,transparent:true,depthTest:false,depthWrite:false});
}
function matLed(e){if(!matsLed[e])matsLed[e]=B(COR_ESTADO[e]||'#62628a');return matsLed[e]}
function criarEnt(a,slot){
  const nivel=NIVEL_COR[a.nivel]?a.nivel:'outro',cor=NIVEL_COR[nivel];
  const h=hash(String(a.id)+'|'+(a.tipo||'')),pele=PELES[h%PELES.length],cabelo=CABELOS[(h>>>3)%CABELOS.length];
  const cam=M(cor.camisa,{roughness:.82}),det=M(cor.detalhe,{roughness:.72}),pe=M(pele,{roughness:.94}),ca=M(cabelo,{roughness:.92});
  const esc=M('#17182a',{roughness:.7}),cal=M('#2a2c4d',{roughness:.92}),sap=M('#141527',{roughness:.85});
  const g=new THREE.Group();g.position.set(slot.seat.x,0,slot.seat.z);
  const corpo=new THREE.Group();g.add(corpo);
  /* pernas articuladas: sentam na cadeira ou andam pelo escritório */
  const perna=lado=>{const q=new THREE.Group();q.position.set(lado*.115,.53,0);corpo.add(q);
    bx(.15,.28,.16,0,-.14,0,cal,q);
    const j=new THREE.Group();j.position.set(0,-.28,0);q.add(j);
    bx(.14,.28,.14,0,-.14,0,cal,j);bx(.17,.08,.25,0,-.31,.045,sap,j);return {q,j}};
  const pE=perna(-1),pD=perna(1);
  /* tronco, crachá e pescoço */
  bx(.32,.36,.19,0,.77,0,cam,corpo);bx(.11,.08,.02,.065,.8,.101,det,corpo);bx(.11,.09,.11,0,.97,0,pe,corpo);
  /* cabeça */
  const cab=new THREE.Group();cab.position.set(0,1.14,0);corpo.add(cab);
  bx(.30,.28,.27,0,0,0,pe,cab);
  bx(.325,.10,.295,0,.125,-.008,ca,cab);bx(.32,.18,.08,0,.02,-.125,ca,cab);bx(.28,.045,.03,0,.085,.132,ca,cab);
  if((h>>>6)%3===0){bx(.06,.24,.18,-.152,-.045,-.03,ca,cab);bx(.06,.24,.18,.152,-.045,-.03,ca,cab)}
  bx(.042,.055,.02,-.074,.008,.136,esc,cab,true);bx(.042,.055,.02,.074,.008,.136,esc,cab,true);
  /* braços com pivô no ombro */
  const braco=lado=>{const b=new THREE.Group();b.position.set(lado*.205,.905,.02);corpo.add(b);
    bx(.095,.25,.10,0,-.115,0,cam,b);bx(.085,.08,.10,0,-.275,0,pe,b);return b};
  const bE=braco(-1),bD=braco(1);
  /* balão de estado e barra de luz sobre o monitor */
  const bolha=new THREE.Sprite(matBolha('!'));bolha.scale.setScalar(.34);bolha.position.set(0,1.56,0);bolha.visible=false;g.add(bolha);
  const d=slot.desk,led=bx(.36,.045,.05,d.x,ALT_MESA+.52,d.z+.2,matLed('trabalhando'),mundo,true);
  mundo.add(g);
  return {id:String(a.id),slot,tipo:a.tipo||'',nivel,g,corpo,cab,bE,bD,pE,pD,bolha,led,estado:'livre',papel:'',modelo:'',agora:'',fase:(h%628)/100,x:slot.seat.x,z:slot.seat.z,rot:0,px:null,py:null,pr:0,lbl:null,onde:'mesa',caminho:[],pausa:0,prox:2+((h>>>8)%9),andando:false,entregueOk:false};
}
function animarEnt(e,t){
  const est=e.estado,ph=t+e.fase;let axE=-1.05,axD=-1.05,azD=0,ay=0,rhX=0,rhY=0;
  if(e.andando){
    const s=Math.sin(t*11+ph);axE=-.1+.55*s;axD=-.1-.55*s;ay=.035*Math.abs(s);rhY=0;rhX=0;
  }else if(est==='trabalhando'&&e.onde==='mesa'){
    axE=-1.14+Math.sin(t*12+ph)*.17;axD=-1.14+Math.sin(t*12+ph+Math.PI)*.17;
    ay=.012*Math.sin(t*3.4+ph);rhX=.07*Math.sin(t*2.2+ph);rhY=.06*Math.sin(t*1.4+ph);
  }else if(est==='esperando'&&e.onde==='mesa'){
    axE=-.96+.03*Math.sin(t*1.5+ph);axD=-.96-.03*Math.sin(t*1.5+ph);rhY=.42*Math.sin(t*.75+ph);
  }else if(est==='atencao'){
    axE=-.98;axD=-.25;azD=2.45+.3*Math.sin(t*8+ph);rhY=.1*Math.sin(t*3+ph);
  }else if(est==='pronto'||est==='livre'||e.onde!=='mesa'){
    axE=-.74+Math.sin(t*1.8+ph)*.03;axD=-.74-.03*Math.sin(t*1.8+ph);ay=.008*Math.sin(t*2+ph);rhY=.16*Math.sin(t*.6+ph);
  }else{axE=-.5;axD=-.5;rhX=.24;rhY=-.15}
  e.bE.rotation.x=axE;e.bD.rotation.x=axD;e.bD.rotation.z=azD;
  if(e.andando){
    const s=Math.sin(t*11+ph);
    e.pE.q.rotation.x=s*.55;e.pD.q.rotation.x=-s*.55;
    e.pE.j.rotation.x=Math.max(0,-s)*.6;e.pD.j.rotation.x=Math.max(0,s)*.6;
  }else{
    const sent=e.onde==='mesa'?-1.25:0;
    e.pE.q.rotation.x=e.pD.q.rotation.x=sent;e.pE.j.rotation.x=e.pD.j.rotation.x=-sent;
  }
  e.corpo.position.y=ay;e.cab.rotation.x=rhX;e.cab.rotation.y=rhY;
  const sym=SIMBOLO[est]||'';
  if(sym){e.bolha.visible=true;e.bolha.material=matBolha(sym);e.bolha.position.y=1.56+.045*Math.sin(t*3.2+ph)}
  else e.bolha.visible=false;
  if(e.led)e.led.material=matLed(est);
}

/* ===== locomoção: entregar ao diretor e passear pelo escritório ===== */
let moveu=false;
function rotaIda(e,alvo){
  const s=e.slot,pts=[];
  if(e.onde==='mesa'){pts.push({x:s.lane.x,z:s.lane.z},{x:s.corredor,z:CORREDOR_Z})}
  else if(Math.abs(e.z-CORREDOR_Z)>.2)pts.push({x:e.x,z:CORREDOR_Z});
  if(Math.abs(alvo.z-CORREDOR_Z)>.2)pts.push({x:alvo.x,z:CORREDOR_Z});
  pts.push({x:alvo.x,z:alvo.z});
  return pts;
}
function rotaMesa(e){
  const s=e.slot,pts=[];
  if(Math.abs(e.z-CORREDOR_Z)>.2)pts.push({x:e.x,z:CORREDOR_Z});
  pts.push({x:s.corredor,z:CORREDOR_Z},{x:s.lane.x,z:s.lane.z},{x:s.seat.x,z:s.seat.z});
  return pts;
}
function pontoEntrega(e){const h=hash(e.id);return {x:ENTREGA.x+((h%3)-1)*.62,z:ENTREGA.z+(((h>>>3)%2))*.62}}
function irPara(e,alvo,destino){
  e.caminho=rotaIda(e,alvo);e.destino=destino;e.andando=true;e.onde='andando';e.pausa=0;moveu=true;
}
function querMesa(e){
  const s=e.estado;
  return e.slot.key==='dir'||s==='trabalhando'||s==='esperando'||s==='atencao'||s==='parado';
}
function irPasseio(e){
  for(let k=0;k<PASSEIOS.length;k++){
    const p=PASSEIOS[(Math.random()*PASSEIOS.length)|0];
    if(Math.hypot(p.x-e.x,p.z-e.z)>2.2){irPara(e,p,'passeio');return true}
  }
  return false;
}
function irMesa(e){e.destino='mesa';e.caminho=rotaMesa(e);e.andando=true;e.onde='andando';e.pausa=0;moveu=true}
function chegouEnt(e){
  e.andando=false;e.onde=e.destino||'mesa';
  if(e.onde==='mesa'){
    const s=e.slot;e.x=s.seat.x;e.z=s.seat.z;e.rot=0;e.g.position.set(e.x,0,e.z);e.g.rotation.y=0;
    e.pausa=0;e.prox=1.2+Math.random()*2.5;
  }else if(e.onde==='entrega'){
    const d=SLOTS[0].seat;e.rot=Math.atan2(d.x-e.x,d.z-e.z);e.g.rotation.y=e.rot;e.pausa=1.6;
  }else e.pausa=2.5+Math.random()*3.5;
  moveu=true;
}
function moverEnt(e,dt){
  if(e.andando){
    const p=e.caminho[0];
    if(!p){chegouEnt(e);return}
    const dx=p.x-e.x,dz=p.z-e.z,d=Math.hypot(dx,dz);
    if(d<.07){e.caminho.shift();if(!e.caminho.length)chegouEnt(e);return}
    const passo=Math.min(d,VEL_AG*dt);e.x+=dx/d*passo;e.z+=dz/d*passo;
    const alvo=Math.atan2(dx,dz),dif=alvo-e.rot;e.rot+=Math.atan2(Math.sin(dif),Math.cos(dif))*Math.min(1,dt*10);
    e.g.position.set(e.x,0,e.z);e.g.rotation.y=e.rot;moveu=true;return;
  }
  if(e.pausa>0){e.pausa-=dt;if(e.pausa>0)return}
  if(e.onde==='entrega'||e.onde==='passeio'){
    /* quem terminou o serviço continua circulando; só volta para a mesa quando precisa trabalhar */
    if(!querMesa(e)&&irPasseio(e))return;
    irMesa(e);return;
  }
  if(e.onde!=='mesa')return;
  const dir=e.slot.key==='dir',antes=e.estAnt;e.estAnt=e.estado;
  if(e.estado==='trabalhando'){
    if(antes!=='trabalhando'){e.entregueOk=false;e.entregaEm=dir?0:3+Math.random()*4}
    if(!dir&&!e.entregueOk){e.entregaEm-=dt;if(e.entregaEm<=0){e.entregueOk=true;irPara(e,pontoEntrega(e),'entrega');return}}
  }else if(e.estado==='pronto'&&!dir&&!e.entregueOk){
    e.entregueOk=true;irPara(e,pontoEntrega(e),'entrega');return;
  }else if(e.estado!=='pronto'){e.entregueOk=false;e.entregaEm=null}
  if(!dir&&(e.estado==='livre'||(e.estado==='pronto'&&e.entregueOk))){
    e.prox-=dt;
    if(e.prox<=0){
      if(irPasseio(e))return;
      e.prox=1;
    }
  }
}

/* ===== gato passeando pelo corredor e pelas salas ===== */
const ROTA_GATO=[[2.6,.6],[-2.9,.6],[-2.9,8.05],[-10.35,8.05],[-10.35,2.35],[-7.4,.65],[2.6,.65],[6.2,.85],[6.2,8.15],[10.85,8.15],[10.85,1.15],[6.2,.85],[2.6,.6]];
function animarGato(t,dt){
  const g=gato;if(!g)return;
  const alvo=ROTA_GATO[g.rotaI%ROTA_GATO.length],dx=alvo[0]-g.x,dz=alvo[1]-g.z,dist=Math.hypot(dx,dz);
  let andando=false;
  if(g.espera>0)g.espera-=dt;
  else if(dist<.09){g.rotaI=(g.rotaI+1)%ROTA_GATO.length;g.espera=1.2+Math.random()*2.6}
  else if(dt>0){
    const passo=Math.min(dist,1.05*dt);g.x+=dx/dist*passo;g.z+=dz/dist*passo;
    const ang=Math.atan2(-dz,dx),dif=ang-g.ang;g.ang+=Math.atan2(Math.sin(dif),Math.cos(dif))*Math.min(1,dt*7);
    g.fase+=dt*10;andando=true;
  }
  g.g.position.set(g.x,andando?Math.abs(Math.sin(g.fase))*.045:0,g.z);
  g.g.rotation.y=g.ang;g.g.rotation.z=andando?Math.sin(g.fase)*.055:0;
  if(g.rabo)g.rabo.rotation.y=Math.sin(t*2.4+g.fase*.25)*.55;
}
function animarMundo(dt){
  tAnim+=dt;const t=tAnim;moveu=false;
  for(const e of ent){moverEnt(e,dt);animarEnt(e,t)}
  if(anelSel&&anelSel.visible&&selId!=null){const e=ent.find(x=>x.id===selId);if(e)anelSel.position.set(e.x,.035,e.z)}
  animarGato(t,dt);
  return moveu;
}

/* ===== móveis Kenney: estações, copa, lounge e biblioteca ===== */
function construirMoveis(){
  if(!mundo)return;
  SLOTS.forEach(s=>{
    const d=s.desk;
    por('desk',d.x,d.z,1.6,{ry:0});
    por('chairDesk',s.seat.x,s.seat.z,.52,{ry:0});
    por('computerScreen',d.x,d.z+.2,.62,{y:ALT_MESA,ry:Math.PI});
    por('computerKeyboard',d.x,d.z-.22,.44,{y:ALT_MESA,ry:0});
    por('computerMouse',d.x+.31,d.z-.2,.11,{y:ALT_MESA,ry:.15});
  });
  /* copa */
  const copaH=altura('kitchenCabinet',.86)||.86;
  por('kitchenFridge',6.12,2.14,.82);
  por('kitchenCabinetDrawer',7.02,2.14,.86);
  por('kitchenSink',7.9,2.14,.86);
  por('kitchenCabinet',8.78,2.14,.86);
  por('kitchenCabinet',9.66,2.14,.86);
  por('kitchenCoffeeMachine',8.9,2.2,.34,{y:copaH});
  por('kitchenBar',8.8,3.1,1.6);
  por('stoolBar',8.2,3.72,.4,{ry:Math.PI});
  por('stoolBar',8.8,3.72,.4,{ry:Math.PI});
  por('stoolBar',9.4,3.72,.4,{ry:Math.PI});
  por('trashcan',5.95,3.15,.3);
  por('pottedPlant',11.35,2.25,.62);
  /* lounge */
  const tvH=altura('cabinetTelevision',1.5)||.55,telH=altura('tableCoffee',1.2)||.42,sideH=altura('sideTable',.55)||.5;
  por('loungeSofaLong',.9,5.45,1.75,{ry:Math.PI});
  por('loungeChair',-1.05,4.15,.8,{ry:Math.PI/2});
  por('loungeSofaOttoman',2.55,4.35,.62,{ry:0});
  por('tableCoffee',.85,4.0,1.2);
  por('laptop',.55,4.0,.42,{y:telH,ry:.35});
  por('books',1.22,3.95,.3,{y:telH,ry:-.3});
  por('cabinetTelevision',.9,2.45,1.5);
  por('televisionModern',.9,2.45,1.12,{y:tvH,ry:Math.PI});
  por('speakerSmall',-.1,2.42,.22);
  por('speakerSmall',1.9,2.42,.22);
  por('sideTable',-1.0,5.55,.55);
  por('lampRoundTable',-1.0,5.55,.28,{y:sideH});
  por('pottedPlant',3.0,6.05,.62);
  por('plantSmall1',-1.5,2.85,.5);
  por('cardboardBoxClosed',-3.65,8.15,.5,{ry:.3});
  /* biblioteca */
  ['bookcaseOpen','bookcaseClosed','bookcaseOpenLow','bookcaseOpen','bookcaseClosed'].forEach((n,i)=>por(n,-11.56,2.95+i*1.02,.95,{ry:Math.PI/2}));
  por('tableCoffee',-8.3,5.7,1.2);
  const bH=altura('tableCoffee',1.2)||.42;
  por('books',-8.55,5.65,.3,{y:bH,ry:.2});
  por('lampRoundTable',-7.98,5.65,.28,{y:bH});
  por('loungeChairRelax',-9.35,5.7,.78,{ry:Math.PI/2});
  por('loungeChair',-7.15,5.7,.78,{ry:-Math.PI/2});
  por('lampRoundFloor',-10.5,7.9,.42);
  por('pottedPlant',-5.25,8.25,.62);
  por('cardboardBoxOpen',-5.35,2.65,.5,{ry:-.25});
  por('cardboardBoxClosed',-6.05,2.6,.5,{ry:.15});
  /* plantas nos cantos das salas */
  por('pottedPlant',-11.25,-8.25,.62);
  por('plantSmall3',4.15,-8.35,.5);
  por('plantSmall2',11.3,-8.3,.5);
  sujo=true;
}

/* ===== rótulos HTML sobre o canvas, projeção para clique e zonas ===== */
const ZONAS={dir:[-7.9,3.2,-5.95],e0:[-.3,3.2,-5],e1:[7.6,3.2,-5],lou:[.85,1.7,4.15],cop:[8.78,1.7,5.15],bib:[-8.35,1.7,5.45]};
function atualizarRotulos(){
  if(!lbl)return;
  ent.forEach(e=>{
    if(!e.lbl){
      const b=document.createElement('button');b.type='button';b.className='pl real';
      b.addEventListener('click',ev=>{ev.stopPropagation();if(typeof abrirAgente==='function')abrirAgente(e.id)});
      lbl.append(b);e.lbl=b;
    }
    const b=e.lbl,chave=[e.papel,e.estado,e.modelo,e.agora].join('|');
    b.className='pl real '+(e.estado||'livre')+(e.id===selId?' sel':'');
    if(b.dataset.k!==chave){
      b.dataset.k=chave;b.dataset.id=e.id;
      const dot=document.createElement('i'),nm=document.createElement('b'),st=document.createElement('span');
      const txt=(e.estado==='livre'||e.estado==='pronto')?'':(ESTADO3[e.estado]||e.estado||'');
      nm.textContent=e.papel||'Agente';st.textContent=txt;st.hidden=!txt;
      b.replaceChildren(dot,nm,st);
      b.title=e.papel+(e.modelo?' ('+e.modelo+')':'')+' · '+(ESTADO3[e.estado]||e.estado||'')+(e.agora?': '+e.agora:'');
      b.setAttribute('aria-label',e.papel+', '+(ESTADO3[e.estado]||e.estado||'')+': '+(e.agora||''));
    }
  });
  const tem=new Set(ent.map(e=>e.lbl));
  [...lbl.children].forEach(x=>{if(!tem.has(x))x.remove()});
}
function posicionar(){
  if(!renderer||!camera||!tela)return;
  camera.updateMatrixWorld();
  const w=tela.clientWidth||1,h=tela.clientHeight||1,alt=camera.top-camera.bottom||1;
  const px=(x,y,z)=>{V.set(x,y,z).project(camera);return [(V.x*.5+.5)*w,(-.5*V.y+.5)*h]};
  const itens=[];
  ent.forEach(e=>{
    const [x1,y1]=px(e.x,1.72,e.z),[x2,y2]=px(e.x,.86,e.z);
    e.px=x2;e.py=y2;e.pr=.64*h/alt;
    if(e.lbl)itens.push({e,x:x1,y:y1});
  });
  /* empilha rótulos que se encostam */
  itens.sort((a,b)=>a.x-b.x);
  const estrito=w<460,postos=[];
  itens.forEach(it=>{
    const b=it.e.lbl,lw=b.offsetWidth||90,lh=b.offsetHeight||18;let y=Math.max(lh+4,it.y);
    if(!estrito){
      for(let k=0;k<8;k++){
        const bate=postos.find(q=>Math.abs(q.x-it.x)<(q.w+lw)/2+4&&y>q.topo-2&&y-lh<q.fim+2);
        if(!bate)break;y=bate.topo-3;
      }
    }
    y=Math.min(h-lh-4,Math.max(lh+2,y));
    if(!estrito)postos.push({x:it.x,w:lw,topo:y-lh,fim:y});
    const x=estrito?Math.min(w-lw/2-2,Math.max(lw/2+2,it.x)):it.x;
    b.style.left=x.toFixed(1)+'px';b.style.top=y.toFixed(1)+'px';
  });
  if(zonaBox)zonaBox.querySelectorAll('.zl').forEach(z=>{const p=ZONAS[z.dataset.a];if(!p)return;const [x,y]=px(p[0],p[1],p[2]);z.style.left=x.toFixed(1)+'px';z.style.top=y.toFixed(1)+'px'});
}
function agenteEm(ev){
  if(!cv)return null;
  const r=cv.getBoundingClientRect(),x=ev.clientX-r.left,y=ev.clientY-r.top;
  let melhor=null,d0=1e9;
  for(const e of ent){
    if(e.px==null)continue;
    const d=Math.hypot(x-e.px,y-e.py);
    if(d<e.pr&&d<d0){d0=d;melhor=e.id}
  }
  return melhor;
}
function sobreCanvas(ev){if(cv)cv.style.cursor=agenteEm(ev)?'pointer':''}
function cliqueCanvas(ev){const id=agenteEm(ev);if(id&&typeof abrirAgente==='function')abrirAgente(id)}

/* ===== dados dos agentes -> personagens nas estações ===== */
function atualizarAgentes(lista){
  reaisPend=Array.isArray(lista)?lista:[];
  if(!mundo||!iniciado)return;
  const usados=new Set();
  reaisPend.forEach((a,i)=>{
    const slot=(a.chave&&SLOT_POR_CHAVE[a.chave])||SLOTS[i];
    if(!slot)return;
    const id=String(a.id),est=ESTADO3[a.estado]?a.estado:'livre';
    let e=ent.find(x=>x.id===id);
    if(e&&(e.slot!==slot||e.tipo!==(a.tipo||'')||e.nivel!==a.nivel)){
      mundo.remove(e.g);if(e.lbl)e.lbl.remove();if(e.led)e.led.remove();ent.splice(ent.indexOf(e),1);e=null;
    }
    if(!e){e=criarEnt(a,slot);ent.push(e)}
    e.papel=a.papel||PAPEL_NOME[a.tipo]||'Agente';e.modelo=a.modelo||'';e.agora=a.agora||'';e.estado=est;
    usados.add(id);
  });
  for(let i=ent.length-1;i>=0;i--){const e=ent[i];if(!usados.has(e.id)){mundo.remove(e.g);if(e.lbl)e.lbl.remove();if(e.led)e.led.remove();ent.splice(i,1)}}
  atualizarRotulos();posicionar();posicionarSel();sujo=true;
}
function posicionarSel(){
  const e=selId!=null?ent.find(x=>x.id===selId):null;
  if(anelSel){anelSel.visible=!!e;if(e)anelSel.position.set(e.x,.035,e.z)}
  ent.forEach(x=>{if(x.lbl)x.lbl.classList.toggle('sel',x.id===selId)});
  sujo=true;
}
function selecionar(id){selId=id==null?null:String(id);posicionarSel()}

/* ===== laço de animação e API ===== */
function quadro(dt){
  if(!renderer||!scene||!camera||falhou)return;
  if(animarMundo(dt))posicionar();renderer.render(scene,camera);sujo=false;
}
function laco(t){
  if(!rodando)return;
  if(document.hidden||!cv||!cv.isConnected){rodando=false;return}
  const dt=Math.min(.05,Math.max(0,(t-ultimoQuadro)/1000));ultimoQuadro=t;
  quadro(dt);requestAnimationFrame(laco);
}
function acordar(){
  if(!iniciado||reduz||rodando||falhou||!cv||!cv.isConnected||document.hidden)return;
  rodando=true;ultimoQuadro=performance.now();requestAnimationFrame(laco);
}
function garantirDom(){
  if(!tela||!cv||!iniciado)return;
  if(!cv.isConnected)tela.append(cv,lbl,zonaBox,hud,msgBox);
  tela.classList.remove('vazia');tela.classList.add('of');
}
function montar(reais,o){
  reaisPend=Array.isArray(reais)?reais:[];
  avisoPend=(o&&o.aviso)||'';
  if(falhou)return fallback(reaisPend,avisoPend);
  if(!iniciado&&!iniciar())return fallback(reaisPend,avisoPend||'Não consegui iniciar o WebGL neste computador.');
  garantirDom();
  atualizarAgentes(reaisPend);
  if(msgBox){msgBox.hidden=!avisoPend;msgBox.textContent=avisoPend}
  ajustar();
  if(reduz)quadro(0);else acordar();
  return true;
}
function parar(){
  rodando=false;
  if(tela)tela.classList.remove('of');
  [cv,lbl,zonaBox,hud,msgBox].forEach(x=>{if(x&&x.isConnected)x.remove()});
}
return {montar,parar,acordar,selecionar};
})();
