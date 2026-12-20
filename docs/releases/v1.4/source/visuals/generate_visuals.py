from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10,
    'axes.titlesize': 12, 'axes.labelsize': 10,
    'figure.facecolor': '#F5F8FC', 'axes.facecolor': '#FFFFFF',
    'axes.edgecolor': '#D7E1EC', 'axes.labelcolor': '#26384B',
    'text.color': '#172B40', 'xtick.color': '#52677D', 'ytick.color': '#52677D',
    'grid.color': '#E7EDF4', 'grid.linestyle': '--', 'grid.alpha': .75,
})

# All signals below are synthetic pedagogical examples, never measured results.
rng = np.random.default_rng(42)
t = np.arange(240)
base = 50 + 0.035*t + 1.15*np.sin(t/13) + rng.normal(0, .35, len(t))

fig, axs = plt.subplots(3, 2, figsize=(13.2, 8.3), constrained_layout=True)
series = []
# FDI offset
x=base.copy(); x[105:145]+=8.0; series.append(('False data injection (FDI)', x, 'Offset applied to a copied series'))
# Replay: copied earlier segment
x=base.copy(); x[105:145]=x[55:95]; series.append(('Replay',x,'Earlier valid samples are repeated'))
# Freeze
x=base.copy(); x[105:145]=x[104]; series.append(('Sensor freeze',x,'A constant value persists'))
# Drift
x=base.copy(); x[105:]+=np.linspace(0,7,len(t)-105); series.append(('Gradual drift',x,'Small bias accumulates over time'))
# Spike
x=base.copy(); x[118:123]+=np.array([3,8,11,7,2]); series.append(('Spike injection',x,'Short-lived burst'))
# Cross sensor: sensor A healthy; B modified offset while each locally plausible
x=base.copy(); x[105:145]+=5.5; series.append(('Cross-sensor inconsistency',x,'One channel conflicts with a related channel'))
for ax,(title,y,note) in zip(axs.ravel(),series):
    ax.plot(t, base, lw=1.35, color='#2563EB', alpha=.78, label='Reference / healthy')
    ax.plot(t, y, lw=1.7, color='#D94B5B', label='Observed / modified')
    ax.axvspan(105,144,color='#F2A900',alpha=.13)
    ax.set_title(title, loc='left', fontweight='bold', color='#18334D')
    ax.set_xlabel('Sample index'); ax.set_ylabel('Illustrative value')
    ax.grid(True)
    ax.text(.02,.03,note,transform=ax.transAxes,fontsize=8,color='#586D80',va='bottom')
