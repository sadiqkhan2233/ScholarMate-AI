"""Opens a scholarship page and PREPARES a form for your review.
It NEVER clicks submit, NEVER ticks declarations, NEVER logs in,
and NEVER tries to get past a CAPTCHA."""
from datetime import datetime, timezone

FILLABLE_TYPES = {"text", "number", "textarea", "tel"}
NAME_LABELS = {"name", "full name", "fullname", "your name", "applicant name",
               "applicant's name", "full_name"}

COLLECT_FIELDS_JS = """
() => Array.from(document.querySelectorAll('input, select, textarea')).map((el, i) => {
  const tag = el.tagName.toLowerCase();
  const type = (el.getAttribute('type') || (tag === 'input' ? 'text' : tag)).toLowerCase();
  let label = '';
  if (el.id) {
    const l = document.querySelector('label[for="' + el.id + '"]');
    if (l) label = l.innerText;
  }
  if (!label && el.closest('label')) label = el.closest('label').innerText;
  const visible = !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  return {index: i, type: type, name: el.name || '', id: el.id || '',
          placeholder: el.placeholder || '', aria: el.getAttribute('aria-label') || '',
          label: (label || '').trim(), visible: visible};
})
"""


def _decide_value(field, profile):
    """Returns a value only when we are SURE. Otherwise None."""
    primary = (field["label"] or field["aria"] or field["placeholder"]
               or field["name"] or field["id"]).lower().replace("*", "").strip()
    everything = " ".join([field["label"], field["aria"], field["placeholder"],
                           field["name"], field["id"]]).lower()
    if "email" in everything:
        return None
    if primary in NAME_LABELS:
        return profile.get("full_name")
    if "nationality" in everything or "citizenship" in everything:
        return profile.get("nationality")
    if "cgpa" in everything or "gpa" in everything:
        return profile.get("cgpa")
    if "university" in everything or "institution" in everything:
        return profile.get("university")
    if "graduation" in everything:
        return profile.get("graduation_year")
    return None


def _name_of(field):
    return (field["label"] or field["aria"] or field["placeholder"]
            or field["name"] or field["id"] or "(no label)")[:80]


async def prepare_application(url, profile, screenshot_path="review.png"):
    from playwright.async_api import async_playwright

    report = {"url": url, "title": None, "checked_at": datetime.now(timezone.utc).isoformat(),
              "blockers": [], "filled": [], "needs_you": [], "error": None}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            await page.wait_for_timeout(3000)
            report["title"] = await page.title()

            html = (await page.content()).lower()
            if "captcha" in html:
                report["blockers"].append("CAPTCHA detected - you must complete it yourself.")

            fields = await page.evaluate(COLLECT_FIELDS_JS)
            fields = [f for f in fields if f["visible"] and f["type"] != "hidden"]

            if any(f["type"] == "password" for f in fields):
                report["blockers"].append("Login page - please log in yourself.")
            if not fields:
                report["blockers"].append(
                    "No form fields found (page may need login or is not an application form).")

            inputs = page.locator("input, select, textarea")
            for f in fields:
                if f["type"] in ("submit", "button", "reset", "image", "password"):
                    continue
                value = None
                if f["type"] in FILLABLE_TYPES:
                    value = _decide_value(f, profile)
                if value not in (None, ""):
                    try:
                        await inputs.nth(f["index"]).fill(str(value))
                        report["filled"].append({"field": _name_of(f), "value": str(value)})
                        continue
                    except Exception:
                        pass
                note = ""
                if f["type"] in ("checkbox", "radio"):
                    note = " - declaration/choice: you decide"
                elif f["type"] == "file":
                    note = " - upload this yourself"
                report["needs_you"].append(f"{_name_of(f)} ({f['type']}){note}")
            report["needs_you"] = report["needs_you"][:40]

            await page.screenshot(path=screenshot_path, full_page=True)
        except Exception as e:
            report["error"] = str(e)[:300]
        finally:
            await browser.close()
    return report
