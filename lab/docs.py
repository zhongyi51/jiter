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
 'cldr':'unicode-org/cldr-json/7d2b9cb11cec08f4d333ad73209deb3df0711c3b/cldr-json/cldr-annotations-full/annotations/en/annotations.json',
 'emoji':'iamcal/emoji-data/e77759c296ed37beb0dbd63908b43d8619509c6d/emoji.json',
'dicom':'Slicer/Slicer/91c5148cbfdc32f842546cdd91be089016ba79a4/Modules/Loadable/Terminologies/Resources/SegmentationCategoryTypeModifier-DICOM-Master.json',
'freecad':'FreeCAD/FreeCAD/984d1a33846ac5a25c19596ccef3d646bb2f201d/src/Mod/BIM/Presets/ifc_products_IFC4.json',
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
for k,blob in {'cldr':'e8c3ab09106c18940475c5e9d3d370e5170170f6', 'emoji':'6e516059682eea9ea57f462d70ba37466d62fcbe'}.items():
 f=p/(k+'.json')
 if f.exists():
  b=f.read_bytes()
  assert hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==blob
with open(p/'train.txt','w') as f:
 for k in ['electron','twitter','citm_catalog','canada','medium_response']:
  if not (p/(k+'.json')).exists():continue
  for m in (['dom','skip']+(['jD','jS'] if k in ('electron','twitter') else [])):
   print(m,k,12,0,'none',file=f)
with open(p/'probe.txt','w') as f:
 for k in ['electron','twitter','citm_catalog','canada','medium_response']:
  for m in ['dom','skip','keys','values','strings','ranges','scratch','owned']:
   print(m,k,5,0,'none',file=f)
# More held-out public data, all pinned by SHA-256.
import tarfile,io
for k,url,path,digest in [
 ('perfmon','https://static.crates.io/crates/x86/x86-0.47.0.crate','x86-0.47.0/x86data/perfmon_data/CLX/cascadelakex_core_v1.04.json','e5ae4b6f908265359f14bec4468b5ba1ae88b009713bce9cd5932fc4e06de7b0'),
 ('mime','https://registry.npmjs.org/mime-db/-/mime-db-1.54.0.tgz','package/db.json','96b8a5746867c832ab56743c05e46e73c9facb04879677df0b356f20496cb6cd'),
 ('idna','https://registry.npmjs.org/tr46/-/tr46-0.0.3.tgz','package/lib/mappingTable.json','b6b39724dca9011113a08d9d6910204062b58169e98952acdfbd19bf2c31bbff')]:
 f=p/(k+'.json')
 if f.exists():continue
 try:
  buf=sp.check_output(['curl','--retry','2','-fsSL','--max-time','30',url])
  with tarfile.open(fileobj=io.BytesIO(buf), mode='r:gz') as archive:
   data=archive.extractfile(path).read()
  assert hashlib.sha256(data).hexdigest()==digest
  f.write_bytes(data)
 except Exception as err:
  print('unavailable', k, type(err).__name__)
with open(p/'held.txt','w') as f:
 for k in ['arm64','bitwarden','freecad','cldr','emoji','perfmon','dicom','idna']:
  for m in ['jW','jV','dom','skip']+(['jD','jS'] if k=='bitwarden' else []):
   print(m,k,5,0,'none',file=f)
