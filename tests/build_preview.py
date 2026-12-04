"""Build a standalone (non-PWA) file for local viewing."""
from pathlib import Path
import re,base64,sys
root=Path(__file__).resolve().parent.parent
out=Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'kazu-no-tane-preview.html'
def svg(name):return 'data:image/svg+xml;base64,'+base64.b64encode((root/name).read_bytes()).decode()
html=(root/'index.html').read_text()
html=re.sub(r'<link rel="manifest"[^>]*>','',html)
html=re.sub(r'<link rel="stylesheet"[^>]*>',lambda _: '<style>'+ (root/'style.css').read_text()+'</style>',html)
html=re.sub(r'<script defer src="[^"]+"></script>','',html)
js='\n'.join((root/f).read_text() for f in ['engine.js','storage.js','app.js'])
html=html.replace('</body>','<script>'+js.replace('</script>','<\\/script>')+'</script></body>')
for name in ['assets/icon.svg','assets/bear.svg']:html=html.replace(name,svg(name))
out.write_text(html,encoding='utf-8')
print(out)
