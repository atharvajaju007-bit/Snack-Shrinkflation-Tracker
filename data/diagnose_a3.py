import os
import pandas as pd
from collections import Counter, defaultdict
import csv
import re
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

OFF_CSV_PATH = r"C:\Users\VINOD\OneDrive\Desktop\en.openfoodfacts.org.products.csv\en.openfoodfacts.org.products.csv"
INDIA_CSV_PATH = os.path.join("data/raw", "india_subset.csv")
PRODUCTS_CSV = "data/products.csv"

def get_canonical(brand_str):
    if pd.isna(brand_str): return ""
    b = str(brand_str).split(',')[0]
    return re.sub(r'[^a-z0-9]', '', b.lower())

HINT_BRANDS = ["Cadbury", "Nestle", "Mars", "Hershey's", "Ferrero", "Lindt", "Amul", "Vadilal", "Havmor", 
               "Mother Dairy", "Baskin-Robbins", "Cream Bell", "Kwality Wall's", "MuscleBlaze", "AS-IT-IS", 
               "Myprotein", "Avvatar", "Dymatize", "RiteBite", "Fast&Up", "Yoga Bar", "The Whole Truth", 
               "Lay's", "Kurkure", "Bingo", "Uncle Chipps", "Haldiram's", "Balaji", "Bikaji", "Bikano", 
               "Pringles", "Cornitos", "Epigamia", "Milky Mist", "Britannia"]

HINT_CANONICAL = {get_canonical(b): b for b in HINT_BRANDS}

