import os
import sys
import pandas as pd
from collections import Counter, defaultdict
import csv
import re
import datetime
import shutil

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

OFF_CSV_PATH = r"C:\Users\VINOD\OneDrive\Desktop\en.openfoodfacts.org.products.csv\en.openfoodfacts.org.products.csv"
RAW_DIR = "data/raw"
INDIA_CSV_PATH = os.path.join(RAW_DIR, "india_subset.csv")
WORLDWIDE_CSV_PATH = os.path.join(RAW_DIR, "worldwide_subset.csv")
MANUAL_PRODS_PATH = "data/manual_products.csv"
MANUAL_OVER_PATH = "data/manual_overrides.csv"

# CONFIG BLOCK
ALLOW_WORLDWIDE_FALLBACK = False

EXPECTED_COLS = [
    "code", "product_name", "brands", "brands_tags", "categories_tags", "countries_tags",
    "quantity", "product_quantity", "product_quantity_unit", "nutriscore_grade",
    "energy-kj_100g", "energy-kcal_100g", "saturated-fat_100g", "sugars_100g",
    "salt_100g", "sodium_100g", "fiber_100g", "proteins_100g", "completeness",
    "image_front_small_url", "image_front_url", "image_small_url", "image_url"
]

CATEGORY_RULES = {
    "protein powder": {
        "tag": ["en:protein-powders"],
        "kw": ["protein powder", "whey", "isolate", "mass gainer"]
    },
    "protein bars": {
        "tag": ["en:protein-bars", "en:energy-bars"],
        "kw": ["protein bar"]
    },
    "ice cream": {
        "tag": ["en:ice-creams", "en:frozen-desserts"],
        "kw": ["ice cream"],
        "exclude_kw": ["plant-based powder", "protein powder"]
    },
    "chocolate": {
        "tag": ["en:chocolates"],
        "kw": [],
        "exclude_kw": ["biscuit"]
    },
    "dairy": {
        "tag": ["en:dairies", "en:yogurts", "en:cheeses", "en:milks", "en:butters", "en:paneer", "en:lassi"],
        "kw": ["yogurt", "curd", "lassi", "paneer", "cheese", "butter", "milk drink"],
        "exclude_kw": ["chips", "chocolate", "bakery", "ghee"]
    },
    "namkeen": {
        "tag": ["en:namkeen", "en:indian-snacks", "en:salty-snacks", "en:bhujias"],
        "kw": ["bhujia", "sev", "chivda", "chakli", "murukku", "namkeen"],
        "exclude_kw": ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus", "beverage", "drink"]
    },
    "chips": {
        "tag": ["en:potato-crisps", "en:crisps", "en:chips-and-fries"],
        "kw": ["chips"]
    },
    "drinks": {
        "tag": ["en:beverages", "en:sodas", "en:fruit-juices", "en:carbonated-drinks", "en:iced-teas", "en:ready-to-drink", "en:waters"],
        "kw": ["soft drink", "juice", "energy drink", "iced tea"],
        "exclude_kw": ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate"]
    },
    "other": {
        "tag": ["en:biscuits", "en:noodles", "en:breakfast-cereals"],
        "kw": ["biscuit", "instant noodle", "breakfast cereal", "peanut butter"]
    }
}

BRAND_ALIASES = {
    "thumsup": "Thums Up", "thumps up": "Thums Up", "thums up": "Thums Up",
    "cococola": "Coca-Cola", "cocacola": "Coca-Cola", "coca cola": "Coca-Cola", "cocacola company": "Coca-Cola", "coca-cola company": "Coca-Cola", "coca-cola": "Coca-Cola",
    "too yumm": "Too Yumm", "too yum": "Too Yumm",
    "balaji wafer": "Balaji", "balaji wafers": "Balaji", "balaji namkeen": "Balaji", "balaji": "Balaji",
    "britannia digestive": "Britannia", "britannnia": "Britannia", "britannia": "Britannia",
    "haldirams": "Haldiram's", "haldiram s": "Haldiram's", "haldiram's": "Haldiram's",
    "kelloggs": "Kellogg's", "kellogg s": "Kellogg's", "kellogg's": "Kellogg's",
    "lays": "Lay's", "lay s": "Lay's", "lay's": "Lay's",
    "hersheys": "Hershey's", "hershey s": "Hershey's", "hershey's": "Hershey's",
    "cadbury": "Cadbury", "cadburys": "Cadbury", "cadbury s": "Cadbury", "cadbury's": "Cadbury"
}

