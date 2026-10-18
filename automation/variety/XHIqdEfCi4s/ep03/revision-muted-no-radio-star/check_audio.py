from pathlib import Path
import json,subprocess
import numpy as np

HERE=Path(__file__).resolve().parent
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(HERE/'preview.mp4'),'-map','0:a:0','-ac','2','-ar','48000','-f','f32le','pipe:1'])
samples=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
intervals=[
    ('第一段演唱静音',318.8,395.8,True),
    ('第二段演唱静音',471.1,481.2,True),
    ('第一段演唱前对白',314.5,317.5,False),
    ('第一段演唱后对白',397.3,402.0,False),
    ('第二段演唱前对白',467.6,470.6,False),
    ('第二段演唱后对白',483.1,486.5,False),
    ('结束对白',541.7,546.3,False),
]
checks=[]
for label,a,b,muted in intervals:
    part=samples[round(a*48000):round(b*48000)]
    peak=float(np.max(np.abs(part)));rms=float(np.sqrt(np.mean(part.astype(np.float64)**2)))
    db=float(20*np.log10(max(peak,1e-12)))
    assert peak<0.0001 if muted else peak>0.005,(label,db)
    checks.append({'label':label,'start':a,'end':b,'expected_muted':muted,'max_dbfs':round(db,2),'rms':rms,'pass':True})
report={'pass':True,'decoded_entire_audio':True,'sample_rate':48000,'channels':2,'measured_checks':checks,'scope':'Objective silence/retained dialogue checks; no full subjective listening claimed.'}
(HERE/'audio-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
