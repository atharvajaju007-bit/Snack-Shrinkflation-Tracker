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

ALLOW_WORLDWIDE_FALLBACK = False

EXPECTED_COLS = [
    "code", "product_name", "brands", "brands_tags", "categories_tags", "countries_tags",
    "quantity", "product_quantity", "product_quantity_unit", "nutriscore_grade",
    "energy-kj_100g", "energy-kcal_100g", "saturated-fat_100g", "sugars_100g",
    "salt_100g", "sodium_100g", "fiber_100g", "proteins_100g", "completeness",
    "image_front_small_url", "image_front_url", "image_small_url", "image_url"
]

def get_canonical(b):
    return re.sub(r'[^a-z0-9]', '', str(b).lower())

BRAND_CATEGORY_HINTS = {
    "chips": ["Lay's", "Pringles", "Bingo", "Uncle Chipps", "Too Yumm", "Cornitos", "Balaji Wafers", "Kurkure"],
    "namkeen": ["Haldiram's", "Bikaji", "Bikano", "Gopal", "Chheda's"]
}

BRAND_BLOCKLIST_PER_CATEGORY = {
    "dairy": ["Lay's", "Hershey's", "Aashirvaad", "Pintola", "Alpino"] + BRAND_CATEGORY_HINTS["chips"],
    "drinks": ["Hershey's"] + BRAND_CATEGORY_HINTS["chips"],
    "namkeen": BRAND_CATEGORY_HINTS["chips"]
}

CANONICAL_HINTS = {cat: set(get_canonical(b) for b in brands) for cat, brands in BRAND_CATEGORY_HINTS.items()}
CANONICAL_BLOCKS = {cat: set(get_canonical(b) for b in brands) for cat, brands in BRAND_BLOCKLIST_PER_CATEGORY.items()}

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
        "tag": ["en:chocolates", "en:cocoa-and-its-products", "en:chocolate-bars", "en:confectioneries"],
        "kw": ["chocolate", "cocoa"],
        "exclude_kw": ["biscuit"]
    },
    "dairy": {
        "tag": ["en:dairies", "en:yogurts", "en:cheeses", "en:milks", "en:butters", "en:paneer", "en:lassi"],
        "kw": ["yogurt", "curd", "lassi", "paneer", "cheese", "butter", "milk drink"],
        "exclude_kw": ["chips", "chocolate", "bakery", "ghee"]
    },
    "namkeen": {
        "tag": ["en:namkeen", "en:bhujias", "en:indian-snacks", "en:salty-snacks"],
        "kw": ["bhujia", "sev", "chivda", "chakli", "murukku", "namkeen"],
        "exclude_kw": ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus", "beverage", "drink"]
    },
    "chips": {
        "tag": ["en:chips-and-crisps", "en:potato-crisps", "en:tortilla-chips", "en:crisps", "wafers", "en:chips-and-fries"],
        "kw": ["chips"]
    },
    "drinks": {
        "tag": ["en:beverages", "en:sodas", "en:fruit-juices", "en:carbonated-drinks", "en:iced-teas", "en:ready-to-drink", "en:waters"],
        "kw": ["soft drink", "juice", "energy drink", "iced tea"],
        "exclude_kw": ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate"]
    },
    "other": {
        "tag": ["en:biscuits", "en:noodles", "en:breakfast-cereals", "en:biscuits-and-cakes"],
        "kw": ["biscuit", "instant noodle", "breakfast cereal", "peanut butter"]
    }
}

BRAND_ALIASES = {
    "thumsup": "Thums Up", "thumpsup": "Thums Up",
    "cocacola": "Coca-Cola", "cocacolacompany": "Coca-Cola", 
    "balajiwafer": "Balaji", "balajiwafers": "Balaji", "balajinamkeen": "Balaji", "balaji": "Balaji",
    "britannia": "Britannia", "britannnia": "Britannia", "britanniadigestive": "Britannia",
    "aquafinaissoldbypepsico": "Aquafina",
    "hersheys": "Hershey's",
    "kelloggs": "Kellogg's",
    "lays": "Lay's",
    "haldirams": "Haldiram's",
    "tooyumm": "Too Yumm", "tooyum": "Too Yumm",
    "yogabar": "Yoga Bar",
    "thewholetruth": "The Whole Truth",
    "optimumnutrition": "Optimum Nutrition", "on": "Optimum Nutrition"
}

