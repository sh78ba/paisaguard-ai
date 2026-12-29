"""Opt-in live smoke test. Run from repository root with the synthetic Hindi clip."""

import argparse
import ast
from pathlib import Path

from playwright.sync_api import sync_playwright

# Read only the synthetic fixture literal, without importing the backend runtime.
tree = ast.parse(Path("backend/statement.py").read_text())
rows = next(
    ast.literal_eval(node.value)
    for node in tree.body
    if isinstance(node, ast.Assign)
    and isinstance(node.targets[0], ast.Name)
    and node.targets[0].id == "ROWS"
)
parser = argparse.ArgumentParser()
parser.add_argument("--synthetic-hindi-wav", required=True, type=Path)
parser.add_argument("--port", type=int, choices=[3000, 3004], default=3004)
args = parser.parse_args()
assert args.synthetic_hindi_wav.is_file()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(type(e).__name__))
    p.set_default_timeout(8000)
    base = f"http://127.0.0.1:{args.port}"

    def check(label):
        for width in (320, 390, 768, 1024, 1440):
            p.set_viewport_size({"width": width, "height": 850})
            p.wait_for_timeout(150)
            diff = p.evaluate("document.documentElement.scrollWidth-innerWidth")
            assert not diff, (label, width, diff)
        print(label, flush=True)

    p.goto(base)
    p.get_by_text("Explore demo", exact=False).first.click()
    p.locator(".insight").wait_for()
    check("overview")
    p.locator("nav button").nth(3).click()
    check("documents")
    with p.expect_download() as download:
        p.locator("a[download]").click()
    path = download.value.path()
    p.locator("input[type=file]").set_input_files(
        {"name": "demo.pdf", "mimeType": "application/pdf", "buffer": path.read_bytes()}
    )
    assert p.get_by_text("Upload & extract").is_disabled()
    p.locator(".dropzone input[type=checkbox]").check()
    p.get_by_text("Upload & extract").click()
    p.get_by_text("Review 19 rows").wait_for(timeout=210000)
    p.get_by_text("Review 19 rows").click()
    p.locator(".review").first.wait_for()
    check("review")
    assert len(p.request.get(base + "/api/transactions").json()) == 75
    for i, (d, m, a) in enumerate(rows):
        row = p.locator(".review").nth(i)
        vals = row.locator("input:not([type=checkbox]),select").evaluate_all(
            "els=>els.map(e=>e.value)"
        )
        assert vals[:6] == [
            f"2026-12-{d:02}",
            m,
            f"{abs(a)}.00",
            "INR",
            "credit" if a > 0 else "debit",
            f"PG26{1001 + i}",
        ], (i, vals)
        assert vals[7] == {
            0: "income",
            9: "refund",
            12: "repayment",
            13: "transfer",
        }.get(i, "expense")
        row.locator("input[type=checkbox]").check()
    p.locator(".finalize input").check()
    p.get_by_text("Import 19 verified").click()
    p.locator(".idea").first.wait_for()
    assert len(p.request.get(base + "/api/transactions").json()) == 94
    print(
        "count",
        len(p.request.get(base + "/api/transactions").json()),
        "cards",
        p.locator(".idea").count(),
    )
    check("leaks")
    p.get_by_text("Evidence (", exact=False).first.click()
    p.locator("dialog.evidence[open]").wait_for()
    check("drawer")
    p.keyboard.press("Escape")
    p.get_by_role("button", name="Accept", exact=True).first.click()
    p.get_by_text("Accepted", exact=True).first.wait_for()
    p.get_by_role("button", name="Dismiss", exact=True).first.click()
    p.get_by_text("Dismissed", exact=True).first.wait_for()
    print("decisions OK")

    def click(name):
        p.get_by_role("button", name=name, exact=True).first.click()

    click("AI assistant")
    p.locator(".voice-tools select").select_option("Hindi")
    p.locator("input[type=file]").set_input_files(args.synthetic_hindi_wav)
    p.wait_for_function(
        "document.querySelector('textarea').value.length>0", timeout=40000
    )
    text = p.locator("textarea").input_value()

    assert "25000" in text.replace(",", "").translate(
        str.maketrans("०१२३४५६७८९", "0123456789")
    )
    click("Send")
    p.locator(".analysis").wait_for(timeout=95000)
    check("agent")
    p.locator(".analysis").first.scroll_into_view_if_needed()
    click("Should I buy?")
    click("Compare options")
    p.locator(".analysis").wait_for()
    check("purchase")
    click("Financial twin")
    p.locator(".twin form select").first.select_option("unemployment")
    click("Compare forecasts")
    p.locator(".outlook").wait_for()
    check("twin")
    p.locator(".outlook").evaluate("el=>el.scrollIntoView({block:'start'})")
    click("Action plan")
    p.get_by_text("Confirmed by you").wait_for()
    check("plan")
    click("Documents")
    p.once("dialog", lambda d: d.accept())
    click("Delete document")
    p.get_by_text("Extraction deleted.", exact=False).first.wait_for()
    assert len(p.request.get(base + "/api/transactions").json()) == 94
    assert not p.request.get(base + "/api/documents").json()
    print("deleted and ledger retained")
    assert not errors, errors
    b.close()
