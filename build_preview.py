import csv, json, sys

RECIP = {1:2,2:1,3:1,4:1,5:1,6:2,7:1,8:1,9:1,10:1,11:1,12:2,13:1,14:1,15:2,16:1,17:1,
         18:1,19:2,20:2,21:1,22:1,23:1,24:1,25:1,26:1,27:1,28:2,29:4,30:2,31:3,32:1,
         33:3,34:3,35:1,36:2,37:1,38:1,39:2,40:2,41:3,42:2,43:1,44:1,45:1,46:1,47:1,
         48:2,49:1,50:2,51:3,52:1}
EPOS = {1:1,2:1,3:2,4:2,5:2,6:2,7:1,8:2,9:3,10:2,11:1,12:1,13:1,14:1,15:1,16:1,17:1,18:1,
        19:2,20:2,21:1,22:1,23:1,24:1,25:1,26:1,27:1,28:1,29:2,30:1,31:2,32:2,33:1,34:2,
        35:2,36:2,37:2,38:2,39:1,40:2,41:2,42:2,43:1,44:2,45:3,46:3,47:1,48:2,49:2,50:2,
        51:2,52:2,53:2,54:1,55:2,56:2,57:2,58:2,59:2,60:2,61:2,62:2,63:2,64:1,65:2,66:2,
        67:2,68:2,69:3,70:1,71:1,72:1,73:1,74:1,75:1,76:1,77:1,78:1,79:1}

airports = []
with open("airports.csv", newline="") as f:
    for r in csv.reader(f):
        airports.append([r[0], r[1], r[2], r[3], r[4], r[5]])

# mirror exactly what FileMaker emits: every value a string
recip = [[str(k), str(v)] for k, v in sorted(RECIP.items())]
epos  = [[str(k), str(v)] for k, v in sorted(EPOS.items())]

# empty-result shape ExecuteSQL actually returns, to prove clean() handles it
runs = [[""]] if "--emptyruns" in sys.argv else [["1", "8/20/2026"], ["29", "8/25/2026"]]

payload = json.dumps({"airports": airports, "recip": recip, "epos": epos, "runs": runs},
                     ensure_ascii=False)

src = open("/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/airport-list.html").read()
marker = '/*DATA_JSON*/{"airports":[],"recip":[],"epos":[],"runs":[]}/*END_DATA_JSON*/'
assert marker in src, "placeholder marker not found"
open("/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/airport-list.preview.html","w").write(
    src.replace(marker, payload))
print("airports:", len(airports), "| payload bytes:", len(payload), "| runs:", runs[:1])
