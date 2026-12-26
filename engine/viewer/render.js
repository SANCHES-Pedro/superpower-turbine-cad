// A small renderer in plain WebGL 2. It draws every solid of the engine, can cut it with a plane, shows the triangles, and adds up many soft-light passes for a clean picture.
'use strict';
const TAU=Math.PI*2,FLOOR=-1.0815,clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),sm=x=>{x=clamp(x,0,1);return x*x*x*(x*(6*x-15)+10)};
const add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k],sub=(a,b)=>add(a,b,-1),dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{const l=Math.hypot(...a)||1;return a.map(x=>x/l)};
const mul=(a,b)=>{const o=new Array(16).fill(0);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o};
const look=(e,t,up=[0,1,0])=>{const z=norm(sub(e,t)),x=norm(cross(up,z)),y=cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,e),-dot(y,e),-dot(z,e),1]};
const persp=(tx,asp,n,f)=>[1/tx,0,0,0,0,asp/tx,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0];
const ortho=(l,r,b,t,n,f)=>[2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(f-n),0,-(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1];
const VS=`#version 300 es
precision highp float;precision highp int;
layout(location=0) in vec3 aP;layout(location=1) in uvec2 aF;layout(location=2) in vec3 aN;layout(location=3) in vec4 aI;
uniform vec3 S,O;uniform vec4 G[10];uniform mat4 VP;out vec3 vW;
#ifndef DEPTH
out vec3 vN,vB;flat out ivec2 vF;flat out float vR;
#endif
void main(){int g=int(aI.y+.5);vec4 T=G[g];float a=aI.x+T.w,c=cos(a),s=sin(a);vec3 p=aP*S+O;p=vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c)+T.xyz;vW=p;
#ifndef DEPTH
vN=vec3(aN.x,aN.y*c-aN.z*s,aN.y*s+aN.z*c);int k=gl_VertexID%3;vB=vec3(k==0,k==1,k==2);vF=ivec2(int(aF.x),g);vR=aI.z;
#endif
gl_Position=VP*vec4(p,1.);}`;
const FD=`#version 300 es
precision highp float;in vec3 vW;uniform vec4 C0;void main(){if(dot(C0.xyz,vW)>C0.w)discard;}`;
const FC=`#version 300 es
precision highp float;in vec3 vW;uniform vec4 C0;out vec4 o;void main(){if(dot(C0.xyz,vW)>C0.w)discard;o=vec4(gl_FrontFacing?-1.:1.);}`;
const SHADOW=`uniform mat4 SM;uniform highp sampler2DShadow sh;
float lit(vec3 p){vec3 u=(SM*vec4(p,1.)).xyz*.5+.5;return any(lessThan(u,vec3(0)))||any(greaterThan(u,vec3(1)))?1.:texture(sh,u);}`;
const FS=`#version 300 es
precision highp float;precision highp int;in vec3 vW,vN,vB;flat in ivec2 vF;flat in float vR;
uniform vec4 eye,C0,WR;uniform vec3 L,LC,AS,AG,K[10],KC[10],RED,LN;uniform highp sampler2D ct;out vec4 o;${SHADOW}
void main(){if(dot(C0.xyz,vW)>C0.w)discard;
int g=vF.y;vec3 N=normalize(vN),V=eye.w>.5?normalize(eye.xyz-vW):-eye.xyz;
if(!gl_FrontFacing){ if(dot(C0.xyz,C0.xyz)>.5&&texelFetch(ct,ivec2(gl_FragCoord.xy),0).r>.5){ // the cut passes through solid here
  o=vec4(KC[g]*(.94+.12*vR)*WR.w,1.);return;} N=-N;}
vec3 b=(vF.x&8)!=0?RED:K[g]*(.93+.14*vR);float nl=dot(N,L),s=nl>0.?lit(vW+N*.0018+L*.0008):0.;
vec3 c=b*(LC*max(nl,0.)*s+mix(AG,AS,N.y*.5+.5));c+=LC*pow(max(dot(N,normalize(L+V)),0.),40.)*s*.10;
vec3 d=max(fwidth(vB),1e-6),q=vB/d,a=1.-smoothstep(vec3(WR.z-.5),vec3(WR.z+.5),q);float big=max(d.x,max(d.y,d.z));
float m=max(a.x,max(a.y,a.z))*WR.x*(1.-smoothstep(.09,.34,big));
vec3 h=a*vec3((vF.x&1)!=0,(vF.x&2)!=0,(vF.x&4)!=0);float e=max(h.x,max(h.y,h.z))*WR.y*(1.-smoothstep(.22,.7,big));
o=vec4(mix(c,LN*WR.w,max(m,e)),1.);}`;
const VF=`#version 300 es
uniform mat4 VP;out vec3 vW;void main(){vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;vW=vec3(2.8+q.x*30.,${FLOOR},q.y*30.);gl_Position=VP*vec4(vW,1.);}`;
const FF=`#version 300 es
precision highp float;in vec3 vW;uniform vec3 L,LC,AS,BG;uniform vec4 WR;out vec4 o;${SHADOW}
void main(){float s=L.y>0.?lit(vW):0.;vec2 g=vW.xz/.5,d=max(fwidth(g),1e-5),a=abs(fract(g-.5)-.5)/d;float ln=(1.-min(min(a.x,a.y),1.))*(1.-smoothstep(.12,.5,max(d.x,d.y)));
vec3 c=vec3(.030,.033,.038)*(LC*max(L.y,0.)*s+AS)+vec3(.040,.046,.055)*ln*WR.w;vec2 r=(vW.xz-vec2(2.8,0.))/vec2(6.2,4.6);o=vec4(mix(BG*WR.w,c,exp(-dot(r,r)*1.5)),1.);}`;
const VQ=`#version 300 es
out vec2 u;void main(){vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);u=q;gl_Position=vec4(q*2.-1.,0.,1.);}`;
const FA=`#version 300 es
precision highp float;in vec2 u;uniform sampler2D t;out vec4 o;void main(){o=texture(t,u);}`;
const FO=`#version 300 es
precision highp float;in vec2 u;uniform sampler2D t;uniform float k;out vec4 o;
void main(){vec3 c=max(texture(t,u).rgb*k,0.);c=1.-exp(-c*1.45);c=pow(c,vec3(1./2.2));o=vec4(c+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.,1.);}`;
const LOOK={bg:[.0085,.0098,.0118],red:[.85,.13,.05],line:[.92,.95,1],
 //            low pressure     high pressure    power turbine    fixed            stands           five window panels
 k:[[.050,.205,.50],[.60,.205,.022],[.040,.30,.175],[.125,.133,.147],[.060,.064,.071],...Array(5).fill([.125,.133,.147])],
 cap:[[.16,.52,1.0],[1.15,.44,.06],[.12,.68,.42],[.86,.89,.94],[.4,.41,.43],...Array(5).fill([.86,.89,.94])]};
class Renderer{
 constructor(cv){const gl=this.gl=cv.getContext('webgl2',{antialias:false,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:true});this.cv=cv;if(!gl)throw Error('This browser has no WebGL 2.');
  const f32=gl.getExtension('EXT_color_buffer_float');if(!f32&&!gl.getExtension('EXT_color_buffer_half_float'))throw Error('This graphics chip cannot draw in half floats.');this.sumF=f32&&gl.getExtension('EXT_float_blend')?gl.RGBA32F:gl.RGBA16F;
  const P=(v,f)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));const u={p};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n.replace('[0]','')]=gl.getUniformLocation(p,n)}return u};
  this.main=P(VS,FS);this.dep=P(VS.replace('300 es\n','300 es\n#define DEPTH\n'),FD);this.cnt=P(VS.replace('300 es\n','300 es\n#define DEPTH\n'),FC);this.floor=P(VF,FF);this.addp=P(VQ,FA);this.show=P(VQ,FO);this.none=gl.createVertexArray();this.maxS=Math.min(4,...[gl.getInternalformatParameter(gl.RENDERBUFFER,gl.RGBA16F,gl.SAMPLES)[0]||0]);this.G=new Float32Array(40);this.shadow(2048)}
 shadow(n){const gl=this.gl;if(this.sn===n)return;this.sn=n;if(this.st)gl.deleteTexture(this.st);this.st=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.st);gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,n,n);
  for(const[k,v]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  this.sf=this.sf||gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,this.sf);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,this.st,0);gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)}
 size(w,h,samples){const gl=this.gl;samples=Math.min(samples,this.maxS);if(this.w===w&&this.h===h&&this.sa===samples)return;Object.assign(this,{w,h,sa:samples});this.cv.width=w;this.cv.height=h;for(const x of this.old||[])gl[x[0]](x[1]);this.old=[];
  const tex=f=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,f,w,h);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);const b=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,b);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);this.old.push(['deleteTexture',t],['deleteFramebuffer',b]);return{t,b}};
  this.one=tex(gl.RGBA16F);this.sum=tex(this.sumF);this.in=tex(gl.RGBA16F);const rb=(f,at,b)=>{const r=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,r);samples>1?gl.renderbufferStorageMultisample(gl.RENDERBUFFER,samples,f,w,h):gl.renderbufferStorage(gl.RENDERBUFFER,f,w,h);gl.bindFramebuffer(gl.FRAMEBUFFER,b);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,at,gl.RENDERBUFFER,r);this.old.push(['deleteRenderbuffer',r])};
  if(samples>1){this.ms=gl.createFramebuffer();this.old.push(['deleteFramebuffer',this.ms]);rb(gl.RGBA16F,gl.COLOR_ATTACHMENT0,this.ms);rb(gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT,this.ms)}else{this.ms=this.one.b;rb(gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT,this.ms)}
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.ms);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('This graphics chip cannot draw the picture.')}
 async load(bytes){const gl=this.gl,buf=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),hl=new DataView(buf).getUint32(0,true),H=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,hl)));let o=4+hl;const sum=(a,f)=>a.reduce((x,y)=>x+f(y),0),ni=sum(H.count,x=>x),nv=sum(H.meshes,m=>m[0]),nt=sum(H.meshes,m=>m[1]);
  const an=new Float32Array(buf.slice(o,o+4*ni));o+=4*ni;const pl=n=>{const a=new Uint8Array(buf,o,n);o+=n;return a},gr=pl(ni),[xl,xh,yl,yh,zl,zh,nx,ny,nz]=Array.from({length:9},()=>pl(nv)),[a0,a1,a2,b0,b1,b2,c0,c1,c2,fl]=Array.from({length:10},()=>pl(nt)),out=new ArrayBuffer(nt*36),u16=new Uint16Array(out),u8=new Uint8Array(out),X=new Uint16Array(nv);
  let v=0,t=0,w=0,i0=0;this.meshes=[];for(let m=0;m<H.meshes.length;m++){const M=H.meshes[m],n=M[0],k=M[1];let x=0;for(let i=v;i<v+n;i++)X[i]=x=(x+xl[i]+(xh[i]<<8))&65535;this.meshes.push({v0:w,nv:3*k,i0,ni:H.count[m],o:M.slice(2,5),s:M.slice(5,8)});let p=v;
   for(let j=t;j<t+k;j++){p+=a0[j]|a1[j]<<8|a2[j]<<16;const q=[p,p+(b0[j]|b1[j]<<8|b2[j]<<16),p+(c0[j]|c1[j]<<8|c2[j]<<16)];for(let e=0;e<3;e++){const i=q[e],z=w*12;u16[w*6]=X[i];u16[w*6+1]=yl[i]|yh[i]<<8;u16[w*6+2]=zl[i]|zh[i]<<8;u8[z+6]=fl[j];u8[z+8]=nx[i];u8[z+9]=ny[i];u8[z+10]=nz[i];w++}}v+=n;t+=k;i0+=H.count[m]}
  const I=new Float32Array(ni*4);for(let i=0;i<ni;i++){I[4*i]=an[i];I[4*i+1]=gr[i];I[4*i+2]=(Math.sin(i*127.1+3.7)*43758.5453)%1*.5+.5;I[4*i+3]=i}
  this.vao=gl.createVertexArray();gl.bindVertexArray(this.vao);const vb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,u8,gl.STATIC_DRAW);for(let i=0;i<4;i++)gl.enableVertexAttribArray(i);gl.vertexAttribPointer(0,3,gl.UNSIGNED_SHORT,true,12,0);gl.vertexAttribIPointer(1,2,gl.UNSIGNED_BYTE,12,6);gl.vertexAttribPointer(2,3,gl.BYTE,true,12,8);
  this.ib=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.ib);gl.bufferData(gl.ARRAY_BUFFER,I,gl.STATIC_DRAW);gl.vertexAttribDivisor(3,1);this.solids=ni;this.tris=nt;this.drawn=this.meshes.reduce((a,m)=>a+m.nv/3*m.ni,0);return this}
 draw(U,C){const gl=this.gl;gl.uniform4fv(U.G,this.G);gl.bindVertexArray(this.vao);gl.bindBuffer(gl.ARRAY_BUFFER,this.ib);for(const m of this.meshes){if(C&&C[0]===-1&&m.o[0]+m.s[0]<-C[3])continue;gl.uniform3fv(U.S,m.s);gl.uniform3fv(U.O,m.o);gl.vertexAttribPointer(3,4,gl.FLOAT,false,16,m.i0*16);gl.drawArraysInstanced(gl.TRIANGLES,m.v0,m.nv,m.ni)}}
 groups(a,pan){ // a: angle of the power turbine shaft in degrees; the other two follow at their own speed. pan: five offsets [out, up], null = panel gone
  const G=this.G;G.fill(0);[[0,6400/3600],[1,10500/3600],[2,1]].forEach(([g,r])=>G[4*g+3]=(a*r%360)*Math.PI/180);for(let i=0;i<5;i++){const p=pan?pan[i]:[0,0],k=4*(5+i);if(p){G[k+1]=p[1];G[k+2]=p[0]}else G[k]=1e4}}
 lightMatrix(d){const c=[2.78,-.02,0],x=norm(Math.abs(d[0])>.97?cross([0,1,0],d):sub([1,0,0],d.map(q=>q*d[0]))),y=cross(d,x),V=look(add(c,d,8),c,y);let l=9,r=-9,b=9,t=-9;for(const X of[-.22,5.8])for(const Y of[FLOOR,1.09])for(const Z of[-1.07,1.07]){const p=[X,Y,Z],u=V[0]*p[0]+V[4]*p[1]+V[8]*p[2]+V[12],w=V[1]*p[0]+V[5]*p[1]+V[9]*p[2]+V[13];l=Math.min(l,u);r=Math.max(r,u);b=Math.min(b,w);t=Math.max(t,w)}return mul(ortho(l-.02,r+.02,b-.02,t+.02,3,13),V)}
 begin(){const gl=this.gl;gl.bindFramebuffer(gl.FRAMEBUFFER,this.sum.b);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);this.n=0}
 // one pass: one light, one moment. o: {vp, eye[4], light{d,c}, sky, ground, cut[4], wire[4], floor}
 pass(o){const gl=this.gl,d=o.light.d,sm=this.lightMatrix(d);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.sf);gl.viewport(0,0,this.sn,this.sn);gl.clear(gl.DEPTH_BUFFER_BIT);gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.6,3);let U=this.dep;gl.useProgram(U.p);gl.uniformMatrix4fv(U.VP,false,sm);gl.uniform4fv(U.C0,o.cut);this.draw(U,o.cut);gl.disable(gl.POLYGON_OFFSET_FILL);
  if(o.cut[3]!==1||o.cut[0]||o.cut[1]||o.cut[2]){gl.bindFramebuffer(gl.FRAMEBUFFER,this.in.b);gl.viewport(0,0,this.w,this.h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);U=this.cnt;gl.useProgram(U.p);gl.uniformMatrix4fv(U.VP,false,o.vp);gl.uniform4fv(U.C0,o.cut);this.draw(U,o.cut);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST)}
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.ms);gl.viewport(0,0,this.w,this.h);const W=o.wire[3];const bg=o.bg||LOOK.bg;gl.clearColor(...bg.map(x=>x*W),1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.st);
  const set=U=>{gl.useProgram(U.p);gl.uniformMatrix4fv(U.VP,false,o.vp);gl.uniformMatrix4fv(U.SM,false,sm);gl.uniform1i(U.sh,0);gl.uniform3fv(U.L,d);gl.uniform3fv(U.LC,o.light.c);gl.uniform3fv(U.AS,o.sky);gl.uniform4fv(U.WR,o.wire)};
  U=this.main;set(U);gl.uniform3fv(U.AG,o.ground);gl.uniform4fv(U.eye,o.eye);gl.uniform4fv(U.C0,o.cut);gl.uniform3fv(U.K,(o.k||LOOK.k).flat());gl.uniform3fv(U.KC,LOOK.cap.flat());gl.uniform3fv(U.RED,o.red||LOOK.red);gl.uniform3fv(U.LN,o.line||LOOK.line);gl.uniform1i(U.ct,1);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.in.t);gl.activeTexture(gl.TEXTURE0);this.draw(U,o.cut);
  if(o.floor&&o.eye[1]>FLOOR){U=this.floor;set(U);gl.uniform3fv(U.BG,bg);gl.bindVertexArray(this.none);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}
  if(this.sa>1){gl.bindFramebuffer(gl.READ_FRAMEBUFFER,this.ms);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,this.one.b);gl.blitFramebuffer(0,0,this.w,this.h,0,0,this.w,this.h,gl.COLOR_BUFFER_BIT,gl.NEAREST)}
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.sum.b);gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.useProgram(this.addp.p);gl.uniform1i(this.addp.t,0);gl.bindTexture(gl.TEXTURE_2D,this.one.t);gl.bindVertexArray(this.none);gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.BLEND);this.n++}
 present(k=1){const gl=this.gl;gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,this.w,this.h);gl.disable(gl.DEPTH_TEST);gl.useProgram(this.show.p);gl.uniform1i(this.show.t,0);gl.uniform1f(this.show.k,k);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.sum.t);gl.bindVertexArray(this.none);gl.drawArrays(gl.TRIANGLES,0,3)}
}
// the lamps: a soft key light, a light from behind, and light from all around that darkens in the gaps between parts
function lamps(n,o={}){const key=norm(o.key||[-.42,.80,.74]),rim=norm(o.rim||[.6,.5,-.9]),kw=o.kw??1.9,rw=o.rw??.55,sky=o.sky||[.62,.70,.82],gnd=o.ground||[.20,.19,.18],L=[],nk=Math.max(1,Math.round(n*.36)),nr=n>11?Math.round(n*.11):0,ns=n-nk-nr;
 const disk=(d,r,i,m)=>{const q=Math.sqrt((i+.5)/m)*r,f=i*2.39996,u=norm(cross(Math.abs(d[1])<.9?[0,1,0]:[1,0,0],d)),v=cross(d,u);return norm(add(add(d,u,q*Math.cos(f)),v,q*Math.sin(f)))};
 for(let i=0;i<nk;i++)L.push({d:disk(key,.17,i,nk),c:[1,.965,.92].map(x=>x*kw/nk)});for(let i=0;i<nr;i++)L.push({d:disk(rim,.3,i,nr),c:[.8,.9,1].map(x=>x*rw/nr)});
 for(let i=0;i<ns;i++){const y=1-2*(i+.5)/ns,r=Math.sqrt(1-y*y),f=i*2.39996+.7;L.push({d:[r*Math.cos(f),y,r*Math.sin(f)],c:(y>0?sky:gnd).map(x=>x*4/ns)})}
 return L.map((l,i)=>[(i*.6180339887)%1,l]).sort((a,b)=>a[0]-b[0]).map(x=>x[1])}
