import csv, sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

def rd(f):
    return list(csv.DictReader(open(f, encoding='utf-8')))

P = rd("data/products.csv")
A = rd("data/price_anchors.csv")
N = rd("data/nutrition.csv")
U = rd("data/units.csv")

anchors_by_id = {r["product_id"]: r for r in A}
nut_by_id = {r["product_id"]: r for r in N}
unit_by_id = {r["product_id"]: r for r in U}

prods_by_cat = {}
for r in P:
    prods_by_cat.setdefault(r["category"], []).append(r)

out = []

print(f"{'Category':<15} | {'Brand':<20} | {'Name':<40} | {'Size':<10} | {'Barcode':<15} | {'ID'}")
print("-" * 115)

for cat, items in prods_by_cat.items():
    # Sort items: we want complete nutrition first, then smaller pack sizes
    def sort_key(p):
        pid = p["product_id"]
        is_comp = int(nut_by_id[pid]["is_complete"]) if pid in nut_by_id else 0
        pack_size = float(anchors_by_id[pid]["pack_size_g"]) if pid in anchors_by_id else 9999
        return (-is_comp, pack_size)
    
    sorted_items = sorted(items, key=sort_key)
    selected = sorted_items[:3]
    
    for p in selected:
        pid = p["product_id"]
        size = anchors_by_id[pid]["pack_size_g"] if pid in anchors_by_id else ""
        unit = unit_by_id[pid]["unit"] if pid in unit_by_id else "g"
        brand = p["brand"]
        name = p["name"]
        bc = p["barcode"]
        
        print(f"{cat:<15} | {brand[:20]:<20} | {name[:40]:<40} | {size+unit:<10} | {bc:<15} | {pid}")
        out.append([bc, pid, name, brand, size, unit, "", "", ""])

with open("data/anchors_to_price.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["barcode", "product_id", "name", "brand", "pack_size", "unit", "date", "price_inr", "source"])
    w.writerows(out)
