import os, re
from concurrent.futures import ThreadPoolExecutor
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()
app = Flask(__name__)
KEY = os.getenv("RAPIDAPI_KEY")

STORES = {
    "Amazon": {
        "host": os.getenv("AMAZON_HOST", "real-time-amazon-data.p.rapidapi.com"),
        "path": os.getenv("AMAZON_PATH", "/search"),
        "param": os.getenv("AMAZON_PARAM", "query"),
    },
    "Walmart": {  # copy these from the Walmart API you subscribe to
        "host": os.getenv("WALMART_HOST"),
        "path": os.getenv("WALMART_PATH"),
        "param": os.getenv("WALMART_PARAM", "query"),
    },
}

DEMO = [
    {"store": "Amazon", "title": "Sample wireless mouse", "price": 18.99, "url": "#", "image": None},
    {"store": "Walmart", "title": "Sample wireless mouse", "price": 16.49, "url": "#", "image": None},
]

def first(item, *names):
    return next((item[n] for n in names if item.get(n)), None)

def to_price(value):
    if isinstance(value, dict):
        value = first(value, "price", "current_price", "value", "amount")
    cents = re.fullmatch(r"From\s*\$(\d{4,})", str(value).strip())
    if cents:  # "From$62494" means $624.94
        return int(cents.group(1)) / 100
    match = re.search(r"\d+(\.\d+)?", str(value).replace(",", ""))
    return float(match.group()) if match else None

def to_rating(value):
    if isinstance(value, dict):
        value = first(value, "average_rating", "averageRating", "rating")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def find_products(data):
    """Return the first list of product-like dicts anywhere in the response."""
    if isinstance(data, list) and any(
        isinstance(x, dict) and first(x, "product_title", "title", "name") for x in data):
        return data
    children = data.values() if isinstance(data, dict) else data if isinstance(data, list) else []
    for child in children:
        found = find_products(child)
        if found:
            return found
    return []

def search_store(name, query):
    cfg = STORES[name]
    if not cfg["host"] or not cfg["path"]:
        raise ValueError("not set up yet (check .env)")
    r = requests.get(
        f"https://{cfg['host']}{cfg['path']}",
        headers={"x-rapidapi-key": KEY, "x-rapidapi-host": cfg["host"]},
        params={cfg["param"]: query}, timeout=20)
    r.raise_for_status()
    results = []
    for p in find_products(r.json())[:10]:
        if not isinstance(p, dict):
            continue
        price = to_price(first(p, "product_price", "price", "current_price", "priceInfo"))
        if price is None:
            continue
        title = str(first(p, "product_title", "title", "name"))
        if name == "Walmart" and title.startswith(("T-Mobile", "AT&T", "Verizon")):
            continue
        if any(word in title.lower() for word in ("defective", "bad prox")):
            continue
        url = str(first(p, "product_url", "url", "link", "canonicalUrl") or "#")
        if url.startswith("/"):
            url = f"https://www.{name.lower()}.com{url}"
        if not url.startswith("http"):
            url = "#"
        results.append({
            "store": name, "price": price, "url": url,
            "title": first(p, "product_title", "title", "name"),
            "image": first(p, "product_photo", "image", "thumbnail"),
            "rating": to_rating(first(p, "product_star_rating", "rating", "averageRating")),
            "reviews": first(p, "product_num_ratings", "numberOfReviews", "reviews_count"),
            "note": first(p, "product_availability", "delivery"),
        })
    return results

@app.route("/")
def index():
    query = request.args.get("q", "").strip()[:100]
    results, errors, demo = [], [], not KEY
    if query and demo:
        results = DEMO[:]
    elif query:
        with ThreadPoolExecutor() as pool:
            jobs = {name: pool.submit(search_store, name, query) for name in STORES}
        for name, job in jobs.items():
            try:
                found = job.result()
                results += found
                if not found:
                    errors.append(f"{name}: no priced results")
            except Exception as e:
                errors.append(f"{name}: {e}")
    results.sort(key=lambda p: p["price"])
    return render_template("results.html" if query else "index.html", query=query, results=results, errors=errors, demo=demo, stores=list(STORES))

if __name__ == "__main__":
    app.run()