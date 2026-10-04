import csv, os, sys, time, requests, mimetypes

def main():
    URLS = ["image_front_small_url", "image_front_url", "image_small_url", "image_url"]

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    IMG_DIR = os.path.join(ROOT, "web", "data", "img")
    os.makedirs(IMG_DIR, exist_ok=True)

    def rd(f):
        return list(csv.DictReader(open(f, encoding='utf-8')))
        
    try:
        P = rd(os.path.join(ROOT, "data", "products.csv"))
    except:
        sys.exit("No products.csv found.")

    bc_to_urls = {}
    for subset in ["india_subset.csv", "worldwide_subset.csv"]:
        path = os.path.join(ROOT, "data", "raw", subset)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    bc = str(r.get("code", "")).strip()
                    if bc and bc not in bc_to_urls:
                        urls = []
                        for u in URLS:
                            if r.get(u) and r[u].strip():
                                urls.append(r[u].strip())
                        bc_to_urls[bc] = urls

    headers = {"User-Agent": "FODS-CP-ShrinkflationChecker/1.0 (atharvajaju007@gmail.com)"}

    def download(url, dest_base, retry=1):
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200:
                ct = resp.headers.get("content-type", "").lower()
                if ct.startswith("image/") and len(resp.content) >= 1024:
                    ext = mimetypes.guess_extension(ct.split(";")[0])
                    if not ext:
                        if "jpeg" in ct or "jpg" in ct: ext = ".jpg"
                        elif "png" in ct: ext = ".png"
                        elif "webp" in ct: ext = ".webp"
                        else: ext = ".jpg"
                    if ext == ".jpe": ext = ".jpg"
                    
                    dest = dest_base + ext
                    with open(dest, "wb") as f:
                        f.write(resp.content)
                    return dest
        except Exception as e:
            pass
        if retry > 0:
            time.sleep(1)
            return download(url, dest_base, retry=0)
        return None

    def check_existing(pid):
        for ext in [".jpg", ".png", ".webp", ".jpeg"]:
            dest = os.path.join(IMG_DIR, f"{pid}{ext}")
            if os.path.exists(dest) and os.path.getsize(dest) >= 1024:
                return dest
        return None

    out = []
    no_img = []
    downloaded_count = 0

    print("Fetching images...")
    for i, p in enumerate(P):
        pid = p["product_id"]
        bc = p["barcode"]
        
        existing = check_existing(pid)
        if existing:
            rel = "data/img/" + os.path.basename(existing)
            out.append([pid, rel])
            continue
            
        urls = bc_to_urls.get(bc, [])
        dest_base = os.path.join(IMG_DIR, pid)
        
        success_path = None
        
        # If no URL, query API
        if not urls:
            api_url = f"https://world.openfoodfacts.org/api/v2/product/{bc}?fields=image_front_small_url"
            time.sleep(6)
            try:
                r = requests.get(api_url, headers=headers, timeout=15).json()
                if r.get("product") and r["product"].get("image_front_small_url"):
                    urls = [r["product"]["image_front_small_url"]]
            except:
                pass
                
        # Try downloading
        for url in urls:
            time.sleep(1)
            res = download(url, dest_base)
            if res:
                success_path = res
                downloaded_count += 1
                break
                
        if success_path:
            rel = "data/img/" + os.path.basename(success_path)
            out.append([pid, rel])
        else:
            if urls:
                out.append([pid, urls[0]])
            else:
                out.append([pid, ""])
            no_img.append(p)
            
        if (i+1) % 10 == 0:
            print(f"Processed {i+1}/{len(P)}")

    with open(os.path.join(ROOT, "data", "images.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "image_url"])
        w.writerows(out)

    local_count = len(P) - len(no_img)
    pct = (local_count / len(P)) * 100 if P else 0
    total_size = sum(os.path.getsize(os.path.join(IMG_DIR, f)) for f in os.listdir(IMG_DIR) if os.path.isfile(os.path.join(IMG_DIR, f)))
    total_size_mb = total_size / (1024 * 1024)

    print(f"\n--- Image Fetch Report ---")
    print(f"Images downloaded in this run: {downloaded_count}")
    print(f"Total percentage with local image: {pct:.1f}% ({local_count}/{len(P)})")
    print(f"Total size of web/data/img/: {total_size_mb:.2f} MB")
    
    if no_img:
        print(f"\nProducts with no image ({len(no_img)}):")
        for p in no_img:
            print(f"- {p['name'][:30]:<30} | {p['brand'][:20]:<20} | {p['category']}")

if __name__ == "__main__":
    main()
