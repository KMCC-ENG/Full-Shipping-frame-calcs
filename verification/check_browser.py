"""Optional Chromium integration check. Start the app locally before running."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(page, url):
    def press(key):
        page.locator(".st-key-" + key + " button").first.click()

    def field(key):
        return page.locator(".st-key-" + key + " input").first

    def enter(key, text, result, commit="Enter"):
        control = field(key)
        control.fill(text)
        control.press(commit)
        expect(control).to_have_value(result)

    def save(name):
        field("editing_name").fill(name)
        press("suite_save")
        expect(page.get_by_text("Saved in project", exact=False).first).to_be_visible()
        press("suite_home")
        expect(page.locator(".st-key-open_coil_cg")).to_be_visible()

    def accept():
        page.get_by_role("button",name="OK",exact=True).click()

    def metrics():
        values = page.locator('[data-testid="stMetricValue"]')
        expect(values).to_have_count(4, timeout=45000)
        return values.all_inner_texts()

    page.set_default_timeout(25000)
    page.goto(url)
    accept()
    field("suite_project_name").fill("Verification")
    press("suite_create")
    press("open_coil_cg")
    enter("cg_tube_weight__text","1-1/4","1.25")
    save("Balance")
    press("open_tube_load")
    enter("tube_length__text","120+1/4","120.25","Tab")
    save("Partial tube")
    press("open_shipping_frame")
    # Change the initial controls so stale browser defaults affect the result
    # even though the model validated on the server.
    frame=json.loads((ROOT/"tests"/"fixtures"/"two_layer_frame.json").read_text())
    frame["analysis"].update(coupled_bending=True,timoshenko=False,elements=32)
    frame["loading"].update(equal_frames=False,frame_share=.55)
    page.get_by_text("Saved designs",exact=True).first.click()
    field("sf_model_upload").set_input_files(
        {"name":"frame.json","mimeType":"application/json","buffer":json.dumps(frame).encode()})
    expect(page.get_by_text("frame.json",exact=True).first).to_be_visible()
    press("sf_import_model")
    expect(field("sf_mesh")).to_have_value("32")
    press("sf_calculate")
    original=metrics()
    save("Frame")
    with TemporaryDirectory() as tmp:
        with page.expect_download() as received:
            press("suite_download")
        path=Path(tmp)/"test.project.json"
        received.value.save_as(path)
        document=json.loads(path.read_text("utf-8"))
        rows=document["calculations"]
        assert [row["kind"] for row in rows]==["coil_cg","tube_load","shipping_frame"]
        if rows[2]["inputs"] != frame:
            from difflib import unified_diff
            dump=lambda item:json.dumps(item, indent=2, sort_keys=True).splitlines()
            raise AssertionError("\n".join(unified_diff(dump(frame), dump(rows[2]["inputs"]), n=1)))
        page.reload()
        accept()
        field("suite_project_upload").set_input_files(str(path))
        press("suite_load")
        for case in rows:
            press("file_"+case["id"])
            expect(field("editing_name")).to_have_value(case["name"])
            if case["kind"]=="coil_cg":
                expect(field("cg_tube_weight__text")).to_have_value("1.25")
            elif case["kind"]=="tube_load":
                expect(field("tube_length__text")).to_have_value("120.25")
            else:
                assert metrics()==original
            press("suite_home")
            expect(page.locator(".st-key-open_coil_cg")).to_be_visible()
    print("Passed. Fraction entry, original frame inputs, three project records, download, reload, upload and recalculation.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",default="http://127.0.0.1:8501")
    parser.add_argument("--chromium")
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium)
        try:
            check(browser.new_page(viewport={"width":1440,"height":900}),args.url)
        finally:
            browser.close()