// ---------------------------------------------------------------- one finished picture, for films and stills. o: {w,h,n, eye[],tgt[],tx[] | ortho:{eye,dir,up,l,r,b,t}, a[], pan[], cut, wire, floor, lamps}
async function shot(R,o){R.shadow(o.shadow||4096);R.size(o.w,o.h,o.samples||0);const n=o.n||32,L=lamps(n,o.lamps),at=(x,i)=>x[Math.min(x.length-1,Math.floor(((i*.7548776662+.5)%1)*x.length))];R.begin();
 for(let i=0;i<n;i++){const jx=((i*.7548776662+.5)%1-.5)*2/o.w,jy=((i*.5698402910+.5)%1-.5)*2/o.h;let P,V,E;if(o.ortho){const q=o.ortho;V=look(q.eye,add(q.eye,q.dir),q.up);P=ortho(q.l,q.r,q.b,q.t,.01,30);P[12]+=jx;P[13]+=jy;E=[...norm(q.dir),0]}else{const e=at(o.eye,i),t=at(o.tgt,i),x=at(o.tx,i);V=look(e,t);P=persp(x,o.w/o.h,.025,40);P[8]+=jx;P[9]+=jy;E=[...e,1]}
  R.groups(at(o.a||[0],i),at(o.pan||[null],i));const w=o.wire||[.34,.72,.55];R.pass({vp:mul(P,V),eye:E,light:L[i],sky:[0,0,0],ground:[0,0,0],cut:o.cut||[0,0,0,1],wire:[...w,1/n],floor:o.floor!==false,k:o.k,line:o.line,red:o.red,bg:o.bg});if(i%8===7)R.gl.flush()}
 R.present(o.exposure||1);const b=await new Promise(r=>R.cv.toBlob(r,'image/png')),u=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)}
