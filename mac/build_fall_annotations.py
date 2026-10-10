import os, glob, csv

# 97 annotations in sorted-clip order (transcribed from your verified list)
ANN = ["13-17","7-10","2 onwards","4-6","2-6","2-5","3-6","8-12","7-11","4-7",
"6-10","3-5","11-13","9-12","8-11","4-7","3-7","3-6","11-14","4-7",
"4-7","4-7","1-3","7-10","9-12","1 onwards","6-9","4-6","6-8","7-9",
"3-6","4-6","4-8","0-3","4-8","4-8","5-8","4-7","8-10","8-10",
"10-13","6-9","7-10","4-7","3-6","6-9","4-7","6-8","6-9","6-9",
"6-9","0-2","6-9","6-9","4-7","8-11","6-9","0 onwards","18-21","0-2",
"6-9","0-1","3-6","0 onwards","0 onwards","5-9","0-2","6-9","2-5","1 onwards",
"0 onwards","9-12","4-8","4-8","1-3","9-12","1-4","9-11","5-7","10-12",
"6-9","14-16","12-14","8-10","10-13","0 onwards","0 onwards","8-11","4-7","3-6",
"4-8","15-17","9-12","12-17","9-12","11-14","12-15"]

falls = sorted(glob.glob("clips/fall_*.npy"))
assert len(falls) == len(ANN), f"MISMATCH: {len(falls)} clips vs {len(ANN)} annotations"

def parse(ann):
    if "onwards" in ann:
        a = int(ann.split()[0]); return ("onwards", a, None)
    a, b = ann.replace(" ", "").split("-"); return ("range", int(a), int(b))

rows = []
print(f"{'clip':<16}{'annotation':<12}{'upright':<10}{'skip':<10}{'lying'}")
for path, ann in zip(falls, ANN):
    name = os.path.basename(path).replace(".npy","")
    kind, a, b = parse(ann)
    if kind == "onwards":
        upright = f"0-{a-1}" if a>0 else "none"
        skip = "none"; lying = f"{a}-29"
        rows.append([name, ann, "onwards", a, -1])
    else:
        upright = f"0-{a-1}" if a>0 else "none"
        skip = f"{a}-{b}"; lying = f"{b+1}-29"
        rows.append([name, ann, "range", a, b])
    print(f"{name:<16}{ann:<12}{upright:<10}{skip:<10}{lying}")

with open("fall_annotations.csv","w",newline="") as f:
    w = csv.writer(f); w.writerow(["clip","annotation","kind","a","b"]); w.writerows(rows)
print(f"\nWrote fall_annotations.csv ({len(rows)} clips)")
