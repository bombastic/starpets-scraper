import requests, time

URL = "https://market.apineural.com/api/store/items/all"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Origin": "https://starpets.gg",
    "Referer": "https://starpets.gg/",
}

PROXY = "http://ENTER PROXY HERE"
PROXIES = {"http": PROXY, "https": PROXY}

AMOUNT = 72
MAX_PAGE = 120

def payload(page, min_price):
    body = {
        "filter": {"types": [{"type": "pet"}]},
        "page": page,
        "amount": AMOUNT,
        "currency": "usd",
        "sort": {"price": "asc"},
    }
    if min_price is not None:
        body["filter"]["price"] = {"min": min_price}
    return body

s = requests.Session()
s.headers.update(HEADERS)
s.proxies.update(PROXIES)

lowest = {}
seen_ids = set()
min_price = None
window = 1

while True:
    print(f"\n=== Window {window} (min_price={min_price}) ===", flush=True)
    page = 1
    max_price_this_window = min_price or 0
    pages_hit = 0

    while page <= MAX_PAGE:
        print(f"Page {page}...", flush=True)
        try:
            r = s.post(URL, json=payload(page, min_price), timeout=(10, 30))
        except requests.exceptions.RequestException as e:
            print(f"  error: {e}")
            time.sleep(2)
            continue

        if r.status_code != 200:
            print(f"  bad status {r.status_code}: {r.text[:200]}")
            break

        data = r.json()
        items = data.get("items", [])
        if not items:
            print("  no items, done with this window")
            break

        new_in_page = 0
        for it in items:
            iid = it.get("id")
            n, p = it.get("name"), it.get("price")
            if iid in seen_ids or n is None or p is None:
                continue
            seen_ids.add(iid)
            new_in_page += 1
            if p > max_price_this_window:
                max_price_this_window = p
            if n not in lowest or p < lowest[n]:
                lowest[n] = p

        pages_hit += 1
        if new_in_page == 0:
            print("  all duplicates, advancing window")
            break

        if page * AMOUNT >= data.get("count", 0):
            print("  reached end of this window's count")
            break

        page += 1

    if pages_hit == 0:
        break
    if max_price_this_window <= (min_price or 0):
        print("No higher prices found; stopping.")
        break

    min_price = max_price_this_window
    window += 1

print(f"\n{len(lowest)} unique item names, {len(seen_ids)} total listings\n")
for n, p in sorted(lowest.items(), key=lambda x: x[1]):
    print(f"{n}: ${p}")
