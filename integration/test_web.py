import argparse,json,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--site",type=Path,required=True);a=ap.parse_args();root=a.site.resolve()
    checks=[];errors=[]
    def verify(name,ok):
        assert ok,name;checks.append(name)
    with sync_playwright() as p:
        binary=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"],**({"executable_path":binary} if binary else {}))
        page=browser.new_page(viewport={"width":1440,"height":1050},accept_downloads=True);page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((root/"index.html").as_uri());verify("landing",page.get_by_role("heading",name="From factory floor to warehouse inventory.").is_visible());page.screenshot(path=str(root.parent/"landing-desktop.png"),full_page=True)
        page.get_by_role("link",name="Open manufacturing dashboard").click();verify("manufacturing route",page.locator("h1").inner_text()=="Plant overview");page.go_back()
        page.get_by_role("link",name="Explore supplier replay").click();verify("supplier route",page.locator("h1").inner_text()=="Supplier delivery & warehouse service")
        data=page.locator("#data").inner_text();r=json.loads(data);summary={x["scenario"]:x for x in r["summary"]}
        verify("disruption OTIF",f'{summary["april_delay"]["otif_pct"]:.1f}%' in page.locator("#metrics .kpis").inner_text());page.screenshot(path=str(root.parent/"supplier-desktop.png"),full_page=True)
        page.select_option("#scenario","normal");verify("normal OTIF",f'{summary["normal"]["otif_pct"]:.1f}%' in page.locator("#metrics .kpis").inner_text())
        page.select_option("#sku","WP-CH-01");verify("SKU filter",page.locator("#sku").input_value()=="WP-CH-01")
        with page.expect_download() as dl:page.click("#download")
        csv=dl.value.path().read_text();verify("CSV filters",len(csv.splitlines())==13 and "WP-CH-01" in csv and "april_delay" not in csv and "WP-TC-SS-01" not in csv)
        verify("desktop no overflow",page.evaluate("document.documentElement.scrollWidth<=innerWidth+2"))
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1);mobile.on("pageerror",lambda e:errors.append(str(e)))
        for path in ["index.html","supply-chain.html","manufacturing.html"]:
            mobile.goto((root/path).as_uri());verify(path+" mobile no overflow",mobile.evaluate("document.documentElement.scrollWidth<=innerWidth+2"))
            if path=="supply-chain.html":mobile.screenshot(path=str(root.parent/"supplier-mobile.png"),full_page=True)
        verify("no JS errors",not errors);browser.close()
    result={"passed":True,"checks":checks};(root.parent/"web_validation.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()