axs[0,0].legend(loc='upper left',fontsize=8,frameon=False)
fig.suptitle('Six sensor-tampering patterns | synthetic teaching examples', fontsize=16, fontweight='bold', color='#122A43')
fig.text(.5,-.01,'Illustrative synthetic signals. Not benchmark data and not model-performance results.',ha='center',fontsize=9,color='#A23B46')
fig.savefig(OUT/'six_attack_patterns.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'six_attack_patterns.svg',bbox_inches='tight')
plt.close(fig)

# Process pipeline architecture as clean vector infographic
fig, ax = plt.subplots(figsize=(13.5,4.4))
ax.set_xlim(0,13.5); ax.set_ylim(0,4.5); ax.axis('off')
steps=[
 ('01','Acquisition','Raw payload + source','#2563EB'),
 ('02','Trust checks','Identity • HMAC • freshness','#10B7A5'),
 ('03','Validation','Schema • unit • time','#F2A900'),
 ('04','Feature pipeline','Temporal • contextual','#2563EB'),
 ('05','Detection','Rules • ML • DL','#169B72'),
 ('06','Event correlation','Sensor • type • time','#10B7A5'),
 ('07','Evidence & audit','Decision • trace • report','#193653'),
]
for i,(num,title,sub,col) in enumerate(steps):
    x=.18+i*1.9
    patch=FancyBboxPatch((x,1.35),1.58,1.9,boxstyle='round,pad=0.08,rounding_size=0.12',fc='white',ec='#D4DFEA',lw=1.2)
    ax.add_patch(patch)
    ax.add_patch(FancyBboxPatch((x,3.05),1.58,.18,boxstyle='round,pad=0.02,rounding_size=0.05',fc=col,ec=col))
    ax.text(x+.79,2.77,num,ha='center',va='center',fontsize=9,color=col,fontweight='bold')
    ax.text(x+.79,2.31,title,ha='center',va='center',fontsize=10,color='#132F49',fontweight='bold')
    ax.text(x+.79,1.76,sub,ha='center',va='center',fontsize=8,color='#546A80',wrap=True)
    if i<6:
        ax.add_patch(FancyArrowPatch((x+1.62,2.3),(x+1.83,2.3),arrowstyle='-|>',mutation_scale=12,color='#7890A6',lw=1.6))
ax.text(6.75,4.03,'REFERENCE PIPELINE | RAW DATA TO AUDITABLE DECISION',ha='center',fontsize=15,fontweight='bold',color='#122A43')
ax.text(6.75,.65,'Keep raw measurements, derived features, model decisions, and event records as separate traceable artifacts.',ha='center',fontsize=10,color='#52677D')
fig.savefig(OUT/'reference_pipeline.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'reference_pipeline.svg',bbox_inches='tight')
plt.close(fig)

# Evaluation split, visual distinction by unit of generalization
fig, axs = plt.subplots(3,1,figsize=(12,5.6),constrained_layout=True)
rows=[
 ('Temporal holdout','Past → future',[(0,60,'#2563EB','Train'),(60,78,'#F2A900','Validation'),(78,100,'#169B72','Test')]),
 ('Device holdout','Unseen sensors/devices',[(0,65,'#2563EB','Train devices'),(65,80,'#F2A900','Validation devices'),(80,100,'#169B72','Unseen test devices')]),
 ('Event holdout','Disjoint attack events',[(0,58,'#2563EB','Train events'),(58,78,'#F2A900','Validation events'),(78,100,'#169B72','Held-out events')]),
]
for ax,(title,sub,parts) in zip(axs,rows):
    ax.set_xlim(0,100); ax.set_ylim(0,1); ax.set_yticks([]); ax.set_xticks([0,20,40,60,80,100]); ax.set_xlabel('Illustrative partition allocation (%)')
    ax.set_title(title+' — '+sub,loc='left',fontweight='bold')
    for a,b,col,label in parts:
        ax.barh(.48,b-a,left=a,height=.36,color=col,alpha=.88)
        ax.text(a+(b-a)/2,.48,label,ha='center',va='center',color='white',fontsize=9,fontweight='bold')
    ax.grid(axis='x')
fig.suptitle('Choose the split according to the intended generalization claim',fontsize=15,fontweight='bold',color='#122A43')
fig.text(.5,-.01,'Do not split overlapping windows from one event across train and test. Fit preprocessing on training data only.',ha='center',fontsize=9,color='#A23B46')
fig.savefig(OUT/'evaluation_split_design.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'evaluation_split_design.svg',bbox_inches='tight')
plt.close(fig)

# Multi-sensor correlation synthetic example
n=260
u=rng.normal(size=n)
temp=24+0.9*u+rng.normal(0,.35,n)
pressure=100+1.7*u+rng.normal(0,.55,n)
flow=35+1.1*u+rng.normal(0,.45,n)
level=62+0.55*u+rng.normal(0,.65,n)
level[150:]+=5.5 # a synthetic inconsistency in one variable
mat=np.corrcoef(np.vstack([temp,pressure,flow,level]))
fig,ax=plt.subplots(figsize=(7.8,6.4))
im=ax.imshow(mat,cmap='RdBu_r',vmin=-1,vmax=1)
labels=['Temperature','Pressure','Flow rate','Tank level']
ax.set_xticks(range(4),labels,rotation=25,ha='right'); ax.set_yticks(range(4),labels)
for i in range(4):
 for j in range(4): ax.text(j,i,f'{mat[i,j]:.2f}',ha='center',va='center',color='white' if abs(mat[i,j])>.55 else '#18334D',fontweight='bold')
ax.set_title('Synthetic multi-sensor correlation matrix',fontweight='bold',fontsize=14)
cb=fig.colorbar(im,ax=ax,shrink=.82); cb.set_label('Pearson correlation (r)')
fig.text(.5,.015,'Illustrative correlation only: statistical association is not a physical law or proof of causality.',ha='center',fontsize=8.5,color='#A23B46')
fig.savefig(OUT/'synthetic_sensor_correlation.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'synthetic_sensor_correlation.svg',bbox_inches='tight')
plt.close(fig)

# Event-level detector timeline
fig,ax=plt.subplots(figsize=(12.5,3.7))
ax.set_xlim(0,100); ax.set_ylim(0,4.2); ax.set_yticks([3.2,2.2,1.2],['Ground-truth event','Detector alarms','Event match'])
ax.set_xlabel('Time index (synthetic)'); ax.grid(axis='x')
ax.broken_barh([(22,45)],(2.92,.55),facecolors='#F2A900',alpha=.75)
ax.text(44,3.2,'Ground-truth attack interval',ha='center',va='center',fontsize=9,fontweight='bold')
for x in [18,25,30,39,50,59,72,78]:
 ax.vlines(x,1.9,2.58,color='#D94B5B',lw=2)
ax.broken_barh([(25,34)],(.92,.55),facecolors='#169B72',alpha=.85)
ax.text(42,1.2,'Matched detected interval',ha='center',va='center',fontsize=9,color='white',fontweight='bold')
ax.annotate('Detection delay',xy=(25,2.65),xytext=(22,2.0),arrowprops=dict(arrowstyle='->',color='#18334D'),fontsize=9,color='#18334D')
ax.annotate('False alarm outside event',xy=(18,2.4),xytext=(2,3.85),arrowprops=dict(arrowstyle='->',color='#A23B46'),fontsize=9,color='#A23B46')
ax.set_title('Event-level evaluation: match alarm intervals to attack events',fontsize=14,fontweight='bold',color='#122A43')
fig.text(.5,-.02,'Example timeline only. Define the matching tolerance and event-merging rule before evaluation.',ha='center',fontsize=9,color='#A23B46')
fig.savefig(OUT/'event_level_matching.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'event_level_matching.svg',bbox_inches='tight')
plt.close(fig)

print('Generated visual assets:', ', '.join(p.name for p in OUT.glob('*.png')))