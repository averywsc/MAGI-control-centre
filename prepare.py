"""Fetch the pinned local build inputs. All network work happens at build time."""
from pathlib import Path
import hashlib
import subprocess
import sys
import urllib.request
import zipfile
import tempfile
import shutil

root = Path(__file__).resolve().parent
cache = root / ".build"
cache.mkdir(exist_ok=True)
web = cache / "web"
version = "1.0.4370.26"
model = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
def fetch(url, target, expected):
    if not target.is_file():
        print("Fetching", target.name)
        with urllib.request.urlopen(url, timeout=120) as response, target.with_suffix(".part").open("wb") as stream:
            shutil.copyfileobj(response, stream)
        target.with_suffix(".part").replace(target)
    if hashlib.sha256(target.read_bytes()).hexdigest().lower()!=expected.lower():
        raise ValueError("Digest mismatch. Check "+str(target))
    return target

def main():
    sdk = fetch(f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{version}/microsoft.web.webview2.{version}.nupkg",cache/"web.zip","1C0DACAC84B70109B3FD42F90C53A0BA942ABC3A87590D7A4E0CCD86E4A06CF4")
    with zipfile.ZipFile(sdk) as z:
        for member in ['lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll','runtimes/win-x64/native/WebView2Loader.dll','LICENSE.txt','NOTICE.txt']:
            z.extract(member,web)
    if (cache/"model.zip").exists():return
    fetch(model+"onnx/model_quint8_avx2.onnx",cache/"model.onnx","b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21")
    fetch(model+"tokenizer.json",cache/"tokenizer.json","be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037")
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        packages=Path(tmp)/"packages"
        subprocess.run([sys.executable,"-m","pip","install","--no-compile","--only-binary=:all:","--no-deps","--target",str(packages),"-r",str(root/"requirements.txt")],check=True)
        with zipfile.ZipFile(cache/"model.part","w",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in packages.rglob('*'):
                path=p.relative_to(packages)
                if not p.is_file() or '__pycache__' in path.parts or 'tests' in path.parts:continue
                if path.parts[0]=='onnxruntime' and len(path.parts)>2 and path.parts[1]!='capi':continue
                if path.parts[0]=='bin':continue
                z.write(p,str(Path('packages')/path))
            for s in ['model.onnx','tokenizer.json']:z.write(cache/s,s)
            z.write(root/'assets'/'MiniLM-LICENSE.txt','MiniLM-LICENSE.txt')
        (cache/"model.part").replace(cache/"model.zip")

if __name__=="__main__":
    if sys.version_info[:2]!=(3,12) or sys.maxsize < 2**32:raise RuntimeError("Use x64 Python 3.12")
    main()
