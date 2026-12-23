from pathlib import Path
import hashlib,lzma,shutil,json,subprocess as sp
p=Path('data')
p.mkdir(exist_ok=True)
b=Path('crates/jiter/benches')
for src in (b/'data').glob('*.json.xz'):
 (p/src.stem).write_bytes(lzma.decompress(src.read_bytes()))
for key in ['true_object','medium_response','string_array','unicode_dense']:
 shutil.copy(b/(key+'.json'),p/(key+'.json'))
urls={
'dicom':'Slicer/Slicer/91c5148cbfdc32f842546cdd91be089016ba79a4/Modules/Loadable/Terminologies/Resources/SegmentationCategoryTypeModifier-DICOM-Master.json',
'freecad':'FreeCAD/FreeCAD/main/src/Mod/BIM/Presets/ifc_products_IFC4.json',
'bitwarden':'bitwarden/clients/b10107cf332fc78f2cd91126d124881a11d36848/package-lock.json',
'electron':'electron-react-boilerplate/electron-react-boilerplate/e5b8242d8b21a4290c3a1f18ae3b64167e9de04a/package-lock.json',
'vscode':'microsoft/vscode/1.100.0/package-lock.json',
'arm64':'golang/go/go1.26.12/src/cmd/vendor/golang.org/x/arch/arm64/arm64asm/inst.json',
}
for k,url in urls.items():
 f=p/(k+'.json')
 if not f.exists():
  if sp.run(['curl','--retry','3','-fsSL','--max-time','45','https://raw.githubusercontent.com/'+url,'-o',f]).returncode:
   f.unlink(missing_ok=True)
   print('unavailable', k)
hashes=json.loads(Path('lab/hashes.json').read_text())
hashes['freecad']='72c5e02c4257845c6969338f0a43cedbd874f903840f687a4ca59953991361fb'
hashes['dicom']='01ba4514d90142a05af24744552b30a5ffa40af96c5e6efbdd3c47bcc91d673d'
for k,h in hashes.items():
 f=p/(k+'.json')
 if not f.exists(): continue
 assert hashlib.sha256(f.read_bytes()).hexdigest()==h,k
with open(p/'train.txt','w') as f:
 for k in ['electron','twitter','citm_catalog','canada','medium_response']:
  if not (p/(k+'.json')).exists():continue
  for m in (['dom','skip']+(['jD','jS'] if k in ('electron','twitter') else [])):
   print(m,k,12,0,'none',file=f)
with open(p/'probe.txt','w') as f:
 for k in ['electron','twitter','citm_catalog','canada','medium_response']:
  for m in ['dom','skip','keys','values','strings','ranges','scratch','owned']:
   print(m,k,5,0,'none',file=f)