CORPORATE_BRANDS_CANONICAL = set(get_canonical(c) for c in ['mondelez international', 'mondelez', 'unilever', 'nestle', 'nestlé', 'mars international', 'pepsico', 'mars', 'kellanova'])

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

HINT_BRANDS = ["Cadbury", "Nestle", "Mars", "Hershey's", "Ferrero", "Lindt", "Amul", "Vadilal", "Havmor", 
               "Mother Dairy", "Baskin-Robbins", "Cream Bell", "Kwality Wall's", "MuscleBlaze", "AS-IT-IS", 
               "Myprotein", "Avvatar", "Dymatize", "RiteBite", "Fast&Up", "Yoga Bar", "The Whole Truth", 
               "Lay's", "Kurkure", "Bingo", "Uncle Chipps", "Haldiram's", "Balaji", "Bikaji", "Bikano", 
               "Pringles", "Cornitos", "Epigamia", "Milky Mist", "Britannia"]

def get_actual_cols():
    with open(OFF_CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader)
    return [c for c in EXPECTED_COLS if c in header]

def map_category(name, tags, brand_canonical):
    name = str(name).lower() if pd.notna(name) else ""
    tags = str(tags).lower() if pd.notna(tags) else ""
    tags_list = [t.strip() for t in tags.split(',')]
    
    is_snack_tag = any(t in tags_list for t in CATEGORY_RULES["chips"]["tag"] + CATEGORY_RULES["namkeen"]["tag"] + ["en:snacks", "en:salty-snacks", "en:appetizers"])
    
    if is_snack_tag:
        if brand_canonical in CANONICAL_HINTS["chips"]:
            return "chips"
        if brand_canonical in CANONICAL_HINTS["namkeen"]:
            if not any(t in tags_list for t in CATEGORY_RULES["chips"]["tag"]):
                return "namkeen"
    
    if any(t in tags_list for t in CATEGORY_RULES["chips"]["tag"]):
        return "chips"
        
    if "en:namkeen" in tags_list or "en:bhujias" in tags_list or ("en:indian-snacks" in tags_list and any(t in tags_list for t in ["en:snacks", "en:salty-snacks", "en:appetizers"])):
        return "namkeen"

    for cat, rules in CATEGORY_RULES.items():
        if cat in ["chips", "namkeen"]: continue
        if any(t in tags_list for t in rules["tag"]):
            if cat == "dairy":
                if any(t in tags_list for t in ["en:snacks", "en:salty-snacks", "en:appetizers", "en:chips-and-crisps", "en:potato-crisps", "en:tortilla-chips", "en:crisps", "en:chocolates", "en:cocoa-and-its-products", "en:spreads", "en:peanut-butters", "en:flours", "en:atta", "en:beverages", "en:confectioneries", "en:biscuits"]):
                    continue
            if cat == "drinks":
                if any(t in tags_list for t in ["en:teas", "en:tea-bags", "en:coffees", "en:herbal-teas", "en:syrups", "en:chocolate-syrups", "en:powders"]):
                    if not any(t in tags_list for t in ["en:iced-teas", "en:ready-to-drink", "en:beverage-ready-to-drink"]):
                        continue
            if cat == "chocolate":
                if not any(t in tags_list for t in ["en:chocolates", "en:cocoa-and-its-products", "en:chocolate-bars"]):
                    if "en:confectioneries" in tags_list and not ("chocolate" in name or "cocoa" in name):
                        continue
            if cat == "ice cream":
                if not any(t in tags_list for t in ["en:ice-creams", "en:frozen-desserts"]):
                    if "en:desserts" in tags_list and not any(t in tags_list for t in ["en:frozen", "en:frozen-foods"]):
                        continue
            return cat
            
    for cat, rules in CATEGORY_RULES.items():
        if any(ex in name for ex in rules.get("exclude_kw", [])):
            continue
        if cat == "namkeen":
            if re.search(r"\b(bhujia|sev|chivda|chakli|murukku|namkeen)\b", name):
                if not any(ex in name for ex in ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus"]):
                    return cat
            continue
        if cat == "drinks":
            if any(ex in name for ex in ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate", "chocolate syrup"]):
                if not any(t in tags_list for t in ["en:ready-to-drink", "en:beverage-ready-to-drink"]):
                    continue
        if cat == "dairy":
            if any(ex in name for ex in ["chip", "chocolate", "bakery", "ghee"]):
                continue
            if "peanut butter" in name: continue
        if cat == "other":
            if "peanut butter" in name: return cat
            
        for kw in rules["kw"]:
            if kw in name:
                if cat == "dairy" and kw == "butter" and "peanut butter" in name: continue
                return cat

    return "unmapped"

def normalize_brand(b_str, brands_tags_str, name):
    if pd.isna(b_str): b_str = ""
    brands = [b.strip() for b in str(b_str).split(",")]
    if not brands or not brands[0]: return None
    b0 = brands[0]
    
    b0 = re.sub(r"\s+is\s+sold\s+by\s+.*$", "", b0, flags=re.I)
    b0 = re.sub(r"\s+by\s+.*$", "", b0, flags=re.I)
    
    b0 = b0.replace("-", " ")
    b0 = re.sub(r"\b([A-Za-z]+)\s+S\b", r"\1's", b0, flags=re.I)
    
    b_can = get_canonical(b0)
    if b_can in BRAND_ALIASES:
        b0 = BRAND_ALIASES[b_can]
    else:
        if b0.lower() == b0: b0 = b0.title()

    b_can_lower = get_canonical(b0)
    if b_can_lower in CORPORATE_BRANDS_CANONICAL:
        b0 = None
        tags = str(brands_tags_str).split(",") if pd.notna(brands_tags_str) else []
        for t in tags:
            t_clean = t.replace("en:", "").replace("-", " ").strip()
            t_can = get_canonical(t_clean)
            if t_can and t_can not in CORPORATE_BRANDS_CANONICAL:
                b0 = t_clean.title()
                break
        if not b0:
            known = ["cadbury", "kitkat", "kwality wall", "snickers", "lay's", "lays", "maggi", "milky bar", "pringles"]
            n = str(name).lower()
            for kb in known:
                if kb in n:
                    if kb == "kwality wall": kb = "Kwality Wall's"
                    if kb == "lay's" or kb == "lays": kb = "Lay's"
                    b0 = kb.title()
                    break

    if not b0: return None
    
    b_can2 = get_canonical(b0)
    if b_can2 in BRAND_ALIASES:
        return BRAND_ALIASES[b_can2]
    return b0

def looks_like_junk(b):
    if len(b) < 3: return True
    if not re.search(r"[aeiouyAEIOUY]", b): return True
    if len(b.split()) == 1 and re.search(r"\d", b) and not re.search(r"[A-Za-z]", b): return True
    return False

def to_float(val):
    try: return float(val)
    except: return None

def parse_pack_size(qty_str, prod_qty):
    if pd.notna(prod_qty) and str(prod_qty).strip() != "":
        val = to_float(prod_qty)
        if val is not None: return val, "g"
    if pd.notna(qty_str):
        qs = str(qty_str).lower().strip()
        m = re.search(r"([0-9\.]+)\s*(g|ml|kg|l)\b", qs)
        if m:
            val = to_float(m.group(1))
            if val is not None:
                unit = m.group(2)
                if unit == "kg": val *= 1000; unit = "g"
                if unit == "l": val *= 1000; unit = "ml"
                return val, unit
    return None, None

def sanitise(s):
    if pd.isna(s): return ""
    s = str(s).replace(",", "").replace('"', "").replace("'", "").replace("\t", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()

def dedupe_key(brand_tag, name):
    name = str(name).lower()
    name = re.sub(r"\d+", "", name)
    name = re.sub(r"\b(g|ml|kg|l|pack)\b", "", name)
    return f"{brand_tag}_{re.sub(r'\s+', ' ', name).strip()}"

def main():
    actual_cols = get_actual_cols()
    
    overrides = {}
    if os.path.exists(MANUAL_OVER_PATH):
        with open(MANUAL_OVER_PATH, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f): overrides[r["barcode"]] = r["action"]
                
    manual_prods = {}
    if os.path.exists(MANUAL_PRODS_PATH):
        with open(MANUAL_PRODS_PATH, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f): manual_prods[r["barcode"]] = r["category"]
                
    df_india = pd.read_csv(INDIA_CSV_PATH, dtype=str)
    
    drop_counts = Counter()
    drop_log = []
    brand_stats_drops = {get_canonical(b): Counter() for b in HINT_BRANDS}
    ice_cream_oor_reasons = Counter()
    unmapped_cat_tags = {b: Counter() for b in ["Cadbury", "Nestle", "Haldiram's", "Britannia", "Amul", "Kwality Wall's", "Mother Dairy", "Bikano"]}
    
    doubtful_rows = []

    def process_row(r, is_worldwide):
        bc = str(r.get("code"))
        
        brand = normalize_brand(r.get("brands", ""), r.get("brands_tags", ""), r.get("product_name", ""))
        b_can = get_canonical(brand) if brand else ""
        
        cat = map_category(r.get("product_name", ""), r.get("categories_tags", ""), b_can)
        
        if bc in overrides:
            action = overrides[bc]
            if action == "drop": return None
            elif action.startswith("recategorize:"): cat = action.split(":", 1)[1]
            elif action.startswith("brand:"): 
                brand = action.split(":", 1)[1]
                b_can = get_canonical(brand) if brand else ""
            
        if bc in manual_prods:
            cat = manual_prods[bc]
            
        if cat == "unmapped" and bc not in manual_prods:
            drop_counts["unmapped_cat"] += 1
            if not is_worldwide and brand:
                for target_b in unmapped_cat_tags.keys():
                    if b_can == get_canonical(target_b):
                        for tag in str(r.get("categories_tags", "")).split(","):
                            tag = tag.strip().lower()
                            if tag: unmapped_cat_tags[target_b][tag] += 1
            return None
            
        if pd.isna(r.get("product_name")) or str(r["product_name"]).strip() == "":
            drop_counts["no_name"] += 1; return None
        if not brand:
            drop_counts["unresolved_corporate"] += 1; return None
        if looks_like_junk(brand):
            drop_counts["junk_brand"] += 1; return None
            
        pack_size, unit = parse_pack_size(r.get("quantity"), r.get("product_quantity"))
        if pack_size is None:
            drop_counts["no_pack_size"] += 1; return None
        if cat == "protein powder":
            if not (5 <= pack_size <= 5000):
                drop_counts["bad_pack_size"] += 1; return None
        else:
            if not (5 <= pack_size <= 2000):
                drop_counts["bad_pack_size"] += 1; return None
                
        if b_can in CANONICAL_BLOCKS.get(cat, set()):
            drop_counts["brand_blocklist"] += 1; return None

        energy_kj = to_float(r.get("energy-kj_100g"))
        if energy_kj is None:
            kcal = to_float(r.get("energy-kcal_100g"))
            if kcal is not None: energy_kj = kcal * 4.184
                
        sat_fat = to_float(r.get("saturated-fat_100g"))
        sugars = to_float(r.get("sugars_100g"))
        fiber = to_float(r.get("fiber_100g"))
        protein = to_float(r.get("proteins_100g"))
        salt = to_float(r.get("salt_100g"))
        if salt is None:
            sodium = to_float(r.get("sodium_100g"))
            if sodium is not None: salt = sodium * 2.5
                
        missing_val = False
        if energy_kj is None or sat_fat is None or sugars is None or fiber is None or protein is None or salt is None:
            missing_val = True

        out_of_range = False
        reasons = []
        if energy_kj is not None and not (0 <= energy_kj <= 4000): 
            out_of_range = True; reasons.append("energy_out_of_bounds")
        for n_name, n in [("sat_fat", sat_fat), ("sugars", sugars), ("fiber", fiber), ("protein", protein), ("salt", salt)]:
            if n is not None and not (0 <= n <= 100): 
                out_of_range = True; reasons.append(f"{n_name}_out_of_bounds")
            
        if not out_of_range and not missing_val:
            if sat_fat + sugars + fiber + protein > 100: 
                out_of_range = True; reasons.append("macros_gt_100")
                
        if out_of_range:
            drop_counts["out_of_range"] += 1
            if b_can in [get_canonical(x) for x in ["Kwality Wall's", "Amul", "Havmor"]]:
                for rr in reasons: ice_cream_oor_reasons[rr] += 1
            if b_can in brand_stats_drops:
                brand_stats_drops[b_can]["out_of_range"] += 1
            return None
            
        if missing_val:
            drop_counts["missing_values"] += 1
            if b_can in brand_stats_drops:
                brand_stats_drops[b_can]["missing_values"] += 1
            is_complete = 0
        else:
            is_complete = 1
        
        has_img = 1 if any(pd.notna(r.get(c)) and str(r.get(c)).strip() != "" for c in ["image_front_small_url", "image_front_url", "image_small_url", "image_url"]) else 0
        comp_val = to_float(r.get("completeness")) or 0
        
        if unit is None: unit = "g"
        if cat == "drinks" or (cat == "dairy" and ("milk" in str(r.get("product_name", "")).lower() or "lassi" in str(r.get("product_name", "")).lower())):
            unit = "ml"
            
        from_in = 1 if "en:india" in str(r.get("countries_tags", "")).lower() else 0
            
        if not is_complete and not has_img and not from_in:
            doubtful_rows.append(f"{sanitise(r.get('product_name', ''))} | {brand} | {cat} | low_quality_ww")
            
        return {
            "barcode": bc, "name": sanitise(r["product_name"]), "final_brand": brand,
            "cat": cat, "pack_size": pack_size, "unit": unit,
            "energy_kj": energy_kj, "sat_fat": sat_fat, "sugars": sugars,
            "salt": salt, "fiber": fiber, "protein": protein,
            "is_complete": is_complete, "has_img": has_img, "completeness": comp_val,
            "dedupe_key": dedupe_key(b_can, str(r["product_name"])),
            "nutriscore": sanitise(r.get("nutriscore_grade", "")),
            "from_india": from_in, "countries_count": len(str(r.get("countries_tags", "")).split(",")),
            "raw_tags": str(r.get("categories_tags", ""))
        }

    valid_india = []
    for _, r in df_india.iterrows():
        p = process_row(r, False)
        if p: valid_india.append(p)
        
    cat_brand_products = defaultdict(lambda: defaultdict(list))
    india_brands_all = set()
    for r in valid_india:
        cat_brand_products[r["cat"]][r["final_brand"]].append(r)
        india_brands_all.add(get_canonical(r["final_brand"]))
        
    needs_worldwide = set()
    if ALLOW_WORLDWIDE_FALLBACK:
        for cat in CATEGORY_RULES.keys():
            if len(cat_brand_products[cat]) < 5:
                needs_worldwide.add(cat)
                
    valid_worldwide = []
    if needs_worldwide or manual_prods:
        if os.path.exists(WORLDWIDE_CSV_PATH):
            df_ww = pd.read_csv(WORLDWIDE_CSV_PATH, dtype=str)
            mask = ~df_ww["countries_tags"].str.contains("en:india", na=False, case=False)
            df_ww = df_ww[mask]
            
            for _, r in df_ww.iterrows():
                p = process_row(r, True)
                if p:
                    if p["barcode"] in manual_prods:
                        valid_worldwide.append(p)
                    elif p["cat"] in needs_worldwide:
                        b_can = get_canonical(p["final_brand"])
                        if b_can in india_brands_all:
                            valid_worldwide.append(p)
                            
        for r in valid_worldwide:
            if r["barcode"] in manual_prods or r["cat"] in needs_worldwide:
                cat_brand_products[r["cat"]][r["final_brand"]].append(r)

    selected_products = []
    norm_brand_counts = defaultdict(set)
    india_brand_counts = defaultdict(set)
    
    for r in valid_india + valid_worldwide:
        norm_brand_counts[r["cat"]].add(r["final_brand"])
        if r["from_india"] == 1:
            india_brand_counts[r["cat"]].add(r["final_brand"])
            
    found_expected = defaultdict(list)
    absent_expected = defaultdict(list)
    
    for cat, ex_brands in EXPECTED_BRANDS.items():
        for exb in ex_brands:
            exb_can = get_canonical(exb)
            if any(exb_can == get_canonical(nb) for nb in norm_brand_counts[cat]):
                found_expected[cat].append(exb)
            else:
                absent_expected[cat].append(exb)

    for cat in CATEGORY_RULES.keys():
        b_dict = cat_brand_products[cat]
        brand_pools = {}
        for b_tag, prods in b_dict.items():
            deduped = {}
            for p in prods:
                key = p["dedupe_key"]
                if key not in deduped:
                    deduped[key] = p
                else:
                    old = deduped[key]
                    if p["is_complete"] > old["is_complete"]: deduped[key] = p
                    elif p["is_complete"] == old["is_complete"] and p["has_img"] > old["has_img"]: deduped[key] = p
                    elif p["is_complete"] == old["is_complete"] and p["has_img"] == old["has_img"] and p["completeness"] > old["completeness"]: deduped[key] = p
            
            sorted_prods = list(deduped.values())
            sorted_prods.sort(key=lambda x: (x["is_complete"], x["has_img"], x["from_india"], x["countries_count"], x["completeness"]), reverse=True)
            if sorted_prods: brand_pools[b_tag] = sorted_prods
                
        cat_selected = []
        brand_keys = list(brand_pools.keys())
        brand_keys.sort(key=lambda b: (any(p["from_india"]==1 for p in brand_pools[b]), sum(p["countries_count"] for p in brand_pools[b])/len(brand_pools[b])), reverse=True)
        
        counts_per_brand = defaultdict(int)
        idx = 0
        while len(cat_selected) < 20 and len(brand_keys) > 0:
            b_tag = brand_keys[idx % len(brand_keys)]
            p = brand_pools[b_tag][0]
            is_manual = p["barcode"] in manual_prods
            
            if is_manual or counts_per_brand[b_tag] < 4:
                cat_selected.append(brand_pools[b_tag].pop(0))
                if not is_manual: counts_per_brand[b_tag] += 1
            
            if counts_per_brand[b_tag] >= 4 or len(brand_pools[b_tag]) == 0:
                brand_keys.remove(b_tag)
            else:
                idx += 1
                
        selected_products.extend(cat_selected)
        
    selected_products.sort(key=lambda x: (x["cat"], x["final_brand"]))
    
    registry = {}
    max_id = 0
    if os.path.exists("data/id_registry.csv"):
        with open("data/id_registry.csv", "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                registry[r["barcode"]] = r["product_id"]
                try:
                    num = int(r["product_id"].replace("P", ""))
                    if num > max_id: max_id = num
                except:
                    pass
                    
    selected_barcodes = set()
    for p in selected_products:
        bc = p["barcode"]
        selected_barcodes.add(bc)
        if bc in registry:
            p["product_id"] = registry[bc]
        else:
            max_id += 1
            pid = f"P{max_id:03d}"
            registry[bc] = pid
            p["product_id"] = pid
            
    with open("data/id_registry.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["barcode", "product_id", "active"])
        for bc, pid in registry.items():
            active = 1 if bc in selected_barcodes else 0
            w.writerow([bc, pid, active])
        
    backup_dir = "data/placeholder_backup"
    os.makedirs(backup_dir, exist_ok=True)
    for f in ["products.csv", "nutrition.csv", "price_anchors.csv", "price_history.csv", "events_truth.csv"]:
        src = os.path.join("data", f)
        if os.path.exists(src): shutil.copy2(src, os.path.join(backup_dir, f))
            
    valid_from = (datetime.date.today().replace(day=1) - datetime.timedelta(days=330)).replace(day=1).strftime("%Y-%m-%d")
    
    def write_csv(filename, header, rows):
        tmp = f"data/{filename}.tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        os.replace(tmp, f"data/{filename}")
        
    prods = [[p["product_id"], p["name"], p["final_brand"], p["cat"], p["barcode"]] for p in selected_products]
    write_csv("products.csv", ["product_id", "name", "brand", "category", "barcode"], prods)
    
    nuts = []
    for p in selected_products:
        row = [
            p["product_id"], valid_from, 
            "" if p["energy_kj"] is None else round(p["energy_kj"], 2),
            "" if p["sat_fat"] is None else round(p["sat_fat"], 2),
            "" if p["sugars"] is None else round(p["sugars"], 2),
            "" if p["salt"] is None else round(p["salt"], 2),
            "" if p["fiber"] is None else round(p["fiber"], 2),
            "" if p["protein"] is None else round(p["protein"], 2),
            p["is_complete"]
        ]
        nuts.append(row)
    write_csv("nutrition.csv", ["product_id","valid_from","energy_kj","sat_fat_g","sugars_g","salt_g","fibre_g","protein_g","is_complete"], nuts)
    
    anchors = [[p["barcode"], p["product_id"], "", "", p["pack_size"], ""] for p in selected_products]
    write_csv("price_anchors.csv", ["barcode","product_id","date","price_inr","pack_size_g","source"], anchors)
    
    ns = [[p["product_id"], p["nutriscore"]] for p in selected_products]
    write_csv("off_nutriscore.csv", ["product_id","grade"], ns)
    
    units = [[p["product_id"], p["unit"]] for p in selected_products]
    write_csv("units.csv", ["product_id","unit"], units)
    
    rep = ["# Data Coverage Report\n"]
    for cat in CATEGORY_RULES.keys():
        cat_prods = [p for p in selected_products if p["cat"] == cat]
        b_set = set(p["final_brand"] for p in cat_prods)
        completes = sum(1 for p in cat_prods if p["is_complete"])
        ww_used = "Yes" if any(p["from_india"] == 0 for p in cat_prods) else "No"
        
        rep.append(f"## {cat.title()}")
        rep.append(f"- Product count: {len(cat_prods)}")
        rep.append(f"- Normalised brand count: {len(norm_brand_counts[cat])}")
        rep.append(f"- India-only brand count: {len(india_brand_counts[cat])}")
        rep.append(f"- Brands selected: {', '.join(b_set)}")
        rep.append(f"- Complete nutrition: {completes}")
        rep.append(f"- Expected Brands Found: {', '.join(found_expected[cat]) if found_expected[cat] else 'None'}")
        if absent_expected[cat]: rep.append(f"- Expected Brands Absent: {', '.join(absent_expected[cat])}")
        rep.append("")
        
    with open("data/coverage_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(rep))
        
    print("\n--- Unmapped Tags for Target Brands ---")
    for tb, counts in unmapped_cat_tags.items():
        if counts:
            print(f"{tb}: {', '.join(x[0] for x in counts.most_common(15))}")
            
    print("\n--- Bad Nutrient Reasons ---")
    for b_can, stats in brand_stats_drops.items():
        if stats["out_of_range"] > 0 or stats["missing_values"] > 0:
            print(f"{b_can}: out_of_range={stats['out_of_range']}, missing={stats['missing_values']}")
    print(f"Ice cream OOR reasons: {ice_cream_oor_reasons.most_common(5)}")
        
    with open("data/known_issues.md", "w", encoding="utf-8") as f:
        f.write("# Known Issues\n\nDoubtful rows (low quality, might need manual override):\n")
        f.write("\n".join(doubtful_rows))

    print("\n--- A2 Review Tables ---")
    for cat in CATEGORY_RULES.keys():
        print(f"\n{cat.upper()}:")
        print(f"{'Brand':<20} | {'Product Name':<40} | {'Tags':<30} | {'From India'}")
        print("-" * 105)
        for p in selected_products:
            if p["cat"] == cat:
                print(f"{p['final_brand'][:20]:<20} | {p['name'][:40]:<40} | {p['raw_tags'][:30]:<30} | {p['from_india']}")
                
    # PASS CRITERIA EVAL
    print("\n--- Pass Criteria ---")
    chips_ok = len([p for p in selected_products if p["cat"] == "chips"]) >= 8 and set(get_canonical(x) for x in ["Lay's", "Bingo", "Kurkure"]).issubset(set(get_canonical(p["final_brand"]) for p in selected_products if p["cat"] == "chips"))
    print(f"chips >= 8 products incl. Lay's, Bingo, Kurkure: {'PASS' if chips_ok else 'FAIL'}")
    choc_ok = get_canonical("Cadbury") in set(get_canonical(p["final_brand"]) for p in selected_products if p["cat"] == "chocolate")
    print(f"chocolate includes Cadbury: {'PASS' if choc_ok else 'FAIL'}")
    
    dairy_drinks_brands = set(get_canonical(p["final_brand"]) for p in selected_products if p["cat"] in ["dairy", "drinks"])
    snack_brands = set(get_canonical(x) for x in ["Lay's", "Kurkure", "Bingo", "Uncle Chipps", "Haldiram's", "Balaji", "Pringles", "Too Yumm", "Cornitos", "Bikaji", "Bikano", "Parle", "Mirch Masala", "Chheda's", "Gopal"])
    no_snack_in_dd = len(dairy_drinks_brands.intersection(snack_brands)) == 0
    print(f"no snack brand in dairy or drinks: {'PASS' if no_snack_in_dd else 'FAIL'}")
    
    no_empty = all(len([p for p in selected_products if p["cat"] == cat]) > 0 for cat in CATEGORY_RULES.keys())
    print(f"no empty category: {'PASS' if no_empty else 'FAIL'}")
    
    if len(manual_prods) > 0 or len(overrides) > 0:
        print(f"\nManual processing: {len(manual_prods)} products added, {len(overrides)} overrides applied.")

if __name__ == "__main__":
    main()
