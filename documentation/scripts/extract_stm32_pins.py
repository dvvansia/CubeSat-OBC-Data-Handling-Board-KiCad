import pymupdf, sys, re, json
d = pymupdf.open(sys.argv[1])
out = []
for pno in range(68, 88):
    pg = d[pno]
    if "pin definitions" not in pg.get_text(): continue
    for t in pg.find_tables().tables:
        for r in t.extract():
            r = [(c or "").replace("\n", " ") for c in r]
            out.append(r)
json.dump(out, open(sys.argv[2], "w"))
for r in out[:6]: print(r)
