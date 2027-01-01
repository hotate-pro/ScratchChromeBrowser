import zipfile, json, sys
out=[]
def log(*a):
    a=[str(x) for x in a]
    out.append(''.join(a)+'\n')

z=zipfile.ZipFile('dist/ScratchChrome.sb3')
raw=z.read('project.json').decode('utf-8','utf-8')
cloud='☁'

def find_all(s, sub):
    res=[]
    start=0
    while True:
        i=s.find(sub,start)
        if i<0: break
        res.append(i)
        start=i+1
    return res

log('=== token scan in raw project.json (len=',len(raw),') ===')
toks=[cloud+' PING','_applyVars','applyVar','HTTPCloud','_vars_payload','_push_current_frame','_watch_loop','encode_char_map','setVariable','_applyVar','_vars',cloud+' PAL',cloud+' META',cloud+' FRAME',cloud+' SEQ','scratchattach']
for tok in toks:
    hits=find_all(raw, tok)
    log(f'"{tok}": count={len(hits)}, first_positions=', hits[:8])

with open('_tmp_analysis/token_scan.txt','w',encoding='utf-8') as f:
    f.write(''.join(out))
log('=== done ===')
