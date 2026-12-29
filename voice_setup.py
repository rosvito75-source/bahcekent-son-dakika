"""Download only pinned public Seslen TTS ONNX data; check integrity.
Model weights CC BY-SA 4.0; code MIT. Generated narration disclosed as AI."""
import concurrent.futures,hashlib,os,pathlib,urllib.request
REV='864608bf65391e41564c5c45d56383c754ef8695'
BASE=f'https://huggingface.co/seslen-tr/seslen-tts/resolve/{REV}/'
FILES={
 'metin.onnx':(78259392,'f89d8a62c4274788105badcdbecf170a2a91a308f4cf3774beff550b85c2548c'),
 'ses.onnx':(247289667,'35e02cb65cf5b3007d84c0d9e21f8f1d424430521a3f8328c2e8037a5c111eea'),
 'stiller.npz':(184092,'67ec8b23ffa928ae00ad4f60356f5f1657411da7424b07b485b7d92f7c78ea45'),
 'sesler.json':(4098,'284c9ee754dd22e969b0d47261fd97eda7da02471f6d8bb441205c8638ac77fd'),
 'semboller.json':(1787,'97dd4e1809503a998803d05ce54fa1fbec94a6d16b41e2f328213778902c2544'),
}
def valid(path,size,digest):
 if not path.exists() or path.stat().st_size!=size:return False
 with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()==digest
def fetch(folder,name):
 size,digest=FILES[name];path=folder/name
 if valid(path,size,digest):return
 tmp=path.with_suffix(path.suffix+'.tmp');total=0
 try:
  req=urllib.request.Request(BASE+name,headers={'User-Agent':'BahcekentNewsRadar/1.0 public model retrieval'})
  with urllib.request.urlopen(req,timeout=75) as r,tmp.open('wb') as f:
   while chunk:=r.read(1024*1024):
    total+=len(chunk)
    if total>size:raise ValueError('Model length exceeded')
    f.write(chunk)
  if not valid(tmp,size,digest):raise ValueError('Model checksum mismatch')
  tmp.replace(path)
 finally:
  if tmp.exists():tmp.unlink()
def main():
 folder=pathlib.Path(os.environ.get('SESLEN_TTS_MODEL','.voice-model'));folder.mkdir(parents=True,exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:list(p.map(lambda n:fetch(folder,n),FILES))
 print('Pinned Turkish speech model verified.')
if __name__=='__main__':main()
