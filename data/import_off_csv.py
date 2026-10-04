import os
import sys
import pandas as pd
from collections import Counter, defaultdict
import csv
import re
import math
import datetime
import shutil

OFF_CSV_PATH = r"C:\Users\VINOD\OneDrive\Desktop\en.openfoodfacts.org.products.csv\en.openfoodfacts.org.products.csv"
RAW_DIR = "data/raw"
INDIA_CSV_PATH = os.path.join(RAW_DIR, "india_subset.csv")
WORLDWIDE_CSV_PATH = os.path.join(RAW_DIR, "worldwide_subset.csv")

EXPECTED_COLS = [
    "code", "product_name", "brands", "brands_tags", "categories_tags", "countries_tags",
    "quantity", "product_quantity", "product_quantity_unit", "nutriscore_grade",
    "energy-kj_100g", "energy-kcal_100g", "saturated-fat_100g", "sugars_100g",
    "salt_100g", "sodium_100g", "fiber_100g", "proteins_100g", "completeness",
    "image_front_small_url", "image_front_url", "image_small_url", "image_url"
]

CATEGORY_RULES = {
    "protein powder": {
        "name_keywords": ["protein powder", "whey", "isolate", "mass gainer"],
        "tag_keywords": ["en:protein-powders"]
    },
    "protein bars": {
        "name_keywords": ["protein bar"],
        "tag_keywords": ["en:protein-bars", "en:energy-bars"]
    },
    "ice cream": {
        "name_keywords": ["ice cream"],
        "tag_keywords": ["en:ice-creams", "en:ice-creams-and-sorbets"]
    },
    "chocolate": {
        "name_keywords": [],
        "tag_keywords": ["en:chocolates"],
        "exclude_name": ["biscuit"]
    },
    "dairy": {
        "name_keywords": ["yogurt", "curd", "lassi", "paneer", "cheese", "butter", "milk drink"],
        "tag_keywords": ["en:dairies", "en:cheeses", "en:yogurts"]
    },
    "namkeen": {
        "name_keywords": ["bhujia", "sev", "mixture", "chivda", "chakli", "murukku", "namkeen"],
        "tag_keywords": []
    },
    "chips": {
        "name_keywords": ["chips"],
        "tag_keywords": ["en:potato-crisps", "en:crisps"]
    },
    "drinks": {
        "name_keywords": ["soft drink", "juice", "energy drink", "iced tea"],
        "tag_keywords": ["en:beverages", "en:sodas", "en:fruit-juices"]
    },
    "other": {
        "name_keywords": ["biscuit", "instant noodle", "breakfast cereal", "peanut butter"],
        "tag_keywords": ["en:biscuits", "en:noodles", "en:breakfast-cereals"]
    }
}

BRAND_ALIASES = {
    "lays": "lay's",
    "lay s": "lay's",
    "haldirams": "haldiram's",
    "haldiram s": "haldiram's",
    "nestle": "nestlé",
    "kelloggs": "kellogg's",
    "kellogg s": "kellogg's",
    "cadbury": "cadbury's",
}

