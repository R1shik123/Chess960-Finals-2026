"""Build calconv.py = calibrated.py (Pilot + 11 frozen tuned evaluation weights) plus the convert.py mop-up
extension. Both inputs are pinned by hash; the result is frozen once written."""
from pathlib import Path
import hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
PINS={'pilot.py':'a8f81058c48b2ddb2e92c7f91a750f33eed84a438000a7da8bbafe59cbd97c7d','convert.py':'1588a8c18870224be7f93ac71e5fe0f8c111b914caa44239d9a23fac242465e0'}
for n,h in PINS.items():assert sha(n)==h,n+' changed'
pilot,conv,cal=(Path(n).read_text() for n in ('pilot.py','convert.py','calibrated.py'))
assert cal.startswith(pilot[:pilot.index('\n_warm_up()')]),'calibrated.py is not Pilot plus weights'
old='\tif clock>20 and not(mop and USE_MOPUP2):'
start=conv.index('\tif not mop and wk is not None and bk is not None:')
block=conv[start:conv.index(old,start)]
assert pilot.count(old)==1 and cal.count(old)==1 and block.count('\n')==6
out=cal.replace(old,block+old)
assert len(out)-len(cal)==len(conv)-len(pilot)
path=Path('calconv.py')
if path.exists():assert path.read_text()==out,'calconv.py is frozen. Choose a fresh build name.'
else:path.write_text(out)
print('inputs calibrated',sha('calibrated.py')[:16],'convert',sha('convert.py')[:16])
print('calconv.py',sha('calconv.py'),len(out.encode()),'bytes')
