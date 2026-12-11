# usage: python3 recalc.py in.xlsx out.xlsx  — recalcul complet via LibreOffice (valeurs en cache pour l'extraction)
import subprocess, sys, os, time, uno
from com.sun.star.beans import PropertyValue
src, dst = map(os.path.abspath, sys.argv[1:3])
p = subprocess.Popen(['soffice', '--headless', '--invisible', '--norestore', '--accept=socket,host=localhost,port=2002;urp;'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctx = None
for _ in range(60):
    try:
        lc = uno.getComponentContext(); r = lc.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', lc)
        ctx = r.resolve('uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext'); break
    except Exception: time.sleep(1)
desk = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
def pv(n, v): x = PropertyValue(); x.Name = n; x.Value = v; return x
doc = desk.loadComponentFromURL(uno.systemPathToFileUrl(src), '_blank', 0, (pv('Hidden', True),))
doc.calculateAll()
doc.storeToURL(uno.systemPathToFileUrl(dst), (pv('FilterName', 'Calc MS Excel 2007 XML'),))
doc.close(True)
try: desk.terminate()
except Exception: pass
p.wait(timeout=30); print('recalc ok', dst)
