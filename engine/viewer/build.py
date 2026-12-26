"""One HTML file with the model inside. It needs no server and no internet.   build.py DATA.bin.gz OUT.html"""
import sys,os,base64
H=os.path.dirname(os.path.abspath(__file__));p=open(H+'/page.html').read();p=p.replace('/*RENDER*/',open(H+'/render.js').read().replace('</script','<\\/script')).replace('/*DATA*/',base64.b64encode(open(sys.argv[1],'rb').read()).decode())
open(sys.argv[2],'w').write(p);print(sys.argv[2],round(len(p)/1e6,1),'MB')
