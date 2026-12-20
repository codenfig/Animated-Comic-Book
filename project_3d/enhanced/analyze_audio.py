"""Create frame-rate spectral envelope and lyric-guided visemes from the original MP3.
No speech-recognition engine: approximate, hand-correctable phonetic timing.
"""
import subprocess, json, re
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfiltfilt
root=Path(__file__).resolve().parent
source=root.parent/'full_song'; timeline=json.loads((source/'timeline.json').read_text())
sr=16000; fps=24
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(source/'audio/Listen_to_the_Quiet.mp3'),'-f','f32le','-ac','1','-ar',str(sr),'-'])
y=np.frombuffer(raw,dtype=np.float32).astype(np.float64)
# Midrange emphasis helps separate sung voice from kick/bass. This is not vocal isolation.
mid=sosfiltfilt(butter(3,[300,3100],btype='bandpass',fs=sr,output='sos'),y)
N=round(timeline['duration']*fps); amps=[]; bright=[]
for i in range(N):
 c=round((i+.5)*sr/fps);a=max(0,c-440);b=min(len(y),c+440)
 w=mid[a:b]; amps.append(np.sqrt(np.mean(w*w)) if len(w) else 0)
 if len(w)>40:
  z=abs(np.fft.rfft(w*np.hanning(len(w))))**2; fq=np.fft.rfftfreq(len(w),1/sr)
  bright.append(float((z[fq>1700].sum()+1e-9)/(z.sum()+1e-9)))
 else:bright.append(0)
amps=np.array(amps);lo,hi=np.percentile(amps,[13,91]);env=np.clip((amps-lo)/max(1e-5,hi-lo),0,1)
env=np.convolve(env,[.18,.64,.18],mode='same')
# Key English digraphs and mouth shapes: M closed, O round, E stretched, A open, F lip/bite, C small consonant.
dictionary={'quiet':'C O A C','listen':'C E C C','wisdom':'C E C M','friendship':'F C E C E M','mountain':'M O C A C','echoes':'E C O C','disagree':'C E C A C E','every':'E F C E','shouted':'C O C E C','answer':'A C C E','answers':'A C C E C','harder':'C A C E','little':'C E C E','follow':'F O C O','sound':'C O C C','smallest':'C M O C E C','sometimes':'C A M C A M C','breath':'M C E C','breathe':'M C E C','bellbird':'M E C M E C','ringing':'C E C E C','softly':'C O F C E','through':'C C O','gray':'C C A','silver':'C E C F E','feather':'F E C E','safer':'C A F E','stepping':'C C E M E C','stones':'C C O C','different':'C E F E C','inviting':'E C F A C E C','invitingly':'E C F A C E C E','tone':'C O C','leader':'C E C E','everyone':'E F E E O C','friendship':'F C E C E M','waiting':'C A C E C','wherever':'C E C E F E','shown':'C O C','show':'C O','way':'C A','say':'C A','day':'C A','turns':'C E C','around':'A C O C C','come':'C A M','com':'C A M','mist':'M E C C','on':'O C','the':'C E','a':'A','to':'C O','with':'C E C','us':'A C','and':'A C','is':'E C','it':'E C','has':'C A C','now':'C O','see':'C E','hear':'C E C','hears':'C E C','one':'C A C','clue':'C C O','first':'F E C C','must':'M A C','help':'C E C M','place':'M C A C','face':'F A C','smiles':'C M A C C','lifting':'C E F C E C','let':'C E C','brighten':'M C A C E C','gentle':'C E C E','each':'E C','other':'O C E','found':'F O C C','tamu':'C A M O','tamu’s':'C A M O C','mara':'M A C A','calling':'C O C E C','can':'C A C','makes':'M A C C','points':'M O C C','toward':'C O C A C','when':'C E C','will':'C E C','was':'C O C','we':'C E','have':'C A F','then':'C E C','find':'F A C C','at':'A C','her':'C E C','stops':'C C O M C','each':'E C','one':'C A C','sings':'C E C C'}
def word_shapes(word):
 if word in dictionary:return dictionary[word].split()
 return [{'a':'A','e':'E','i':'E','o':'O','u':'O','m':'M','b':'M','p':'M','f':'F','v':'F'}.get(c,'C') for c in word if c.isalpha()] or ['C']
out=[]
for cue in timeline['shots']:
 start=round(cue['start']*fps);end=round(cue['end']*fps)
 words=re.findall(r"[a-z]+(?:[’'][a-z]+)?",cue['lyric'].lower())
 seq=[]
 for word in words:seq += word_shapes(word)+['C']
 weights=np.array([1.5 if x in 'AOE' else .65 if x in 'MF' else .7 for x in seq]); cum=np.cumsum(weights)/weights.sum()
 for i in range(start,end):
  p=(i-start+.5)/(end-start);j=min(len(seq)-1,np.searchsorted(cum,p));v=seq[j] if cue.get('kind') not in ('title','outro') else 'C'
  # Hold the vowel while energy is high, soften the consonants; close MBP when appropriate.
  e=float(env[min(i,N-1)]); out.append([round(e,4),v,round(bright[min(i,N-1)],4)])
(root/'audio_visemes.json').write_text(json.dumps({'fps':fps,'duration':timeline['duration'],'method':'midrange energy + approximate lyric-based mouth-shape sequence; not verified phoneme alignment','frame_features':out},separators=(',',':')))
print('Audio analysed',len(out),'frames,',len(timeline['shots']),'cues')
