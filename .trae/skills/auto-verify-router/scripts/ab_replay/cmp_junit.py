import glob,sys,xml.etree.ElementTree as ET
def load(d):
    r={}
    for f in glob.glob(d+"/*.xml"):
        for tc in ET.parse(f).getroot().iter("testcase"):
            k=tc.get("classname")+"#"+tc.get("name")
            st="fail" if tc.find("failure") is not None or tc.find("error") is not None else ("skip" if tc.find("skipped") is not None else "pass")
            r[k]=(st, (tc.find("failure").get("message","")[:120] if tc.find("failure") is not None else ""))
    return r
b=load(sys.argv[1]); c=load(sys.argv[2])
fb={k for k,v in b.items() if v[0]=="fail"}; fc={k for k,v in c.items() if v[0]=="fail"}
print("B total",len(b),"fail",len(fb)); print("C total",len(c),"fail",len(fc)); print("fail sets equal:",fb==fc)
print("in B not C:",sorted(set(b)-set(c))); print("C-only classes:",sorted({k.split('#')[0].split('.')[-1] for k in set(c)-set(b)}))
print("B-pass-but-C-not:",[k for k in b if k in c and b[k][0]=="pass" and c[k][0]!="pass"])
print("sample msg:",next(iter(b[k][1] for k in fb)))
