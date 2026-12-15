"""End-to-end browser checks for the actual generated offline dashboard."""
import argparse
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dashboard",type=Path,required=True)
    a=ap.parse_args(); root=a.dashboard.resolve(); html=root/"index.html"
    screenshots=root/"screenshots";screenshots.mkdir(exist_ok=True)
    checks=[]
    def verify(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    with sync_playwright() as p:
        executable=shutil.which("google-chrome") or shutil.which("chromium")
        launch={"headless":True,"args":["--no-sandbox"]}
        if executable: launch["executable_path"]=executable
        browser=p.chromium.launch(**launch)
        context=browser.new_context(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True)
        page=context.new_page();errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(html.as_uri());page.wait_for_selector(".kpi")
        verify("overview metrics","20,577" in page.locator("#content").inner_text() and "$9.35M" in page.locator("#content").inner_text())
        page.screenshot(path=str(screenshots/"01-overview.png"),full_page=True)
        def navigate(view,slug):
            page.locator(f'[data-view="{view}"]').click()
            page.wait_for_selector("#content .panel")
            verify("navigation "+view,page.locator(f'[data-view="{view}"]').get_attribute("aria-current")=="page")
            page.screenshot(path=str(screenshots/slug),full_page=True)
        navigate("operations","02-operations.png")
        page.select_option("#opMonth","2025-02-01")
        verify("month filter","1,583" in page.locator("#content .kpis").inner_text())
        page.select_option("#opStation","BAL")
        verify("station filter",page.locator(".table-wrap").first.locator("tbody tr").count()==1)
        navigate("service","03-service.png")
        page.select_option("#dueMonth","2026-01-01")
        verify("unmatured future cohort","0 / 0 matured lines" in page.locator("#content .kpis").inner_text())
        navigate("finance","04-finance.png")
        page.select_option("#financeMonth","2025-01-01")
        verify("finance month filter","$810,650" in page.locator("#content").inner_text())
        with page.expect_download() as info: page.locator("#export").click()
        download=info.value; dest=screenshots/"test-export.csv";download.save_as(dest)
        verify("CSV export",download.suggested_filename=="factoryiq-finance.csv" and "2025-01-01" in dest.read_text() and "2025-02-01" not in dest.read_text())
        dest.unlink()
        navigate("planning","05-annual-planning.png")
        page.locator('[data-value="forecast"]').click()
        verify("forecast tab","Fixed plan" in page.locator("#content .kpis").inner_text() and "5,214" in page.locator("#content .kpis").inner_text())
        page.screenshot(path=str(screenshots/"06-forecast.png"),full_page=True)
        page.locator('[data-value="inventory"]').click()
        verify("inventory selected policy","5,709" in page.locator("#content .kpis").inner_text() and "36" in page.locator("#content .kpis").inner_text())
        page.screenshot(path=str(screenshots/"07-inventory.png"),full_page=True)
        page.select_option("#inventoryPolicy","fixed_80")
        verify("inventory policy filter","465" in page.locator("#content .kpis").inner_text())
        page.select_option("#penalty","2000")
        verify("cost filter","$106,300" in page.locator("#content").inner_text())
        navigate("reliability","08-reliability.png")
        page.select_option("#reliabilityScenario",index=1)
        verify("reliability scenario",page.locator(".table-wrap tbody tr").count()==4)
        navigate("lineage","09-lineage.png")
        verify("lineage counts","1,402,713" in page.locator("#content").inner_text() and "154" in page.locator("#content .kpis").inner_text())
        verify("desktop no overflow",page.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
        verify("no JS errors desktop",not errors)
        mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mp=mobile.new_page();mp.on("pageerror",lambda e:errors.append(str(e)))
        mp.goto(html.as_uri());mp.wait_for_selector(".kpi")
        for view in ["overview","operations","service","finance","planning","reliability","lineage"]:
            mp.locator(f'[data-view="{view}"]').click()
            verify("mobile "+view+" no overflow",mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
            if view=="overview":mp.screenshot(path=str(screenshots/"10-mobile-overview.png"),full_page=True)
        verify("no JS errors mobile",not errors)
        browser.close()
    import json
    report={"passed":True,"browser_checks":checks}
    (root/"browser_validation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
