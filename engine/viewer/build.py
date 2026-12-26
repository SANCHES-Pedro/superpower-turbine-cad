"""The viewer page, in two versions.
build.py DATA.bin.gz OUT.html   one HTML file with the model inside: it needs no server and no internet
build.py DATA.bin.gz FOLDER     for a web server: index.html, and next to it the model as engine.bin"""
import sys,os,base64,shutil
H=os.path.dirname(os.path.abspath(__file__));data,out=sys.argv[1:3];p=open(H+'/page.html').read().replace('/*RENDER*/',open(H+'/render.js').read().replace('</script','<\\/script'))
if out.endswith('.html'):p=p.replace('/*DATA*/',base64.b64encode(open(data,'rb').read()).decode())
else:os.makedirs(out,exist_ok=True);shutil.copyfile(data,out+'/engine.bin');out+='/index.html';p=p.replace('/*DATA*/','')
open(out,'w').write(p);print(out,round(len(p)/1e6,2),'MB')
