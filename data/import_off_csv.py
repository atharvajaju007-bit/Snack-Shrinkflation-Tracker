import os
import sys
import pandas as pd
from collections import Counter
import csv

OFF_CSV_PATH = r"C:\Users\VINOD\OneDrive\Desktop\en.openfoodfacts.org.products.csv"
RAW_DIR = "data/raw"
INDIA_CSV_PATH = os.path.join(RAW_DIR, "india_subset.csv")

EXPECTED_COLS = [
    "code", "product_name", "brands", "brands_tags", "categories_tags", "countries_tags",
    "quantity", "product_quantity", "product_quantity_unit", "nutriscore_grade",
    "energy-kj_100g", "energy-kcal_100g", "saturated-fat_100g", "sugars_100g",
    "salt_100g", "sodium_100g", "fiber_100g", "proteins_100g", "completeness",
    "image_front_small_url", "image_front_url", "image_small_url", "image_url"
]

# CONFIG BLOCK: Category list and keyword rules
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

def map_category(name, tags):
    name = str(name).lower() if pd.notna(name) else ""
    tags = str(tags).lower() if pd.notna(tags) else ""
    
    for cat, rules in CATEGORY_RULES.items():
        # Check exclusions first
        exclude = rules.get("exclude_name", [])
        if any(ex in name for ex in exclude):
            continue
            
        if any(kw in name for kw in rules["name_keywords"]):
            return cat
        if any(kw in tags for kw in rules["tag_keywords"]):
            return cat
            
    return "unmapped"

def step_1():
    print("--- PART A, STEP 1: READ HEADER ---")
    if not os.path.exists(OFF_CSV_PATH):
        print(f"File not found: {OFF_CSV_PATH}")
        sys.exit(1)
        
    with open(OFF_CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
        
    actual_cols = [c for c in EXPECTED_COLS if c in header]
    print(f"Expected columns to use: {EXPECTED_COLS}")
    print(f"Actually found: {actual_cols}")
    missing = set(EXPECTED_COLS) - set(actual_cols)
    if missing:
        print(f"Missing columns: {missing}")
    return actual_cols

def step_2(actual_cols):
    print("\n--- PART A, STEP 2: STREAM AND FILTER INDIA ROW ---")
    os.makedirs(RAW_DIR, exist_ok=True)
    
    print("Streaming with pandas chunksize 200,000...")
    india_rows_count = 0
    first_chunk = True
    
    for chunk in pd.read_csv(OFF_CSV_PATH, sep='\t', dtype=str, on_bad_lines='skip', low_memory=False, chunksize=200000, usecols=actual_cols):
        # Keep rows where countries_tags contains en:india
        mask = chunk['countries_tags'].str.contains('en:india', na=False, case=False)
        india_subset = chunk[mask]
        
        mode = 'w' if first_chunk else 'a'
        header = first_chunk
        india_subset.to_csv(INDIA_CSV_PATH, index=False, mode=mode, header=header)
        
        india_rows_count += len(india_subset)
        first_chunk = False
        
    print(f"Total India rows found and saved: {india_rows_count}")
    return india_rows_count

def step_3():
    print("\n--- PART A, STEP 3: TAG DISCOVERY & MAPPING ---")
    df = pd.read_csv(INDIA_CSV_PATH, dtype=str)
    
    tags_counter = Counter()
    for tags in df['categories_tags'].dropna():
        for tag in tags.split(','):
            tags_counter[tag.strip()] += 1
            
    print("Top 150 categories_tags in India subset:")
    top_150 = tags_counter.most_common(150)
    for tag, count in top_150:
        print(f"{tag}: {count}")
        
    print("\nProposed mapping counts per category:")
    category_counts = Counter()
    for _, row in df.iterrows():
        cat = map_category(row.get('product_name', ''), row.get('categories_tags', ''))
        category_counts[cat] += 1
        
    for cat in CATEGORY_RULES.keys():
        print(f"{cat}: {category_counts.get(cat, 0)}")
    print(f"unmapped: {category_counts.get('unmapped', 0)}")

if __name__ == "__main__":
    actual_cols = step_1()
    if not os.path.exists(INDIA_CSV_PATH) or os.path.getsize(INDIA_CSV_PATH) < 100:
        step_2(actual_cols)
    else:
        print(f"\n--- STEP 2: Skipping stream, {INDIA_CSV_PATH} already exists. To force re-run, delete it. ---")
    step_3()