def get_actual_cols():
    with open(OFF_CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
    return [c for c in EXPECTED_COLS if c in header]

def map_category(name, tags):
    name = str(name).lower() if pd.notna(name) else ""
    tags = str(tags).lower() if pd.notna(tags) else ""
    
    for cat, rules in CATEGORY_RULES.items():
        exclude = rules.get("exclude_name", [])
        if any(ex in name for ex in exclude):
            continue
        if any(kw in name for kw in rules["name_keywords"]):
            return cat
        if any(kw in tags for kw in rules["tag_keywords"]):
            return cat
    return "unmapped"

def to_float(val):
    try:
        return float(val)
    except:
        return None

def parse_pack_size(qty_str, prod_qty):
    if pd.notna(prod_qty) and str(prod_qty).strip() != "":
        val = to_float(prod_qty)
        if val is not None:
            return val, 'g'
            
    if pd.notna(qty_str):
        qs = str(qty_str).lower().strip()
        m = re.search(r'([0-9\.]+)\s*(g|ml|kg|l)\b', qs)
        if m:
            val = to_float(m.group(1))
            if val is not None:
                unit = m.group(2)
                if unit == 'kg': val *= 1000; unit = 'g'
                if unit == 'l': val *= 1000; unit = 'ml'
                return val, unit
    return None, None

def sanitise(s):
    if pd.isna(s): return ""
    s = str(s)
    s = s.replace(',', '').replace('"', '').replace("'", '').replace('\t', ' ').replace('\n', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def dedupe_key(brand_tag, name):
    name = str(name).lower()
    name = re.sub(r'\d+', '', name)
    name = re.sub(r'\b(g|ml|kg|pack)\b', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return f"{brand_tag}_{name}"

def extract_valid_rows(df_in, drop_counts, is_worldwide=False):
    valid_rows = []
    
    for _, r in df_in.iterrows():
        if pd.isna(r.get('product_name')) or str(r['product_name']).strip() == "":
            drop_counts['no_name'] += 1
            continue
        if pd.isna(r.get('brands_tags')) or str(r['brands_tags']).strip() == "":
            drop_counts['no_brand'] += 1
            continue
            
        cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
        if cat == "unmapped":
            drop_counts['unmapped_cat'] += 1
            continue
            
        pack_size, unit = parse_pack_size(r.get('quantity'), r.get('product_quantity'))
        if pack_size is None:
            drop_counts['no_pack_size'] += 1
            continue
            
        if cat == "protein powder":
            if not (5 <= pack_size <= 5000):
                drop_counts['bad_pack_size'] += 1
                continue
        else:
            if not (5 <= pack_size <= 2000):
                drop_counts['bad_pack_size'] += 1
                continue
                
        energy_kj = to_float(r.get('energy-kj_100g'))
        if energy_kj is None:
            kcal = to_float(r.get('energy-kcal_100g'))
            if kcal is not None:
                energy_kj = kcal * 4.184
                
        sat_fat = to_float(r.get('saturated-fat_100g'))
        sugars = to_float(r.get('sugars_100g'))
        fiber = to_float(r.get('fiber_100g'))
        protein = to_float(r.get('proteins_100g'))
        
        salt = to_float(r.get('salt_100g'))
        if salt is None:
            sodium = to_float(r.get('sodium_100g'))
            if sodium is not None:
                salt = sodium * 2.5
                
        has_six = (energy_kj is not None and sat_fat is not None and sugars is not None and 
                   fiber is not None and protein is not None and salt is not None)
                   
        bad_nutrient = False
        if energy_kj is not None and not (0 <= energy_kj <= 4000): bad_nutrient = True
        for n in [sat_fat, sugars, fiber, protein, salt]:
            if n is not None and not (0 <= n <= 100): bad_nutrient = True
            
        if not bad_nutrient and sat_fat is not None and sugars is not None and fiber is not None and protein is not None:
            if sat_fat + sugars + fiber + protein > 100: bad_nutrient = True
            
        if bad_nutrient:
            drop_counts['bad_nutrient'] += 1
            continue
            
        is_complete = 1 if (has_six and not bad_nutrient) else 0
        
        has_img = 0
        img_url = ""
        for col in ['image_front_small_url', 'image_front_url', 'image_small_url', 'image_url']:
            if col in r and pd.notna(r[col]) and str(r[col]).strip() != "":
                img_url = str(r[col]).strip()
                has_img = 1
                break
                
        b_tag = str(r['brands_tags']).split(',')[0].strip().lower()
        if b_tag in BRAND_ALIASES:
            b_tag = BRAND_ALIASES[b_tag]
            
        comp_val = to_float(r.get('completeness'))
        if comp_val is None: comp_val = 0
        
        if unit is None: unit = 'g'
        if cat == 'drinks' or (cat == 'dairy' and ('milk' in str(r.get('product_name', '')).lower() or 'lassi' in str(r.get('product_name', '')).lower())):
            unit = 'ml'
            
        valid_rows.append({
            'barcode': str(r['code']),
            'name': sanitise(r['product_name']),
            'brand_tag': b_tag,
            'raw_brand': str(r.get('brands', '')).split(',')[0].strip(),
            'cat': cat,
            'pack_size': pack_size,
            'unit': unit,
            'energy_kj': energy_kj,
            'sat_fat': sat_fat,
            'sugars': sugars,
            'salt': salt,
            'fiber': fiber,
            'protein': protein,
            'is_complete': is_complete,
            'has_img': has_img,
            'img_url': img_url,
            'completeness': comp_val,
            'dedupe_key': dedupe_key(b_tag, str(r['product_name'])),
            'nutriscore': sanitise(r.get('nutriscore_grade', '')),
            'from_india': 0 if is_worldwide else 1,
            'countries_count': len(str(r.get('countries_tags', '')).split(',')) if is_worldwide else 1
        })
        
    return valid_rows

def step_4_to_10():
    actual_cols = get_actual_cols()
    
    print("\n--- Processing India rows ---")
    df_india = pd.read_csv(INDIA_CSV_PATH, dtype=str)
    
    drop_counts = Counter()
    valid_india = extract_valid_rows(df_india, drop_counts, is_worldwide=False)
    
    cat_brand_products = defaultdict(lambda: defaultdict(list))
    for r in valid_india:
        cat_brand_products[r['cat']][r['brand_tag']].append(r)
        
    needs_worldwide = set()
    for cat in CATEGORY_RULES.keys():
        if len(cat_brand_products[cat]) < 5:
            needs_worldwide.add(cat)
            
    valid_worldwide = []
    if needs_worldwide:
        print(f"\n--- Need worldwide fallback for: {needs_worldwide} ---")
        if not os.path.exists(WORLDWIDE_CSV_PATH):
            print("Extracting worldwide rows for needed categories...")
            first_chunk = True
            for chunk in pd.read_csv(OFF_CSV_PATH, sep='\t', dtype=str, on_bad_lines='skip', low_memory=False, chunksize=200000, usecols=actual_cols):
                rows_to_keep = []
                for idx, r in chunk.iterrows():
                    cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
                    if cat in needs_worldwide:
                        rows_to_keep.append(r)
                if rows_to_keep:
                    sub = pd.DataFrame(rows_to_keep)
                    sub.to_csv(WORLDWIDE_CSV_PATH, index=False, mode='w' if first_chunk else 'a', header=first_chunk)
                    first_chunk = False
                    
        df_ww = pd.read_csv(WORLDWIDE_CSV_PATH, dtype=str)
        mask = ~df_ww['countries_tags'].str.contains('en:india', na=False, case=False)
        df_ww = df_ww[mask]
        
        valid_worldwide = extract_valid_rows(df_ww, drop_counts, is_worldwide=True)
        for r in valid_worldwide:
            if r['cat'] in needs_worldwide:
                cat_brand_products[r['cat']][r['brand_tag']].append(r)

    brand_display_names = {}
    brand_freq = defaultdict(Counter)
    for cat in cat_brand_products:
        for b_tag in cat_brand_products[cat]:
            for r in cat_brand_products[cat][b_tag]:
                san_brand = sanitise(r['raw_brand'])
                if san_brand:
                    brand_freq[b_tag][san_brand] += 1
                    
    for b_tag, ctr in brand_freq.items():
        if ctr:
            brand_display_names[b_tag] = ctr.most_common(1)[0][0]
        else:
            brand_display_names[b_tag] = b_tag
            
    selected_products = []
    
    for cat in CATEGORY_RULES.keys():
        b_dict = cat_brand_products[cat]
        brand_pools = {}
        for b_tag, prods in b_dict.items():
            deduped = {}
            for p in prods:
                key = p['dedupe_key']
                if key not in deduped:
                    deduped[key] = p
                else:
                    old = deduped[key]
                    if p['is_complete'] > old['is_complete']:
                        deduped[key] = p
                    elif p['is_complete'] == old['is_complete'] and p['has_img'] > old['has_img']:
                        deduped[key] = p
                    elif p['is_complete'] == old['is_complete'] and p['has_img'] == old['has_img'] and p['completeness'] > old['completeness']:
                        deduped[key] = p
            
            sorted_prods = list(deduped.values())
            sorted_prods.sort(key=lambda x: (x['is_complete'], x['has_img'], x['from_india'], x['countries_count'], x['completeness']), reverse=True)
            if sorted_prods:
                brand_pools[b_tag] = sorted_prods
                
        cat_selected = []
        brand_keys = list(brand_pools.keys())
        
        def brand_score(b_tag):
            prods = brand_pools[b_tag]
            has_india = any(p['from_india']==1 for p in prods)
            avg_countries = sum(p['countries_count'] for p in prods) / len(prods)
            return (has_india, avg_countries)
            
        brand_keys.sort(key=brand_score, reverse=True)
        
        counts_per_brand = defaultdict(int)
        idx = 0
        while len(cat_selected) < 20 and len(brand_keys) > 0:
            b_tag = brand_keys[idx % len(brand_keys)]
            if counts_per_brand[b_tag] < 4 and len(brand_pools[b_tag]) > 0:
                p = brand_pools[b_tag].pop(0)
                cat_selected.append(p)
                counts_per_brand[b_tag] += 1
            
            if counts_per_brand[b_tag] >= 4 or len(brand_pools[b_tag]) == 0:
                brand_keys.remove(b_tag)
            else:
                idx += 1
                
        selected_products.extend(cat_selected)
        
    selected_products.sort(key=lambda x: (x['cat'], brand_display_names[x['brand_tag']]))
    
    for i, p in enumerate(selected_products):
        p['product_id'] = f"P{i+1:03d}"
        p['final_brand'] = brand_display_names[p['brand_tag']]
        
    backup_dir = "data/placeholder_backup"
    os.makedirs(backup_dir, exist_ok=True)
    files_to_backup = ['products.csv', 'nutrition.csv', 'price_anchors.csv', 'price_history.csv', 'events_truth.csv']
    for f in files_to_backup:
        src = os.path.join("data", f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(backup_dir, f))
            
    valid_from = (datetime.date.today().replace(day=1) - datetime.timedelta(days=330)).replace(day=1).strftime("%Y-%m-%d")
    
    def write_csv(filename, header, rows):
        tmp = f"data/{filename}.tmp"
        with open(tmp, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        os.replace(tmp, f"data/{filename}")
        
    prods = [[p['product_id'], p['name'], p['final_brand'], p['cat'], p['barcode']] for p in selected_products]
    write_csv("products.csv", ['product_id', 'name', 'brand', 'category', 'barcode'], prods)
    
    nuts = []
    for p in selected_products:
        row = [
            p['product_id'], valid_from, 
            "" if p['energy_kj'] is None else round(p['energy_kj'], 2),
            "" if p['sat_fat'] is None else round(p['sat_fat'], 2),
            "" if p['sugars'] is None else round(p['sugars'], 2),
            "" if p['salt'] is None else round(p['salt'], 2),
            "" if p['fiber'] is None else round(p['fiber'], 2),
            "" if p['protein'] is None else round(p['protein'], 2),
            p['is_complete']
        ]
        nuts.append(row)
    write_csv("nutrition.csv", ['product_id','valid_from','energy_kj','sat_fat_g','sugars_g','salt_g','fibre_g','protein_g','is_complete'], nuts)
    
    anchors = [[p['product_id'], "", "", p['pack_size'], ""] for p in selected_products]
    write_csv("price_anchors.csv", ['product_id','date','price_inr','pack_size_g','source'], anchors)
    
    ns = [[p['product_id'], p['nutriscore']] for p in selected_products]
    write_csv("off_nutriscore.csv", ['product_id','grade'], ns)
    
    units = [[p['product_id'], p['unit']] for p in selected_products]
    write_csv("units.csv", ['product_id','unit'], units)
    
    sel_log = [[p['product_id'], p['barcode'], p['cat'], p['final_brand'], p['from_india'], p['completeness'], p['has_img']] for p in selected_products]
    write_csv("selection_log.csv", ['product_id','barcode','category','brand','from_india','completeness','has_img'], sel_log)
    
    rep = []
    rep.append("# Data Coverage Report\n")
    
    for cat in CATEGORY_RULES.keys():
        cat_prods = [p for p in selected_products if p['cat'] == cat]
        b_set = set(p['final_brand'] for p in cat_prods)
        completes = sum(1 for p in cat_prods if p['is_complete'])
        images = sum(1 for p in cat_prods if p['has_img'])
        ww_used = "Yes" if any(p['from_india'] == 0 for p in cat_prods) else "No"
        
        rep.append(f"## {cat.title()}")
        if len(b_set) < 5 or len(cat_prods) < 12:
            rep.append("**BELOW TARGET**")
        rep.append(f"- Product count: {len(cat_prods)}")
        rep.append(f"- Brand count: {len(b_set)}")
        rep.append(f"- Brands: {', '.join(b_set)}")
        rep.append(f"- Complete nutrition: {completes}")
        rep.append(f"- Images: {images}")
        rep.append(f"- Worldwide fallback used: {ww_used}")
        rep.append("")
        
    with open("data/coverage_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(rep))
        
    print("\n--- Cleaning Rules Drop Counts ---")
    for k, v in drop_counts.most_common():
        print(f"{k}: {v}")
        
    print("\nProcessing complete!")

if __name__ == "__main__":
    step_4_to_10()