CORPORATE_BRANDS = ['mondelez international', 'mondelez', 'unilever', 'nestle', 'nestlé', 'mars international', 'pepsico', 'mars']

EXPECTED_BRANDS = {
    "chips": ["Lay's", "Kurkure", "Bingo", "Uncle Chipps", "Haldiram's", "Balaji", "Pringles", "Too Yumm", "Cornitos"],
    "namkeen": ["Haldiram's", "Bikaji", "Bikano", "Balaji", "Parle", "Mirch Masala", "Chheda's", "Gopal"],
    "drinks": ["Coca-Cola", "Thums Up", "Sprite", "Pepsi", "Limca", "Maaza", "Frooti", "Real", "Tropicana", "Paper Boat", "Red Bull", "Monster"],
    "ice cream": ["Amul", "Kwality Wall's", "Vadilal", "Havmor", "Mother Dairy", "Baskin-Robbins", "Cream Bell"],
    "dairy": ["Amul", "Mother Dairy", "Nestle", "Epigamia", "Britannia", "Milky Mist", "Verka"],
    "chocolate": ["Cadbury", "Nestle", "Amul", "Ferrero", "Hershey's", "Mars", "Lindt"],
    "protein bars": ["RiteBite", "Yoga Bar", "MuscleBlaze", "The Whole Truth", "Fast&Up"],
    "protein powder": ["MuscleBlaze", "Optimum Nutrition", "AS-IT-IS", "Myprotein", "Avvatar", "Dymatize"],
    "other": []
}

