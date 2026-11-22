from pathlib import Path
import csv, shutil, json, argparse, subprocess, tempfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw
parser=argparse.ArgumentParser(description='Source-bound, fixed-size examples; crop coordinates are specific to the cited SI.')
parser.add_argument('--case', choices=['jpcl','jctc'], required=True)
parser.add_argument('--source-pdf', type=Path, required=True)
parser.add_argument('--csv', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args=parser.parse_args()
if not args.source_pdf.is_file():parser.error('--source-pdf must exist')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'axes.linewidth':.6,'pdf.fonttype':42,'svg.fonttype':'none'})
for name in [args.case]:
 d=args.output;d.mkdir(parents=True,exist_ok=False);shutil.copy(__file__,d/'render.py');shutil.copy(args.csv,d/'data.csv')
 fig=plt.figure(figsize=(178/25.4,90/25.4),facecolor='white')
 rows=list(csv.DictReader(open(args.csv)))
 if name=='jpcl':
  rows=sorted(rows,key=lambda r:float(r['cbm'])<-4.44)
  ax=fig.add_axes([.085,.19,.78,.68]);ax.set(xlim=(-.65,10.65),ylim=(-9.25,-1.25),ylabel='Energy relative to vacuum (eV)')
  ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=7,length=3)
  ax.axvspan(8.5,10.65,color='#fcf3e9',zorder=-2)
  for y,l in [(-4.44,'H⁺/H₂'),(-5.67,'O₂/H₂O')]:
   ax.axhline(y,color='#72787b',lw=.7,ls=(0,(4,3)),zorder=0);ax.text(10.82,y,l+'\n'+f'{y:.2f}',va='center',fontsize=7,color='#50585c')
  for i,r in enumerate(rows):
   a,b=float(r['vbm']),float(r['cbm']);c='#227b88' if i<9 else '#b56d2e'
   ax.plot([i,i],[a,b],color=c,lw=1.5,alpha=.35)
   for key,y in [('vbm',a),('cbm',b)]:
    ax.plot([i-.24,i+.24],[y,y],color=c,lw=1.8)
    ax.text(i,y+(.13 if key=='cbm' else -.15),f'{y:.2f}',ha='center',va='bottom' if key=='cbm' else 'top',fontsize=6.3,color='#59666b',bbox=dict(facecolor='white',edgecolor='none',pad=.2))
  ax.set_xticks(range(11),[r['material']+'\n'+r['id'] for r in rows]);ax.tick_params(axis='x',length=0,pad=6,labelsize=6.3)
  fig.text(.085,.935,'Both redox levels straddled (9)',fontsize=8,color='#227b88',weight='bold')
  fig.text(.695,.935,'CBM too low (2)',fontsize=8,color='#b56d2e',weight='bold')
  fig.text(.085,.065,'G₀W₀ gaps + HSE06 band-gap centers',fontsize=7,color='#424d52')
  fig.text(.865,.065,'pH 0',ha='right',fontsize=7,color='#424d52')
  caption='Band-edge alignment of 11 candidates at pH 0. Absolute G₀W₀ edges are estimated using the HSE06 band-gap-center model (source Table 1 and main-text p. 13); G₀W₀ uses PBE starting points except VClO, which uses PBE+U. Top and bottom ticks give CBM and VBM, respectively; numbers below material names are V2DB IDs. Teal indicates that the band edges straddle both water redox levels; ochre indicates a CBM below H⁺/H₂. All 22 tabulated endpoints are retained. Alignment alone does not establish photocatalytic activity.'
 else:
  ax=fig.add_axes([.085,.23,.43,.64]);ax.set(xlim=(.4,9.6),ylim=(-2.6,.7),ylabel='DFT reaction energy (eV)')
  ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=7,length=3);ax.axhline(0,color='#cdd2d4',lw=.6)
  for i,r in enumerate(rows):
   x=i+1;y=float(r['energy']);c='#b56d2e' if i%2 else '#227b88'
   ax.plot([x-.29,x+.29],[y,y],color=c,lw=2)
   ax.text(x,y+.12,f'{y:.2f}',ha='center',fontsize=6.7,color=c)
   if i<8:ax.plot([x+.29,x+.71],[y,float(rows[i+1]['energy'])],ls=(0,(2,2)),lw=.7,color='#9ba4a8')
  ax.set_xticks(range(1,10),['1  CH₃OH','2  TS1','3  CH₂OH+H','4  TS2','5  CHOH+2H','6  TS3','7  COH+3H','8  TS4','9  CO+4H'],rotation=55,ha='right');ax.tick_params(axis='x',length=0,pad=6,labelsize=6.4)
  with tempfile.TemporaryDirectory() as tmp:
   prefix=Path(tmp)/'source-page'
   subprocess.run(['pdftoppm','-f','4','-l','4','-scale-to','1600','-png','-singlefile',str(args.source_pdf),str(prefix)],check=True)
   im=Image.open(prefix.with_suffix('.png')).crop((145,155,1128,1088)).copy()
  panel=im.crop((0,337,983,933));ImageDraw.Draw(panel).rectangle((0,0,100,12),fill='white');
  label_boxes=[(10,360,105,389),(480,360,536,388),(776,348,910,378),(870,539,925,570),(575,545,706,575),(244,546,294,576),(202,756,314,791),(512,755,569,791),(819,756,921,791)]
  draw=ImageDraw.Draw(panel)
  for x0,y0,x1,y1 in label_boxes:draw.rectangle((x0,y0-337,x1,y1-337),fill='white')
  panel.save(d/'source-structure-panel.png')
  a=fig.add_axes([.55,.18,.44,.66]);a.imshow(Image.open(d/'source-structure-panel.png'));a.axis('off')
  for i,(x0,y0,x1,y1) in enumerate(label_boxes):
   a.text((x0+x1)/2,(y0+y1)/2-337,str(i+1),ha='center',va='center',fontsize=8,weight='bold',color='#b56d2e' if i%2 else '#227b88')
  fig.text(.025,.935,'a',weight='bold',fontsize=10);fig.text(.085,.935,'CH₃OH decomposition on Pt(100)',fontsize=8)
  fig.text(.55,.935,'b',weight='bold',fontsize=10);fig.text(.59,.935,'Stationary-point structures',fontsize=8)
  fig.text(.085,.055,'0 eV: adsorbed CH₃OH',fontsize=7,color='#424d52');fig.text(.55,.055,'Source side views · original reaction order',fontsize=7,color='#424d52')
  caption='Methanol decomposition to CO + 4H on Pt(100), from source SI Figure S2. (a) DFT reaction energies relative to adsorbed CH₃OH, retaining all nine stationary points; dashed links indicate sequence, not a continuous computed pathway. Teal denotes intermediates and ochre transition states. (b) Original source structure panel, retaining its complete snake-like sequence and all nine structures and arrows; editable numbers replace the original state labels. Source raster reused without reconstructing coordinates; source asterisk denotes adsorbed species. Identical state numbers link the two panels. Atom colors: C gray, O red, H white, and Pt blue. Energies are DFT reaction energies, not Gibbs free energies.'
 (d/'caption.txt').write_text(caption)
 fig.savefig(d/'Figure.pdf');fig.savefig(d/'Figure.svg');fig.savefig(d/'Figure.png',dpi=300);fig.savefig(d/'native-96dpi.png',dpi=96)
 (d/'source-spec.json').write_text(json.dumps({'size_mm':[178,90],'source_pdf_name':args.source_pdf.name,'data':'data.csv','change_class':'presentation / interpretive clarification','preserved':'All source numeric values and states','independent_visual_status':'pending'},indent=2))
 plt.close(fig)
