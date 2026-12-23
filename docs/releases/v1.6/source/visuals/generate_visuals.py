from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10.5,
    'svg.fonttype': 'path',  # Embed vector glyph outlines; rendering does not depend on viewer fonts.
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
x=base.copy(); x[105:145]+=8.0; series.append(('False Data Injection (FDI)', x, 'A bias is added to a copied sensor signal'))
# Replay: copied earlier segment
x=base.copy(); x[105:145]=x[55:95]; series.append(('Replay Attack',x,'Previously valid samples are transmitted again'))
# Freeze
x=base.copy(); x[105:145]=x[104]; series.append(('Sensor Freeze',x,'One constant value is repeated for a period of time'))
# Drift
x=base.copy(); x[105:]+=np.linspace(0,7,len(t)-105); series.append(('Gradual Drift',x,'A small error accumulates over time'))
# Spike
x=base.copy(); x[118:123]+=np.array([3,8,11,7,2]); series.append(('Spike Injection',x,'A sharp, short-lived change occurs'))
# Cross sensor: sensor A healthy; B modified offset while each locally plausible
x=base.copy(); x[105:145]+=5.5; series.append(('Multi-sensor Inconsistency',x,'One channel diverges from a related sensor'))
for ax,(title,y,note) in zip(axs.ravel(),series):
    ax.plot(t, base, lw=1.35, color='#2563EB', alpha=.78, label='Reference / normal')
    ax.plot(t, y, lw=1.7, color='#D94B5B', label='Observed / manipulated')
    ax.axvspan(105,144,color='#F2A900',alpha=.13)
    ax.set_title(title, loc='left', fontweight='bold', color='#18334D')
    ax.set_xlabel('Sample index'); ax.set_ylabel('Synthetic signal value')
    ax.grid(True)
    # Pattern names carry the explanation; keep labels outside the plotted data area.