def get_actual_cols():
    with open(OFF_CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
    return [c for c in EXPECTED_COLS if c in header]

def map_category(name, tags):
    name = str(name).lower() if pd.notna(name) else ""
    tags = str(tags).lower() if pd.notna(tags) else ""
    
    # 1. Tag match beats keyword match
    for cat, rules in CATEGORY_RULES.items():
        if any(t in tags for t in rules["tag"]):
            if cat == "dairy":
                pass
            if cat == "drinks":
                if any(t in tags for t in ["en:teas", "en:tea-bags", "en:coffees", "en:herbal-teas"]):
                    if not any(t in tags for t in ["en:iced-teas", "en:ready-to-drink", "en:beverage-ready-to-drink"]):
                        continue
                if "syrup" in name or "powder" in name or "concentrate" in name:
                    if not any(t in tags for t in ["en:ready-to-drink", "en:beverage-ready-to-drink"]):
                        continue
            if cat == "namkeen":
                if any(ex in tags for ex in ["en:jams", "en:jellies", "en:spreads", "en:breads", "en:soups", "en:dips", "en:hummus", "en:beverages"]):
                    continue
                if any(ex in name for ex in ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus"]):
                    continue
            return cat
            
    # 2. Keyword match ONLY IF no other category's tag matches
    for cat, rules in CATEGORY_RULES.items():
        if any(ex in name for ex in rules.get("exclude_kw", [])):
            continue
        if cat == "namkeen":
            if re.search(r'\b(bhujia|sev|chivda|chakli|murukku|namkeen)\b', name):
                if not any(ex in name for ex in ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus"]):
                    return cat
            continue
        if cat == "drinks":
            if any(ex in name for ex in ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate"]):
                continue
        if cat == "dairy":
            if any(ex in name for ex in ["chip", "chocolate", "bakery", "ghee"]):
                continue
        
        if any(kw in name for kw in rules["kw"]):
            return cat

    return "unmapped"

def normalize_brand(b_str, name):
    orig_b = b_str
    b_str = str(b_str).lower()
    
    if "sold by hindustan unilever" in b_str:
        return "Brooke Bond"
        
    brands = [re.sub(r'^[a-z]{2,3}:', '', b.strip()) for b in b_str.split(',')]
    if not brands: return None
    b0 = brands[0]
    
    b_clean = re.sub(r'[^\w\s]', '', b0).strip()
    if not b_clean: return None
    
    if b_clean in BRAND_ALIASES:
        b0 = BRAND_ALIASES[b_clean]
        
    b_clean_lower = re.sub(r'[^\w\s]', '', b0).strip().lower()
    
    for corp in CORPORATE_BRANDS:
        if b_clean_lower == corp or b_clean_lower.startswith(corp):
            b0 = None
            for b in brands[1:]:
                b_c = re.sub(r'[^\w\s]', '', b).strip().lower()
                if b_c not in CORPORATE_BRANDS and len(b_c) > 2:
                    b0 = b.strip().title()
                    break
            if not b0:
                known = ["cadbury", "kitkat", "kwality wall", "snickers", "lay's", "lays", "maggi", "milky bar"]
                n = str(name).lower()
                for kb in known:
                    if kb in n:
                        if kb == "kwality wall": kb = "Kwality Wall's"
                        if kb == "lay's" or kb == "lays": kb = "Lay's"
                        b0 = kb.title()
                        break
            break
            
    if not b0:
        return None
        
    b_clean2 = re.sub(r'[^\w\s]', '', b0.lower()).strip()
    if b_clean2 in BRAND_ALIASES:
        return BRAND_ALIASES[b_clean2]
        
    if b0.lower() == b0: 
        b0 = b0.title()
    return b0

def looks_like_junk(b, freq):
    if len(b) < 3: return True
    if not re.search(r'[aeiouyAEIOUY]', b): return True
    if freq <= 1 and re.search(r'[^aeiouyAEIOUY\W\d_]{4,}', b): return True
    return False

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
    name = re.sub(r'\b(g|ml|kg|l|pack)\b', '', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return f"{brand_tag}_{name}"

def main():
    actual_cols = get_actual_cols()
    
    print("\n--- A2: Loading overrides and manual products ---")
    overrides = {}
    if os.path.exists(MANUAL_OVER_PATH):
        with open(MANUAL_OVER_PATH, 'r', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                overrides[r['barcode']] = r['action']
                
    manual_prods = {}
    if os.path.exists(MANUAL_PRODS_PATH):
        with open(MANUAL_PRODS_PATH, 'r', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                manual_prods[r['barcode']] = r['category']
                
    print("\n--- A2: Processing India rows ---")
    df_india = pd.read_csv(INDIA_CSV_PATH, dtype=str)
    
    raw_brand_freq = Counter()
    for _, r in df_india.iterrows():
        b = str(r.get('brands_tags', '')).split(',')[0].strip().lower()
        if b: raw_brand_freq[b] += 1
        
    drop_counts = Counter()
    drop_log = []
    
    def process_row(r, is_worldwide):
        bc = str(r.get('code'))
        if bc in overrides:
            action = overrides[bc]
            if action == 'drop':
                drop_counts['manual_drop'] += 1
                return None
            elif action.startswith('recategorize:'):
                cat = action.split(':', 1)[1]
            else:
                cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
        else:
            cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
            
        if bc in manual_prods:
            cat = manual_prods[bc]
            
        if cat == "unmapped" and bc not in manual_prods:
            drop_counts['unmapped_cat'] += 1
            return None
            
        if pd.isna(r.get('product_name')) or str(r['product_name']).strip() == "":
            drop_counts['no_name'] += 1
            return None
            
        if pd.isna(r.get('brands_tags')) or str(r['brands_tags']).strip() == "":
            drop_counts['no_brand'] += 1
            return None
            
        brand = normalize_brand(r.get('brands_tags', ''), r.get('product_name', ''))
        if not brand:
            drop_counts['unresolved_corporate'] += 1
            drop_log.append(f"Unresolved corporate: {r.get('brands_tags')} | name: {r.get('product_name')}")
            return None
            
        freq = raw_brand_freq.get(str(r.get('brands_tags', '')).split(',')[0].strip().lower(), 0)
        if looks_like_junk(brand, freq):
            drop_counts['junk_brand'] += 1
            drop_log.append(f"Junk brand dropped: {brand} (freq={freq})")
            return None
            
        pack_size, unit = parse_pack_size(r.get('quantity'), r.get('product_quantity'))
        if pack_size is None:
            drop_counts['no_pack_size'] += 1
            return None
            
        if cat == "protein powder":
            if not (5 <= pack_size <= 5000):
                drop_counts['bad_pack_size'] += 1
                return None
        else:
            if not (5 <= pack_size <= 2000):
                drop_counts['bad_pack_size'] += 1
                return None
                
        energy_kj = to_float(r.get('energy-kj_100g'))
        if energy_kj is None:
            kcal = to_float(r.get('energy-kcal_100g'))
            if kcal is not None: energy_kj = kcal * 4.184
                
        sat_fat = to_float(r.get('saturated-fat_100g'))
        sugars = to_float(r.get('sugars_100g'))
        fiber = to_float(r.get('fiber_100g'))
        protein = to_float(r.get('proteins_100g'))
        
        salt = to_float(r.get('salt_100g'))
        if salt is None:
            sodium = to_float(r.get('sodium_100g'))
            if sodium is not None: salt = sodium * 2.5
                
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
            return None
            
        is_complete = 1 if (has_six and not bad_nutrient) else 0
        
        has_img = 0
        img_url = ""
        for col in ['image_front_small_url', 'image_front_url', 'image_small_url', 'image_url']:
            if col in r and pd.notna(r[col]) and str(r[col]).strip() != "":
                img_url = str(r[col]).strip()
                has_img = 1
                break
                
        comp_val = to_float(r.get('completeness'))
        if comp_val is None: comp_val = 0
        
        if unit is None: unit = 'g'
        if cat == 'drinks' or (cat == 'dairy' and ('milk' in str(r.get('product_name', '')).lower() or 'lassi' in str(r.get('product_name', '')).lower())):
            unit = 'ml'
            
        from_in = 1 if 'en:india' in str(r.get('countries_tags', '')).lower() else 0
            
        return {
            'barcode': bc,
            'name': sanitise(r['product_name']),
            'final_brand': brand,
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
            'dedupe_key': dedupe_key(brand.lower(), str(r['product_name'])),
            'nutriscore': sanitise(r.get('nutriscore_grade', '')),
            'from_india': from_in,
            'countries_count': len(str(r.get('countries_tags', '')).split(',')),
            'raw_tags': str(r.get('categories_tags', ''))
        }

    valid_india = []
    for _, r in df_india.iterrows():
        p = process_row(r, False)
        if p: valid_india.append(p)
        
    cat_brand_products = defaultdict(lambda: defaultdict(list))
    for r in valid_india:
        cat_brand_products[r['cat']][r['final_brand']].append(r)
        
    needs_worldwide = set()
    if ALLOW_WORLDWIDE_FALLBACK:
        for cat in CATEGORY_RULES.keys():
            if len(cat_brand_products[cat]) < 5:
                needs_worldwide.add(cat)
                
    valid_worldwide = []
    if needs_worldwide or manual_prods:
        print(f"\n--- Need worldwide fallback or manual barcodes ---")
        if not os.path.exists(WORLDWIDE_CSV_PATH) or manual_prods:
            print("Extracting worldwide rows...")
            first_chunk = True
            for chunk in pd.read_csv(OFF_CSV_PATH, sep='\t', dtype=str, on_bad_lines='skip', low_memory=False, chunksize=200000, usecols=actual_cols):
                rows_to_keep = []
                for idx, r in chunk.iterrows():
                    bc = str(r.get('code'))
                    if bc in manual_prods:
                        rows_to_keep.append(r)
                        continue
                    if needs_worldwide:
                        cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
                        if cat in needs_worldwide:
                            rows_to_keep.append(r)
                if rows_to_keep:
                    sub = pd.DataFrame(rows_to_keep)
                    sub.to_csv(WORLDWIDE_CSV_PATH, index=False, mode='w' if first_chunk else 'a', header=first_chunk)
                    first_chunk = False
                    
        if os.path.exists(WORLDWIDE_CSV_PATH):
            df_ww = pd.read_csv(WORLDWIDE_CSV_PATH, dtype=str)
            mask = ~df_ww['countries_tags'].str.contains('en:india', na=False, case=False)
            df_ww = df_ww[mask]
            
            for _, r in df_ww.iterrows():
                p = process_row(r, True)
                if p:
                    if p['barcode'] in manual_prods:
                        valid_worldwide.append(p)
                    elif p['cat'] in needs_worldwide:
                        orig_b = str(r.get('brands_tags', '')).split(',')[0].strip().lower()
                        if orig_b in raw_brand_freq:
                            valid_worldwide.append(p)
                            
        for r in valid_worldwide:
            if r['barcode'] in manual_prods or r['cat'] in needs_worldwide:
                cat_brand_products[r['cat']][r['final_brand']].append(r)

    selected_products = []
    raw_brand_counts = defaultdict(set)
    norm_brand_counts = defaultdict(set)
    india_brand_counts = defaultdict(set)
    
    for r in valid_india + valid_worldwide:
        raw_brand_counts[r['cat']].add(r['raw_brand'].lower())
        norm_brand_counts[r['cat']].add(r['final_brand'])
        if r['from_india'] == 1:
            india_brand_counts[r['cat']].add(r['final_brand'])
            
    found_expected = defaultdict(list)
    dropped_expected = defaultdict(list)
    absent_expected = defaultdict(list)
    
    dropped_raw_brands = [x.lower() for x in drop_log]
    for cat, ex_brands in EXPECTED_BRANDS.items():
        for exb in ex_brands:
            exb_lower = exb.lower()
            if any(exb_lower == nb.lower() for nb in norm_brand_counts[cat]):
                found_expected[cat].append(exb)
            else:
                dropped = False
                for d in dropped_raw_brands:
                    if exb_lower in d:
                        dropped_expected[cat].append(f"{exb} (dropped)")
                        dropped = True
                        break
                if not dropped:
                    absent_expected[cat].append(exb)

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
            
            p = brand_pools[b_tag][0]
            is_manual = p['barcode'] in manual_prods
            
            if is_manual or counts_per_brand[b_tag] < 4:
                p = brand_pools[b_tag].pop(0)
                cat_selected.append(p)
                if not is_manual:
                    counts_per_brand[b_tag] += 1
            
            if counts_per_brand[b_tag] >= 4 or len(brand_pools[b_tag]) == 0:
                brand_keys.remove(b_tag)
            else:
                idx += 1
                
        selected_products.extend(cat_selected)
        
    selected_products.sort(key=lambda x: (x['cat'], x['final_brand']))
    
    for i, p in enumerate(selected_products):
        p['product_id'] = f"P{i+1:03d}"
        
    backup_dir = "data/placeholder_backup"
    os.makedirs(backup_dir, exist_ok=True)
    for f in ['products.csv', 'nutrition.csv', 'price_anchors.csv', 'price_history.csv', 'events_truth.csv']:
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
    
    sel_log = [[p['product_id'], p['barcode'], p['cat'], p['final_brand'], p['from_india'], p['from_india'], p['completeness'], p['has_img']] for p in selected_products]
    write_csv("selection_log.csv", ['product_id','barcode','category','brand','from_india','sold_in_india','completeness','has_img'], sel_log)
    
    rep = []
    rep.append("# Data Coverage Report\n")
    
    for cat in CATEGORY_RULES.keys():
        cat_prods = [p for p in selected_products if p['cat'] == cat]
        b_set = set(p['final_brand'] for p in cat_prods)
        completes = sum(1 for p in cat_prods if p['is_complete'])
        images = sum(1 for p in cat_prods if p['has_img'])
        ww_used = "Yes" if any(p['from_india'] == 0 for p in cat_prods) else "No"
        ww_rows = [p['name'] for p in cat_prods if p['from_india'] == 0]
        
        rep.append(f"## {cat.title()}")
        if (len(b_set) < 5 or len(cat_prods) < 12) and not ALLOW_WORLDWIDE_FALLBACK:
            rep.append("**BELOW TARGET**")
        rep.append(f"- Product count: {len(cat_prods)}")
        rep.append(f"- Raw brand count: {len(raw_brand_counts[cat])}")
        rep.append(f"- Normalised brand count: {len(norm_brand_counts[cat])}")
        rep.append(f"- India-only brand count: {len(india_brand_counts[cat])}")
        rep.append(f"- Brands selected: {', '.join(b_set)}")
        rep.append(f"- Complete nutrition: {completes}")
        rep.append(f"- Images: {images}")
        rep.append(f"- Worldwide fallback used: {ww_used}")
        if ww_rows:
            rep.append(f"  - Worldwide rows: {', '.join(ww_rows)}")
        
        rep.append(f"- Expected Brands Found: {', '.join(found_expected[cat]) if found_expected[cat] else 'None'}")
        if dropped_expected[cat]:
            rep.append(f"- Expected Brands Dropped: {', '.join(dropped_expected[cat])}")
        if absent_expected[cat]:
            rep.append(f"- Expected Brands Absent: {', '.join(absent_expected[cat])}")
        rep.append("")
        
    with open("data/coverage_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(rep))
        
    print("\n--- Cleaning Rules Drop Counts ---")
    for k, v in drop_counts.most_common():
        print(f"{k}: {v}")
        
    print("\n--- A2 Review Tables ---")
    for cat in CATEGORY_RULES.keys():
        print(f"\n{cat.upper()}:")
        print(f"{'Brand':<20} | {'Product Name':<40} | {'Tags':<30} | {'From India'}")
        print("-" * 105)
        for p in selected_products:
            if p['cat'] == cat:
                tags = p['raw_tags'].split(',')[:5]
                tags_str = ','.join(tags)
                print(f"{p['final_brand'][:20]:<20} | {p['name'][:40]:<40} | {tags_str[:30]:<30} | {p['from_india']}")

    print("\nProcessing complete!")

if __name__ == "__main__":
    main()