def main():
    print("========================================")
    print("STEP 1: DIAGNOSE FIRST")
    print("========================================")
    
    print("\n--- 1a. India filter ---")
    exact_count = 0
    substring_count = 0
    try:
        df_india = pd.read_csv(INDIA_CSV_PATH, dtype=str)
        for _, row in df_india.iterrows():
            tags_str = str(row.get('countries_tags', '')).lower()
            if 'en:india' in tags_str:
                substring_count += 1
            
            tags = [t.strip() for t in tags_str.split(',')]
            if 'en:india' in tags:
                exact_count += 1
                
        print(f"Rows in india_subset.csv: {len(df_india)}")
        print(f"Substring match count (as used by script): {substring_count}")
        print(f"Exact match count ('en:india' as full tag): {exact_count}")
        print(f"Difference: {substring_count - exact_count} rows.")
        print("The script used: substring match.")
    except Exception as e:
        print(f"Error reading india subset: {e}")

    print("\n--- 1b. Expected-brand audit against the FULL file ---")
    brand_stats = {b: {'total': 0, 'india': 0, 'cats': Counter(), 'drops': Counter()} for b in HINT_BRANDS}
    
    EXPECTED_COLS = ["code", "product_name", "brands", "brands_tags", "categories_tags", "countries_tags",
    "quantity", "product_quantity", "product_quantity_unit", "nutriscore_grade",
    "energy-kj_100g", "energy-kcal_100g", "saturated-fat_100g", "sugars_100g",
    "salt_100g", "sodium_100g", "fiber_100g", "proteins_100g", "completeness"]

    with open(OFF_CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
    actual_cols = [c for c in EXPECTED_COLS if c in header]

    # We will simulate the CURRENT logic for map_category and parse rules to get drop reasons
    CATEGORY_RULES = {
        "protein powder": {"tag": ["en:protein-powders"], "kw": ["protein powder", "whey", "isolate", "mass gainer"]},
        "protein bars": {"tag": ["en:protein-bars", "en:energy-bars"], "kw": ["protein bar"]},
        "ice cream": {"tag": ["en:ice-creams", "en:frozen-desserts"], "kw": ["ice cream"], "exclude_kw": ["plant-based powder", "protein powder"]},
        "chocolate": {"tag": ["en:chocolates"], "kw": [], "exclude_kw": ["biscuit"]},
        "dairy": {"tag": ["en:dairies", "en:yogurts", "en:cheeses", "en:milks", "en:butters", "en:paneer", "en:lassi"], "kw": ["yogurt", "curd", "lassi", "paneer", "cheese", "butter", "milk drink"], "exclude_kw": ["chips", "chocolate", "bakery", "ghee"]},
        "namkeen": {"tag": ["en:namkeen", "en:indian-snacks", "en:salty-snacks", "en:bhujias"], "kw": ["bhujia", "sev", "chivda", "chakli", "murukku", "namkeen"], "exclude_kw": ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus", "beverage", "drink"]},
        "chips": {"tag": ["en:potato-crisps", "en:crisps", "en:chips-and-fries"], "kw": ["chips"]},
        "drinks": {"tag": ["en:beverages", "en:sodas", "en:fruit-juices", "en:carbonated-drinks", "en:iced-teas", "en:ready-to-drink", "en:waters"], "kw": ["soft drink", "juice", "energy drink", "iced tea"], "exclude_kw": ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate"]},
        "other": {"tag": ["en:biscuits", "en:noodles", "en:breakfast-cereals"], "kw": ["biscuit", "instant noodle", "breakfast cereal", "peanut butter"]}
    }

    def map_category(name, tags):
        name = str(name).lower() if pd.notna(name) else ""
        tags = str(tags).lower() if pd.notna(tags) else ""
        for cat, rules in CATEGORY_RULES.items():
            if any(t in tags for t in rules["tag"]):
                if cat == "dairy": pass
                if cat == "drinks":
                    if any(t in tags for t in ["en:teas", "en:tea-bags", "en:coffees", "en:herbal-teas"]) and not any(t in tags for t in ["en:iced-teas", "en:ready-to-drink", "en:beverage-ready-to-drink"]): continue
                    if ("syrup" in name or "powder" in name or "concentrate" in name) and not any(t in tags for t in ["en:ready-to-drink", "en:beverage-ready-to-drink"]): continue
                if cat == "namkeen":
                    if any(ex in tags for ex in ["en:jams", "en:jellies", "en:spreads", "en:breads", "en:soups", "en:dips", "en:hummus", "en:beverages"]): continue
                    if any(ex in name for ex in ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus"]): continue
                return cat
        for cat, rules in CATEGORY_RULES.items():
            if any(ex in name for ex in rules.get("exclude_kw", [])): continue
            if cat == "namkeen":
                if re.search(r'\b(bhujia|sev|chivda|chakli|murukku|namkeen)\b', name) and not any(ex in name for ex in ["jam", "jelly", "spread", "bread", "soup", "dip", "hummus"]): return cat
                continue
            if cat == "drinks":
                if any(ex in name for ex in ["tea leaves", "tea bag", "coffee bean", "coffee powder", "syrup", "drink powder", "concentrate"]): continue
            if cat == "dairy":
                if any(ex in name for ex in ["chip", "chocolate", "bakery", "ghee"]): continue
            if any(kw in name for kw in rules["kw"]): return cat
        return "unmapped"
        
    def to_float(val):
        try: return float(val)
        except: return None

    def parse_pack_size(qty_str, prod_qty):
        if pd.notna(prod_qty) and str(prod_qty).strip() != "":
            val = to_float(prod_qty)
            if val is not None: return val, 'g'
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

    def get_drop_reason(r, cat):
        if pd.isna(r.get('product_name')) or str(r['product_name']).strip() == "": return "no_name"
        if pd.isna(r.get('brands_tags')) or str(r['brands_tags']).strip() == "": return "no_brand"
        
        # We simulate dropping due to country first to match logic of valid_india vs valid_ww
        c_tags = str(r.get('countries_tags', '')).lower()
        if 'en:india' not in c_tags:
            return "not_india"

        if cat == "unmapped": return "unmapped_cat"
        
        pack_size, unit = parse_pack_size(r.get('quantity'), r.get('product_quantity'))
        if pack_size is None: return "no_pack_size"
        if cat == "protein powder":
            if not (5 <= pack_size <= 5000): return "bad_pack_size"
        else:
            if not (5 <= pack_size <= 2000): return "bad_pack_size"
            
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
        
        bad_nutrient = False
        if energy_kj is not None and not (0 <= energy_kj <= 4000): bad_nutrient = True
        for n in [sat_fat, sugars, fiber, protein, salt]:
            if n is not None and not (0 <= n <= 100): bad_nutrient = True
        if not bad_nutrient and sat_fat is not None and sugars is not None and fiber is not None and protein is not None:
            if sat_fat + sugars + fiber + protein > 100: bad_nutrient = True
        if bad_nutrient: return "bad_nutrient"
        
        return "selected (in india)"

    print("Streaming full OFF CSV... this may take a few minutes.")
    try:
        chunk_iter = pd.read_csv(OFF_CSV_PATH, sep='\t', dtype=str, on_bad_lines='skip', low_memory=False, chunksize=250000, usecols=actual_cols)
        for chunk in chunk_iter:
            for _, r in chunk.iterrows():
                b_str = r.get('brands_tags', '')
                if pd.isna(b_str):
                    b_str = r.get('brands', '')
                if pd.isna(b_str):
                    continue
                # Split and get canonical for each brand tag
                found_hints = set()
                for b in str(b_str).split(','):
                    can = get_canonical(b)
                    if can in HINT_CANONICAL:
                        found_hints.add(HINT_CANONICAL[can])
                
                if not found_hints:
                    continue
                    
                c_tags = str(r.get('countries_tags', '')).lower()
                is_india = 'en:india' in [x.strip() for x in c_tags.split(',')]
                c_list = [x.strip() for x in str(r.get('categories_tags', '')).split(',') if x.strip()]
                
                cat = map_category(r.get('product_name', ''), r.get('categories_tags', ''))
                reason = get_drop_reason(r, cat)
                
                for hb in found_hints:
                    brand_stats[hb]['total'] += 1
                    if is_india:
                        brand_stats[hb]['india'] += 1
                    for ct in c_list:
                        brand_stats[hb]['cats'][ct] += 1
                    brand_stats[hb]['drops'][reason] += 1
    except Exception as e:
        print(f"Error streaming full CSV: {e}")

    print("\nExpected Brands Table:")
    print(f"{'Brand':<18} | {'Total':<6} | {'India':<6} | {'Top 5 Tags':<50} | Drop Reasons")
    print("-" * 120)
    for b in HINT_BRANDS:
        st = brand_stats[b]
        if st['total'] == 0:
            print(f"{b:<18} | {0:<6} | {0:<6} | {'':<50} | ")
            continue
        top_cats = [x[0] for x in st['cats'].most_common(5)]
        top_cats_str = ", ".join(top_cats)
        drops_str = ", ".join(f"{k}:{v}" for k, v in st['drops'].most_common())
        print(f"{b:<18} | {st['total']:<6} | {st['india']:<6} | {top_cats_str[:50]:<50} | {drops_str}")


    print("\n--- 1c. Specific brand rows in dairy, namkeen, drinks, other ---")
    TARGET_BRANDS = ["Lay's", "Kurkure", "Bingo", "Uncle Chipps", "Pringles", "Hershey's", "Aashirvaad", "Pintola", "Alpino", "Kellanova", "Cheese-Flavor", "Menu-Fraicheur", "Schani", "Aquafina", "Babymonster-Oreo"]
    TARGET_BRANDS_LOWER = [b.lower() for b in TARGET_BRANDS]
    TARGET_CATS = ["dairy", "namkeen", "drinks", "other"]

    # We need to map product_id -> row from currently generated products.csv/selection_log.csv
    # Actually, we can just look at india_subset.csv, find rows that mapped to those brands, 
    # but the prompt says: "Print every currently selected row in dairy, namkeen, drinks and other whose brand is one of..."
    # The selected rows are in data/selection_log.csv or data/products.csv
    try:
        selected_prods = {}
        with open("data/products.csv", "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                selected_prods[r['barcode']] = r
                
        print(f"{'Cat':<10} | {'Final Brand':<15} | {'Product Name':<30} | {'Tags':<35} | {'Assign Rule'}")
        print("-" * 110)
        
        with open(INDIA_CSV_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                bc = r.get('code')
                if bc in selected_prods:
                    sel = selected_prods[bc]
                    f_brand = sel['brand']
                    f_cat = sel['category']
                    if f_cat in TARGET_CATS and f_brand.lower() in TARGET_BRANDS_LOWER:
                        tags = r.get('categories_tags', '').split(',')[:8]
                        tag_str = ','.join(tags)
                        
                        # figure out which rule assigned it
                        assigned_by = "unknown"
                        name = r.get('product_name', '').lower()
                        tstr = r.get('categories_tags', '').lower()
                        # Tag check
                        for cat_loop, rules in CATEGORY_RULES.items():
                            if any(t in tstr for t in rules["tag"]):
                                assigned_by = f"tag match ({cat_loop})"
                                break
                        if assigned_by == "unknown":
                            for cat_loop, rules in CATEGORY_RULES.items():
                                if any(kw in name for kw in rules["kw"]):
                                    assigned_by = f"kw match ({cat_loop})"
                                    break
                                    
                        print(f"{f_cat[:10]:<10} | {f_brand[:15]:<15} | {str(r.get('product_name'))[:30]:<30} | {tag_str[:35]:<35} | {assigned_by}")
    except Exception as e:
        print(f"Error in 1c: {e}")

if __name__ == "__main__":
    main()