axs[0,0].legend(loc='upper left',fontsize=8,frameon=False)
fig.suptitle('Six Sensor Manipulation Patterns | Synthetic Examples', fontsize=16, fontweight='bold', color='#122A43')
fig.text(.5,-.01,'Signals are synthetic training examples, not benchmark data or model performance results.',ha='center',fontsize=9,color='#A23B46')
fig.savefig(OUT/'six_attack_patterns.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'six_attack_patterns.svg',bbox_inches='tight')
plt.close(fig)

# Process pipeline architecture as clean vector infographic
fig, ax = plt.subplots(figsize=(13.5,4.7))
ax.set_xlim(0,13.5); ax.set_ylim(0,4.8); ax.axis('off')
steps=[
 ('01','Data Ingestion','Raw message\\nand source','#2563EB'),
 ('02','Trust\\nControl','Identity • HMAC\\n• freshness','#10B7A5'),
 ('03','Validation','Schema • units\\n• timestamps','#F2A900'),
 ('04','Feature\\nEngineering','Temporal and\\ncontextual','#2563EB'),
 ('05','Detection','Rules • ML\\n• deep learning','#169B72'),
 ('06','Event\\nCorrelation','Sensor • type\\n• time','#10B7A5'),
 ('07','Evidence\\n& Audit','Decision • trace\\n• reports','#193653'),
]
for i,(num,title,sub,col) in enumerate(steps):
    x=.18+i*1.9
    patch=FancyBboxPatch((x,1.35),1.62,1.9,boxstyle='round,pad=0.08,rounding_size=0.12',fc='white',ec='#D4DFEA',lw=1.2)
    ax.add_patch(patch)
    ax.add_patch(FancyBboxPatch((x,3.05),1.62,.18,boxstyle='round,pad=0.02,rounding_size=0.05',fc=col,ec=col))
    ax.text(x+.81,2.82,num,ha='center',va='center',fontsize=9,color=col,fontweight='bold')
    ax.text(x+.81,2.32,title,ha='center',va='center',fontsize=8.6,color='#132F49',fontweight='bold',linespacing=1.0) 
    ax.text(x+.81,1.72,sub,ha='center',va='center',fontsize=7.1,color='#546A80',wrap=True,linespacing=1.15)
    if i<6:
        ax.add_patch(FancyArrowPatch((x+1.66,2.3),(x+1.84,2.3),arrowstyle='-|>',mutation_scale=12,color='#7890A6',lw=1.6))
ax.text(6.75,4.42,'Reference Pipeline | From Raw Data to Auditable Decisions',ha='center',fontsize=14,fontweight='bold',color='#122A43')
ax.text(6.75,.60,'Keep raw measurements, derived features, model decisions and events separately traceable.',ha='center',fontsize=9,color='#52677D')
fig.savefig(OUT/'reference_pipeline.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'reference_pipeline.svg',bbox_inches='tight')
plt.close(fig)

# Evaluation split, visual distinction by unit of generalization
fig, axs = plt.subplots(3,1,figsize=(12,5.6),constrained_layout=True)
rows=[
 ('Temporal split','Past → future',[(0,60,'#2563EB','Train'),(60,78,'#F2A900','Validation'),(78,100,'#169B72','Test')]),
 ('Device split','Seen vs. unseen devices',[(0,65,'#2563EB','Training devices'),(65,80,'#F2A900','Validation devices'),(80,100,'#169B72','Unseen test devices')]),
 ('Event split','Independent attack events',[(0,58,'#2563EB','Training events'),(58,78,'#F2A900','Validation events'),(78,100,'#169B72','Independent test events')]),
]
for ax,(title,sub,parts) in zip(axs,rows):
    ax.set_xlim(0,100); ax.set_ylim(0,1); ax.set_yticks([]); ax.set_xticks([0,20,40,60,80,100]); ax.set_xlabel('Training data allocation (%)')
    ax.set_title(title+' — '+sub,loc='left',fontweight='bold')
    for a,b,col,label in parts:
        ax.barh(.48,b-a,left=a,height=.36,color=col,alpha=.88)
        ax.text(a+(b-a)/2,.48,label,ha='center',va='center',color='white',fontsize=9,fontweight='bold')
    ax.grid(axis='x')
fig.suptitle('Choose the data split that matches the generalization claim',fontsize=15,fontweight='bold',color='#122A43')
fig.text(.5,-.01,'Do not split overlapping windows from one event across sets; fit preprocessing on training data only.',ha='center',fontsize=9,color='#A23B46')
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
ax.set_title('Synthetic Multi-Sensor Correlation Matrix',fontweight='bold',fontsize=14)
cb=fig.colorbar(im,ax=ax,shrink=.82); cb.set_label('Pearson correlation (r)')
fig.text(.5,.015,'Correlation is shown for teaching only; it is not a physical law or proof of causation.',ha='center',fontsize=8.5,color='#A23B46')
fig.savefig(OUT/'synthetic_sensor_correlation.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'synthetic_sensor_correlation.svg',bbox_inches='tight')
plt.close(fig)

# Event-level detector timeline
fig,ax=plt.subplots(figsize=(12.5,4.1),constrained_layout=False)
fig.subplots_adjust(left=.19,right=.98,top=.82,bottom=.24)\nax.set_xlim(0,100); ax.set_ylim(0,4.2); ax.set_yticks([3.2,2.2,1.2],['Ground-truth event','Detector alerts','Event match'])
ax.set_xlabel('Time index (synthetic)',labelpad=12); ax.grid(axis='x')
ax.broken_barh([(22,45)],(2.92,.55),facecolors='#F2A900',alpha=.75)
ax.text(44,3.2,'Attack event interval',ha='center',va='center',fontsize=9,fontweight='bold')
for x in [18,25,30,39,50,59,72,78]:
 ax.vlines(x,1.9,2.58,color='#D94B5B',lw=2)
ax.broken_barh([(25,34)],(.92,.55),facecolors='#169B72',alpha=.85)
ax.text(42,1.2,'Matched detection interval',ha='center',va='center',fontsize=9,color='white',fontweight='bold')
ax.annotate('Detection delay',xy=(25,2.65),xytext=(22,2.0),arrowprops=dict(arrowstyle='->',color='#18334D'),fontsize=9,color='#18334D')
ax.annotate('False alarm outside event',xy=(18,2.4),xytext=(2,3.85),arrowprops=dict(arrowstyle='->',color='#A23B46'),fontsize=9,color='#A23B46')
ax.set_title('Event-Level Evaluation: Matching Alert and Attack Intervals',fontsize=14,fontweight='bold',color='#122A43')
fig.text(.5,.055,'Illustrative timeline. Define matching tolerance and event-merging rules before evaluation.',ha='center',fontsize=8.5,color='#A23B46')
fig.savefig(OUT/'event_level_matching.png',dpi=220,bbox_inches='tight')
fig.savefig(OUT/'event_level_matching.svg',bbox_inches='tight')
plt.close(fig)

print('Generated visual assets:', ', '.join(p.name for p in OUT.glob('*.png')))

# v1.6 bespoke vector visuals; no human/portrait imagery.
from matplotlib.patches import Circle, Rectangle, Polygon
from matplotlib.colors import LinearSegmentedColormap

# Cover illustration: industrial plant, connected sensors, network mesh and analytics panel.
fig=plt.figure(figsize=(16,9),dpi=150)
ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,16); ax.set_ylim(0,9); ax.axis("off")
gradient=np.outer(np.ones(900),np.linspace(0,1,1600))
cmap=LinearSegmentedColormap.from_list("industrial_night",["#06182D","#0B3151","#155578","#173A5D"])
ax.imshow(gradient,extent=(0,16,0,9),origin="lower",cmap=cmap,aspect="auto")
rng=np.random.default_rng(515)
for x,w,h in [(0.2,.8,2.4),(1.2,.6,3.3),(2.1,.9,2.7),(3.25,.55,3.8),(4.15,.85,2.8),(5.15,.6,4.0),(6.2,.8,2.6),(7.2,.7,3.5),(8.3,.8,2.8),(9.3,.55,3.9),(10.3,.85,2.8),(11.4,.65,3.6),(12.45,.9,2.8),(13.65,.65,3.75),(14.6,.95,3.1)]:
    ax.add_patch(Rectangle((x,.45),w,h,fc="#102B45",ec="#39708D",lw=1,alpha=.94))
    for yy in np.arange(.75,h+.2,.47):
        for xx in np.arange(x+.12,x+w-.04,.2):
            if rng.random()>.38: ax.add_patch(Rectangle((xx,yy),.05,.09,fc="#F2B75C",ec="none",alpha=.85))
for x,y,w,h in [(1,.62,1.45,2.1),(3,.62,1.65,2.7),(6,.62,1.55,2.2),(8.05,.62,1.85,2.5),(11.1,.62,1.6,2.65),(13.2,.62,1.15,2)]:
    ax.add_patch(Rectangle((x,y),w,h,fc="#1A405D",ec="#78ADC4",lw=1.8))
    ax.add_patch(Circle((x+w/2,y+h),w/2,fc="#225170",ec="#90C4D8",lw=1.2))
for x,h in [(5,5.1),(7.5,4.3),(10.2,5.45),(14.55,4.7)]:
    ax.add_patch(Rectangle((x,.5),.5,h,fc="#254D68",ec="#94B9CA",lw=1.3))
    ax.add_patch(Rectangle((x-.08,h+.45),.66,.2,fc="#D5E4E9",ec="none"))
for y,lw in [(1.02,8),(1.45,4.5),(2,2.4)]:
    ax.plot([0,16],[y,y],color="#07182A",lw=lw+3,solid_capstyle="round",alpha=.9)
    ax.plot([0,16],[y,y],color="#5FA8C8",lw=lw,solid_capstyle="round",alpha=.86)
for x,y in [(2.15,1.75),(4.15,2.18),(6.75,1.9),(9.05,2.42),(11.75,1.9),(14,2.2)]:
    ax.add_patch(Circle((x,y),.22,fc="#0C2740",ec="#3ADAF1",lw=2))
    ax.add_patch(Circle((x,y),.07,fc="#B6F4FF",ec="none"))
    ax.add_patch(Circle((x,y),.34,fc="none",ec="#24C8E6",lw=.8,alpha=.6))
    ax.plot([x,x],[y+.24,y+.67],color="#55DFF2",lw=1.1)
mesh=[(1,6.6),(2.5,7.4),(4.1,6.65),(5.4,7.8),(7.1,6.85),(8.8,7.75),(10.3,6.8),(12,7.7),(13.8,6.8),(15.1,7.55)]
for i,(x,y) in enumerate(mesh):
    ax.add_patch(Circle((x,y),.055,fc="#79E8FF",ec="none"))
    if i<len(mesh)-1: ax.plot([x,mesh[i+1][0]],[y,mesh[i+1][1]],color="#1BC7F0",lw=1,alpha=.52)
panel=FancyBboxPatch((7.25,4),7.8,2.58,boxstyle="round,pad=.12,rounding_size=.16",fc="#09233B",ec="#36CFF1",lw=2,alpha=.96)
ax.add_patch(panel)
cx=np.linspace(7.7,12.05,90)
for amp,off,col in [(.22,5.55,"#43D6F0"),(.18,5.12,"#F4B64F"),(.12,4.72,"#77A8FF")]:
    yy=off+amp*np.sin(np.linspace(0,5*np.pi,len(cx)))+rng.normal(0,.028,len(cx))
    ax.plot(cx,yy,color=col,lw=1.9)
ax.axvspan(9.75,10.05,ymin=.55,ymax=.73,color="#E45B6A",alpha=.2)
ax.plot([9.88,9.98,10.08],[5.3,5.95,5.34],color="#FF8E6B",lw=2.2)
for i,h in enumerate([.2,.35,.3,.5,.68,.44,.72,.55,.82,.62,.75,.9,.68,.86,.98,.78,.9]):
    ax.add_patch(Rectangle((7.72+i*.25,4.2),.12,h,fc="#27B8DF",ec="none",alpha=.86))
shield=Polygon([(13.15,5.85),(14.25,6.12),(14.25,5),(13.7,4.42),(13.15,5)],closed=True,fc="#0C3654",ec="#42E1F7",lw=2)
ax.add_patch(shield); ax.add_patch(Circle((13.7,5.35),.22,fc="none",ec="#5CE6FF",lw=2)); ax.add_patch(Rectangle((13.63,5.04),.14,.28,fc="#5CE6FF",ec="none"))
fig.savefig(OUT/"illustrated_iot_cover_16x9.png",dpi=180,bbox_inches="tight")
fig.savefig(OUT/"illustrated_iot_cover_16x9.svg",bbox_inches="tight"); plt.close(fig)

# Trust-layer infographic.
fig,ax=plt.subplots(figsize=(13,5.2)); ax.set_xlim(0,13); ax.set_ylim(0,5.2); ax.axis("off")
layers=[("01","Device identity","Key / certificate","#2563EB"),("02","Message integrity","HMAC / signature","#10B7A5"),("03","Freshness & order","Nonce / sequence","#F2A900"),("04","Physical plausibility","Rules / residuals","#169B72")]
for i,(num,title,detail,col) in enumerate(layers):
    x=.35+i*3.18
    ax.add_patch(FancyBboxPatch((x,.95),2.72,2.95,boxstyle="round,pad=.1,rounding_size=.14",fc="white",ec="#D7E2EE",lw=1.3))
    ax.add_patch(Rectangle((x,3.55),2.72,.23,fc=col,ec=col))
    ax.text(x+.28,3.18,num,fontsize=11,color=col,fontweight="bold")
    ax.text(x+.28,2.55,title,fontsize=12,color="#17314A",fontweight="bold")
    ax.text(x+.28,1.45,detail,fontsize=10,color=col,fontweight="bold")
    if i<3: ax.add_patch(FancyArrowPatch((x+2.76,2.4),(x+3.1,2.4),arrowstyle="-|>",mutation_scale=13,color="#8299AD"))
ax.text(6.5,4.7,"TRUST IS A STACK — PASSING ONE LAYER DOES NOT PROVE THE NEXT",ha="center",fontsize=13,fontweight="bold",color="#132D46")
fig.savefig(OUT/"trust_architecture_layers.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"trust_architecture_layers.svg",bbox_inches="tight"); plt.close(fig)

# Replay timeline: device event time vs system receive time.
fig,ax=plt.subplots(figsize=(13,5.4)); ax.set_xlim(0,100); ax.set_ylim(0,5.2); ax.set_yticks([])
ax.set_xlabel("System observation time →"); ax.grid(axis="x",alpha=.35)
ax.axhline(3.55,xmin=.03,xmax=.97,color="#5F7790",lw=1.5); ax.axhline(1.6,xmin=.03,xmax=.97,color="#5F7790",lw=1.5)
ax.text(1,3.95,"DEVICE EVENT TIME",fontsize=11,fontweight="bold",color="#1E4764"); ax.text(1,2,"SYSTEM RECEIVE TIME",fontsize=11,fontweight="bold",color="#1E4764")
for x in [24,36,48,60,72]:
    ax.scatter([x],[3.55],s=60,color="#2563EB"); ax.text(x,3.1,f"t{x}",ha="center",fontsize=8,color="#2563EB")
    ax.scatter([x],[1.6],s=60,color="#10B7A5"); ax.text(x,1.1,f"r{x}",ha="center",fontsize=8,color="#0A8F83")
ax.scatter([48],[3.55],s=170,facecolors="none",edgecolors="#D84A5B",linewidths=2); ax.scatter([72],[1.6],s=170,facecolors="none",edgecolors="#D84A5B",linewidths=2)
ax.annotate("Old event_time received again later",xy=(72,1.9),xytext=(49,4.65),arrowprops=dict(arrowstyle="->",color="#D84A5B",lw=1.8),color="#B63D4B",fontsize=10,ha="center")
ax.set_title("REPLAY DETECTION REQUIRES TWO CLOCKS AND MESSAGE ORDER",fontsize=14,fontweight="bold",color="#132D46",pad=16)
fig.text(.5,.015,"Synthetic timeline: a stale event timestamp is not the same as a late network arrival.",ha="center",fontsize=8.5,color="#A23B46")
fig.savefig(OUT/"replay_time_semantics.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"replay_time_semantics.svg",bbox_inches="tight"); plt.close(fig)

# Model-family map.
fig,ax=plt.subplots(figsize=(12.8,5.6)); ax.set_xlim(0,12.8); ax.set_ylim(0,5.6); ax.axis("off")
families=[("Statistical baselines","Robust Z • EWMA • CUSUM • IQR","#2563EB"),("Classical ML","Isolation Forest • Random Forest • SVM","#10B7A5"),("Deep learning","MLP • CNN1D • LSTM • GRU • Autoencoder","#F2A900"),("Hybrid decisions","Rules • model votes • event correlation","#169B72")]
for i,(title,methods,col) in enumerate(families):
    y=4.5-i*1.08; ax.add_patch(FancyBboxPatch((.65,y-.55),11.5,.78,boxstyle="round,pad=.08,rounding_size=.12",fc="white",ec="#D9E3EC",lw=1)); ax.add_patch(Rectangle((.65,y-.55),.14,.78,fc=col,ec=col))
    ax.text(1.05,y-.08,title,fontsize=12,fontweight="bold",color="#18344E",va="center"); ax.text(5.2,y-.08,methods,fontsize=10.4,color="#50687D",va="center")
ax.text(6.4,5.35,"MODEL COMPLEXITY SHOULD FOLLOW EVIDENCE AND BASELINE QUALITY",ha="center",fontsize=13,fontweight="bold",color="#132D46")
fig.text(.5,.03,"Optional model families need independent splits, calibration, error analysis and runtime reporting.",ha="center",fontsize=8.5,color="#A23B46")
fig.savefig(OUT/"model_family_map.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"model_family_map.svg",bbox_inches="tight"); plt.close(fig)

# Conceptual data model (ER).
fig,ax=plt.subplots(figsize=(13,7)); ax.set_xlim(0,13); ax.set_ylim(0,7); ax.axis("off")
entities=[(.35,4.85,2.35,1.35,"DEVICE","device_id (PK)\nname • site"),(3.25,4.85,2.55,1.35,"SENSOR","sensor_id (PK)\ndevice_id (FK) • unit"),(6.45,4.85,2.75,1.35,"MEASUREMENT","measurement_id (PK)\nevent_time • received_at"),(9.85,4.85,2.8,1.35,"SCENARIO / DATASET","scenario_id (PK)\nseed • version • hash"),(1,1.75,2.6,1.35,"ATTACK EVENT","event_id (PK)\nattack_type • interval"),(4.25,1.75,2.65,1.35,"PREDICTION","prediction_id (PK)\nscore • label • model_id"),(7.5,1.75,2.6,1.35,"EXPERIMENT","experiment_id (PK)\nsplit • metrics • seed"),(10.6,1.75,2.05,1.35,"AUDIT / ALERT","alert_id (PK)\nstatus • severity")]
for x,y,w,h,title,body in entities:
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.07,rounding_size=.1",fc="white",ec="#BFCFDC",lw=1.2)); ax.add_patch(Rectangle((x,y+h-.28),w,.28,fc="#173D5D",ec="#173D5D"))
    ax.text(x+w/2,y+h-.14,title,ha="center",va="center",fontsize=9,fontweight="bold",color="white"); ax.text(x+w/2,y+.46,body,ha="center",va="center",fontsize=8.1,color="#425B70")
for start,end in [((2.7,5.52),(3.25,5.52)),((5.8,5.52),(6.45,5.52)),((9.2,5.52),(9.85,5.52)),((4.5,4.85),(2.35,3.1)),((7.7,4.85),(5.55,3.1)),((7.7,4.85),(8.8,3.1)),((9,2.4),(10.6,2.4))]:
    ax.add_patch(FancyArrowPatch(start,end,arrowstyle="-|>",mutation_scale=10,color="#10A6B6",lw=1.2,connectionstyle="arc3,rad=.06"))
ax.text(6.5,6.65,"TRACEABLE DATA MODEL — RAW MEASUREMENTS ARE NOT MODEL DECISIONS",ha="center",fontsize=13,fontweight="bold",color="#132D46")
fig.text(.5,.02,"Conceptual ER model. Exact constraints depend on the deployed database schema.",ha="center",fontsize=8.5,color="#A23B46")
fig.savefig(OUT/"iot_data_model_er.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"iot_data_model_er.svg",bbox_inches="tight"); plt.close(fig)

# Evaluation levels.
fig,ax=plt.subplots(figsize=(13,5.7)); ax.set_xlim(0,13); ax.set_ylim(0,5.7); ax.axis("off")
blocks=[("POINT LEVEL","Precision • Recall • F1\nFPR • PR-AUC","Correctness of each sample","#2563EB"),("EVENT LEVEL","Event P/R/F1 • Delay\nMissed events • type accuracy","Were attack episodes detected?","#10B7A5"),("OPERATIONAL","False alarms / sensor-hour\nLatency • memory • throughput","Can operators use the alert stream?","#F2A900")]
for i,(title,metrics,question,col) in enumerate(blocks):
    x=.55+i*4.25; ax.add_patch(FancyBboxPatch((x,.85),3.75,3.65,boxstyle="round,pad=.1,rounding_size=.14",fc="white",ec="#D7E2EC",lw=1.2)); ax.add_patch(Rectangle((x,4.18),3.75,.22,fc=col,ec=col))
    ax.text(x+.25,3.65,title,fontsize=12,fontweight="bold",color=col); ax.text(x+.25,2.62,metrics,fontsize=11,color="#1E3C58",linespacing=1.6); ax.text(x+.25,1.28,question,fontsize=9,color="#647B8F",wrap=True)
ax.text(6.5,5.15,"EVALUATE THE UNIT OF FAILURE THAT MATCHES THE CLAIM",ha="center",fontsize=14,fontweight="bold",color="#132D46")
fig.savefig(OUT/"evaluation_metric_map.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"evaluation_metric_map.svg",bbox_inches="tight"); plt.close(fig)

# Official 100-point base + 40-point bonus.
fig,ax=plt.subplots(figsize=(12.5,4.9))
parts=[("Domain & attacks",10),("Related work",10),("Design & architecture",30),("Scope & limitations",20),("Test/evaluation design",20),("Report & sources",5),("Presentation",5)]
palette=["#2563EB","#10B7A5","#315D82","#547FA0","#F2A900","#169B72","#8B72C9"]; left=0
for i,(name,value) in enumerate(parts):
    ax.barh(2.55,value,left=left,height=.55,color=palette[i],label=name); ax.text(left+value/2,2.55,str(value),ha="center",va="center",color="white",fontweight="bold",fontsize=9); left+=value
left=0
for i,(name,value) in enumerate([("Implementation",10),("Quantitative results",10),("Localization",10),("Novelty",10)]):
    col=["#10B7A5","#2563EB","#F2A900","#169B72"][i]; ax.barh(1.35,value,left=left,height=.55,color=col); ax.text(left+value/2,1.35,str(value),ha="center",va="center",color="white",fontweight="bold",fontsize=9); left+=value
ax.set_yticks([2.55,1.35],["Base score (100)","Bonus score (40)"]); ax.set_xlim(0,100); ax.set_xticks(np.arange(0,101,10)); ax.grid(axis="x",alpha=.3)
ax.set_title("OFFICIAL SCORING — BASE REQUIREMENTS AND BONUS EVIDENCE",fontsize=14,fontweight="bold",color="#132D46",pad=14)
ax.text(50,.38,"Base score: 100 points  |  Bonus: 40 points",ha="center",fontsize=9,color="#A23B46")
ax.legend(loc="upper center",bbox_to_anchor=(.5,-.05),ncol=4,frameon=False,fontsize=8)
fig.savefig(OUT/"official_scoring_100_40.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"official_scoring_100_40.svg",bbox_inches="tight"); plt.close(fig)

# Synthetic-only v0.4 baseline metrics (not an industrial result).
fig,ax=plt.subplots(figsize=(10.5,5.2))
labels=["Point Macro-F1\n(raw)","Point Macro-F1\n(smoothed)","Event F1\n(raw)","Event F1\n(smoothed)"]; values=[.518,.420,.560,.500]
bars=ax.bar(np.arange(4),values,color=["#2563EB","#7CA6E8","#10B7A5","#82CFC5"],width=.62)
for bar,value in zip(bars,values): ax.text(bar.get_x()+bar.get_width()/2,value+.018,f"{value:.3f}",ha="center",fontsize=10,fontweight="bold",color="#18344E")
ax.set_ylim(0,1); ax.set_ylabel("Score (0–1)"); ax.set_xticks(np.arange(4),labels); ax.grid(axis="y",alpha=.3)
ax.set_title("SYNTHETIC v0.4 TEST BASELINE — NOT AN INDUSTRIAL RESULT",fontsize=13,fontweight="bold",color="#132D46",pad=12)
fig.text(.5,.015,"50,000 synthetic rows • 10 independent scenarios • scenario-group split",ha="center",fontsize=8.5,color="#A23B46")
fig.savefig(OUT/"synthetic_v04_baseline_results.png",dpi=220,bbox_inches="tight"); fig.savefig(OUT/"synthetic_v04_baseline_results.svg",bbox_inches="tight"); plt.close(fig)

print("v1.6 visual source generated")
