# scraper/neptun_scraper.py
"""
Scraper for neptun-ks.com category pages.

Usage:
  python scraper/neptun_scraper.py --url "https://neptun-ks.com/tv.nspx" --mode print
  python scraper/neptun_scraper.py --url "https://neptun-ks.com/tv.nspx" --mode post --api-key YOUR_KEY --base-url http://127.0.0.1:8000

Notes:
  - HTML on the site may change. The scraper tries several fallback selectors.
  - We extract: name, price, brand (if available), status (if available), product_url.
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import argparse
import time
import os
import json
import re

BASE = "https://neptun-ks.com"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
}

def parse_price(text):
    if not text:
        return None
    t = text.replace("€","").replace("$","").replace(",",".").strip()
    num = "".join(ch for ch in t if (ch.isdigit() or ch == "." or ch == "-"))
    try:
        return float(num) if num else None
    except:
        return None

def scrape_category(url: str, max_pages=1, verbose=False):
    s = requests.Session()
    s.headers.update(HEADERS)
    products = []

    for page in range(1, max_pages+1):
        if page == 1:
            page_url = url
        else:
            # Neptun uses page query or different pattern; try /page/X or ?page=X
            if "?" in url:
                page_url = f"{url}&page={page}"
            else:
                page_url = f"{url.rstrip('/')}/?page={page}"

        if verbose:
            print("Fetching:", page_url)
        r = s.get(page_url, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        # Try several common product containers (robust)
        candidate_selectors = [
            "ul.products li",            # WooCommerce-style
            "div.product",               # common div
            "div.product-item",          # some frameworks
            "div.item.product",          # other
            "div.product-list__item",
            "li.product",                
            "div.product-listing__item",
            "article.product",
            "div.catalog-listing .item"
        ]

        items = []
        for sel in candidate_selectors:
            found = soup.select(sel)
            if found:
                items = found
                if verbose:
                    print("  selector matched:", sel, "->", len(found))
                break

        # fallback: any anchor that looks like a product link
        if not items:
            anchors = soup.find_all("a", href=True)
            for a in anchors:
                href = a["href"]
                if "/produkt/" in href or "/product/" in href or ".nspx" in href:
                    items.append(a)

        if verbose:
            print("  product items found:", len(items))

        for item in items:
            # Each item might be a full element or an <a>. Be flexible.
            el = item if hasattr(item, "select_one") else item.parent

            # try to find the title
            title = None
            for selector in ("h2.product-title", "h2", "h3", ".product-title", ".prod-title", "a span"):
                t = el.select_one(selector)
                if t and t.get_text(strip=True):
                    title = t.get_text(strip=True)
                    break

            # price: several patterns
            price = None
            for psel in ("span.price", "span.woocommerce-Price-amount", ".product-price", ".price", "div.price"):
                pt = el.select_one(psel)
                if pt and pt.get_text(strip=True):
                    price = parse_price(pt.get_text())
                    break

            # brand: try data-brand or brand class
            brand = None
            btag = el.select_one(".product-brand, .brand, span.brand")
            if btag:
                brand = btag.get_text(strip=True)

            # status: 'out of stock' or explicit label
            status = None
            sttag = el.select_one(".stock, .outofstock, .availability, .status")
            if sttag:
                status = sttag.get_text(strip=True)

            # product URL
            link = None
            a = el.find("a", href=True)
            if a:
                link = urljoin(BASE, a["href"])

            # If title is garbage or missing, try to fetch product page (lightly)
            if not title and link:
                try:
                    dr = s.get(link, timeout=10)
                    dr.raise_for_status()
                    dsoup = BeautifulSoup(dr.text, "html.parser")
                    tt = dsoup.select_one("h1") or dsoup.select_one("h1.product_title")
                    if tt:
                        title = tt.get_text(strip=True)
                except Exception:
                    pass

            if not title:
                continue

            products.append({
                "name": title,
                "price": price,
                "brand": brand,
                "status": status,
                "product_url": link
            })

        time.sleep(0.35)

    return products

def post_products_to_api(products, base_url, api_key, verbose=False):
    endpoint = urljoin(base_url.rstrip('/') + '/', "products/")
    headers = {"Content-Type": "application/json", "api-key": api_key}
    count = 0
    for p in products:
        payload = {
            "name": p.get("name"),
            "brand": p.get("brand"),
            "status": p.get("status"),
            "price": p.get("price"),
            "product_url": p.get("product_url")
        }
        try:
            r = requests.post(endpoint, json=payload, headers=headers, timeout=10)
            if r.status_code in (200, 201):
                count += 1
                if verbose:
                    print("  POST ok:", p.get("name"))
            else:
                if verbose:
                    print("  Failed POST:", r.status_code, r.text, payload)
        except Exception as e:
            if verbose:
                print("  Error posting:", e, payload)
    print(f"Posted {count}/{len(products)} products to API.")
    return count

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", "-u", required=True, help="Category or listing URL to scrape")
    parser.add_argument("--pages", type=int, default=1, help="How many pages to scrape")
    parser.add_argument("--mode", choices=("print","post","savejson"), default="print")
    parser.add_argument("--base-url", default=os.getenv("BASE_URL","http://127.0.0.1:8000"))
    parser.add_argument("--api-key", default=os.getenv("API_KEYS"))
    parser.add_argument("--out", default="neptun_products.json")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    prods = scrape_category(args.url, max_pages=args.pages, verbose=args.verbose)
    print(f"\nFound {len(prods)} products\n")

    if args.mode == "print":
        print(json.dumps(prods, indent=2, ensure_ascii=False))
    elif args.mode == "savejson":
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(prods, fh, ensure_ascii=False, indent=2)
        print("Saved to", args.out)
    elif args.mode == "post":
        if not args.api_key:
            print("API key required to post to API.")
            return
        post_products_to_api(prods, args.base_url, args.api_key, verbose=args.verbose)

if __name__ == "__main__":
    main()
