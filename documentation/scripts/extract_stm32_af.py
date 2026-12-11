import pymupdf, sys, re, json
d = pymupdf.open(sys.argv[1])
rows = {}
for pno in range(86, 103):
    pg = d[pno]
    txt = pg.get_text()
    if "Alternate function AF" not in txt: continue
    hi = "AF8" in txt.split("Alternate function")[1][:20]
    for t in pg.find_tables().tables:
        for r in t.extract():
            r = [(c or "").replace("\n", "") for c in r]
            for i, c in enumerate(r[:3]):
                if re.fullmatch(r"P[A-H]\d+", c.strip()):
                    vals = r[i+1:i+9]
                    rows.setdefault(c.strip(), {})["AF8-15" if hi else "AF0-7"] = vals
                    break
json.dump(rows, open(sys.argv[2], "w"), indent=0)
print(len(rows))
for k in ["PA0","PA1","PA2","PA3","PA4","PA5","PA6","PA7","PA8","PA9","PA10","PA11","PA12","PA15","PB0","PB1","PB2","PB3","PB4","PB5","PB6","PB7","PB8","PB9","PB10","PB11","PB12","PB13","PB14","PB15","PC0","PC1","PC2","PC3","PC4","PC5","PC6","PC7","PC8","PC9","PC10","PC11","PC12","PD2"]:
    print(k, rows.get(k))
