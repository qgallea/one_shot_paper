"""Execute the notebook from a fresh project kernel; fail on any cell error."""
from pathlib import Path
import os
import sys
import time
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager

ROOT=Path(__file__).resolve().parents[1]
os.environ['IPYTHONDIR']=str(ROOT/'tmp'/'ipython')
os.environ['JUPYTER_RUNTIME_DIR']=str(ROOT/'tmp'/'jupyter-runtime')
os.environ['MPLCONFIGDIR']=str(ROOT/'tmp'/'matplotlib')
path=ROOT/'notebooks'/'main_results.ipynb'
nb=nbformat.read(path,as_version=4)
ksm=KernelSpecManager(kernel_dirs=[str(Path(sys.prefix)/'share'/'jupyter'/'kernels')])
km=KernelManager(kernel_name='la-heat',kernel_spec_manager=ksm)
client=NotebookClient(nb,timeout=1200,resources={'metadata':{'path':str(ROOT)}},km=km,allow_errors=False,record_timing=True)
start=time.time()
client.execute()
nbformat.write(nb,path)
exporter=HTMLExporter(template_name='lab')
html,_=exporter.from_notebook_node(nb)
(ROOT/'notebooks'/'main_results.html').write_text(html,encoding='utf-8')
errors=[o for c in nb.cells if c.cell_type=='code' for o in c.get('outputs',[]) if o.output_type=='error']
assert not errors
print(f'Executed {sum(c.cell_type=="code" for c in nb.cells)} code cells without errors in {time.time()-start:.1f}s; HTML exported.')
