"""Build a self-contained, static portfolio site with a tested supplier view."""
import argparse,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--report",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    report=json.loads(a.report.read_text());assert report["passed"]
    a.out.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(ROOT.parent/"demo/index.html",a.out/"manufacturing.html")
    css=(ROOT.parent/"dashboard/style.css").read_text()
    extra=(ROOT/"web.css").read_text()
    payload=json.dumps(report,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    supplier=(ROOT/"supplier.html").read_text().replace("/*__CSS__*/",css+"\n"+extra).replace("__DATA__",payload)
    (a.out/"supply-chain.html").write_text(supplier)
    (a.out/"index.html").write_text((ROOT/"landing.html").read_text().replace("/*__CSS__*/",css+"\n"+extra))
if __name__=="__main__":main()
