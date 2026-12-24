"""Keep this next to cable-market-rates.html. Updates ACL list prices, copper and USD/LKR."""
import re, json, html, datetime, pathlib, urllib.request

APP = pathlib.Path(__file__).with_name('cable-market-rates.html')
SIZE = {'1/1.13':1,'7/0.53':1.5,'7/0.67':2.5,'7/0.85':4,'7/1.04':6,'7/1.35':10,'7/1.70':16,'19/1.35':25,'19/1.53':35}

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'ignore')

def copper():  # average of the last 20 LME cash prices, USD/t
    page = get('https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Cu_cash')
    v = re.findall(r'\d{2}\.\s+\w+\s+\d{4}\s*</td>\s*<td[^>]*>\s*([\d,]+\.\d\d)', page)[:20]
    if len(v) < 20: raise ValueError('copper table not read')
    return round(sum(float(x.replace(',', '')) for x in v) / 20)

def usd():
    r = json.loads(get('https://open.er-api.com/v6/latest/USD'))['rates']['LKR']
    return round(r, 2)

def acl():  # MRP per 100 m, including VAT
    single, twin, earth = {}, {}, None
    for row in re.findall(r'<tr.*?</tr>', get('https://acl.lk/products/price_detail'), re.S):
        c = [html.unescape(re.sub('<.*?>', '', x)).strip() for x in re.findall(r'<td.*?</td>', row, re.S)]
        if len(c) < 5 or c[0] != 'Building wires': continue
        m = re.match(r'(\d+/\d\.\d+)mm\s*-\s*(Single|Twin|Eth)', c[1])
        price = re.search(r'[\d,]+\.\d\d', c[-2])
        if not m or not price or m[1] not in SIZE: continue
        s, p = SIZE[m[1]], float(price[0].replace(',', ''))
        if m[2] == 'Single': single[s] = p
        elif m[2] == 'Twin': twin[s] = p
        elif s == 2.5: earth = p
    if len(single) < 6 or len(twin) < 4 or not earth: raise ValueError('ACL table not read')
    return sorted(single.items()), sorted(twin.items()), earth

def main():
    page = APP.read_text(encoding='utf-8')
    today = datetime.date.today().isoformat()
    try:
        s, t, e = acl()
        arr = lambda a: json.dumps([list(x) for x in a])
        page = re.sub(r'const L1=.*?;\n', lambda m: f'const L1={arr(s)},L2={arr(t)};\n', page)
        page = re.sub(r"mk=\(d,v\)=>\['[\d-]+'", f"mk=(d,v)=>['{today}'", page)
        page = re.sub(r"\(1X2\.5MM2\)',\d+(\.\d+)?\)", f"(1X2.5MM2)',{e})", page)
        print('ACL list updated')
    except Exception as x:
        print('ACL not updated:', x)
    try:
        c, f = copper(), usd()
        for key, val in (('cu1', c), ('fx1', f), ('sh', 60)):
            page = re.sub(rf'(id="{key}" value=")[\d.]+', rf'\g<1>{val}', page)
        page = page.replace("'From quotes'", "'Adjusted quote'")
        print('Copper', c, 'USD', f)
    except Exception as x:
        print('Copper/USD not updated:', x)
    APP.write_text(page, encoding='utf-8')

if __name__ == '__main__':
    main()
