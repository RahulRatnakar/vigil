"""Fill the Vigil Pro trial buttons with Dodo checkout links.

Usage: python scripts/apply_checkout.py path/to/billing/products.json
products.json comes from RahulRatnakar/vigil-pro (dodo-products workflow). It holds only public
product ids and checkout links. Refuses to write if any plan is missing a link or a placeholder is left.
"""
import json, sys

PAGE = "site/pro/index.html"

def main(path):
    data = json.load(open(path))
    if data.get("mode") != "live":
        sys.exit("products.json is %r mode; only live links go on the site" % data.get("mode"))
    links = {p["plan"]: p.get("link") for p in data["products"]}
    s = open(PAGE).read()
    for plan in ("solo", "team", "msp", "insurance_pack"):
        url = links.get(plan)
        if not url or not url.startswith("https://checkout.dodopayments.com/buy/pdt_"):
            sys.exit("no live checkout link for %s" % plan)
        s = s.replace("{{CHECKOUT_%s}}" % plan.upper(), url.replace("&", "&amp;"))
    if "{{CHECKOUT_" in s:
        sys.exit("placeholder left in page")
    open(PAGE, "w").write(s)
    print("filled 4 checkout links")

if __name__ == "__main__":
    main(sys.argv[1])
