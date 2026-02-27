"""
Naukri.com Auto-Apply Agent
Searches for QA/SDET jobs and auto-applies using Playwright.
Run: python naukri_agent.py
"""

import json
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout

import config

# ── Load credentials ──────────────────────────────────────────────
load_dotenv()
NAUKRI_EMAIL = os.getenv("NAUKRI_EMAIL")
NAUKRI_PASSWORD = os.getenv("NAUKRI_PASSWORD")

if not NAUKRI_EMAIL or not NAUKRI_PASSWORD or "your_" in NAUKRI_EMAIL:
    print("ERROR: Set NAUKRI_EMAIL and NAUKRI_PASSWORD in .env file")
    sys.exit(1)

APPLIED_JOBS_PATH = Path(__file__).parent / config.APPLIED_JOBS_FILE
SCREENSHOTS_DIR = Path(__file__).parent / "screenshots"
SCREENSHOTS_DIR.mkdir(exist_ok=True)


# ── Helpers ───────────────────────────────────────────────────────
def human_delay(min_s=None, max_s=None):
    """Random sleep to mimic human behavior."""
    lo = min_s or config.MIN_DELAY
    hi = max_s or config.MAX_DELAY
    time.sleep(random.uniform(lo, hi))


def load_applied_jobs():
    """Load set of already-applied job IDs."""
    if APPLIED_JOBS_PATH.exists():
        data = json.loads(APPLIED_JOBS_PATH.read_text())
        return {j["job_id"] for j in data}, data
    return set(), []


def save_applied_job(records, job_info):
    """Append a new applied-job record and persist."""
    records.append(job_info)
    APPLIED_JOBS_PATH.write_text(json.dumps(records, indent=2, ensure_ascii=False))


def screenshot(page, name):
    """Save a debug screenshot."""
    path = SCREENSHOTS_DIR / f"{name}_{int(time.time())}.png"
    page.screenshot(path=str(path))
    print(f"  [screenshot] {path}")


# ── Login ─────────────────────────────────────────────────────────
def login(page):
    """Log in to Naukri.com."""
    print("\n=== Logging in to Naukri.com ===")
    page.goto("https://www.naukri.com/nlogin/login", wait_until="domcontentloaded")
    human_delay(2, 4)

    # Fill email
    email_input = page.locator('input[placeholder*="Email" i], input[type="email"], #usernameField')
    email_input.first.click()
    human_delay(0.3, 0.8)
    email_input.first.fill(NAUKRI_EMAIL)
    human_delay(0.5, 1)

    # Fill password
    pwd_input = page.locator('input[placeholder*="Password" i], input[type="password"], #passwordField')
    pwd_input.first.click()
    human_delay(0.3, 0.8)
    pwd_input.first.fill(NAUKRI_PASSWORD)
    human_delay(0.5, 1)

    # Click login button
    login_btn = page.locator('button:has-text("Login"), button[type="submit"]')
    login_btn.first.click()

    # Wait for navigation / dashboard
    try:
        page.wait_for_url("**/naukri.com/**", timeout=15000)
        human_delay(2, 4)
    except PwTimeout:
        pass

    # Check for CAPTCHA or OTP
    if "login" in page.url.lower():
        screenshot(page, "login_issue")
        print("  WARNING: Login may have failed (CAPTCHA/OTP required).")
        print("  Please solve it in the browser window, then press Enter here to continue...")
        input("  >> Press Enter after solving CAPTCHA/OTP: ")
        human_delay(2, 3)

    print("  Logged in successfully.\n")


# ── Search & Apply ────────────────────────────────────────────────
def build_search_url(query):
    """Construct a Naukri job search URL with filters."""
    q = quote_plus(query)
    url = (
        f"https://www.naukri.com/{q.replace('+', '-').lower()}-jobs"
        f"?k={q}"
        f"&experience={config.EXPERIENCE_MIN}"
        f"&nignbelow_salary={config.SALARY_MIN}"
        f"&salary={config.SALARY_MIN}-{config.SALARY_MAX}"
    )
    return url


def get_job_cards(page):
    """Return job card elements from the search results page."""
    page.wait_for_selector("article.jobTuple, .srp-jobtuple-wrapper, .jobTupleHeader, .cust-job-tuple", timeout=10000)
    human_delay(1, 2)
    cards = page.locator("article.jobTuple, .srp-jobtuple-wrapper, .cust-job-tuple, div[data-job-id]").all()
    return cards


def extract_job_info(card):
    """Extract job ID, title, and company from a job card element."""
    job_id = None
    try:
        job_id = card.get_attribute("data-job-id") or card.get_attribute("data-jobid")
    except Exception:
        pass

    # Fallback: use the job link href as ID
    if not job_id:
        try:
            link = card.locator("a.title, a[class*='title']").first
            href = link.get_attribute("href") or ""
            # Extract job ID from URL like /job-listings-...-jid-XXXX
            if "jid-" in href:
                job_id = href.split("jid-")[-1].split("?")[0]
            else:
                job_id = href.split("?")[0][-20:]  # last 20 chars as fallback
        except Exception:
            job_id = f"unknown_{int(time.time())}_{random.randint(1000,9999)}"

    title = "Unknown"
    company = "Unknown"
    try:
        title_el = card.locator("a.title, a[class*='title'], .jobTupleHeader a").first
        title = title_el.inner_text().strip()
    except Exception:
        pass
    try:
        comp_el = card.locator("a.subTitle, a[class*='comp-name'], .companyInfo a").first
        company = comp_el.inner_text().strip()
    except Exception:
        pass

    return {"job_id": job_id, "title": title, "company": company}


def try_apply(page, card, job_info):
    """Attempt to click Apply on a job card. Returns True if applied."""
    try:
        # Try to find an apply button within the card or on the job page
        apply_btn = card.locator("button:has-text('Apply'), a:has-text('Apply')")

        if apply_btn.count() > 0:
            apply_btn.first.scroll_into_view_if_needed()
            human_delay(0.5, 1)
            apply_btn.first.click()
            human_delay(2, 4)

            # Handle "Apply on Company Site" popup — new tab may open
            pages = page.context.pages
            if len(pages) > 1:
                # Close extra tabs opened by company-site apply
                for p in pages[1:]:
                    p.close()
                print(f"    Applied (external): {job_info['title']}")
                return True

            # Check for chatbot / additional questions dialog
            try:
                dialog = page.locator(".chatbot_DrawerContentWrapper, .apply-dialog, [class*='apply-message']")
                if dialog.count() > 0:
                    # Look for submit button in dialog
                    submit = dialog.locator("button:has-text('Submit'), button:has-text('Apply')")
                    if submit.count() > 0:
                        submit.first.click()
                        human_delay(1, 2)
            except Exception:
                pass

            print(f"    Applied: {job_info['title']}")
            return True

        # No apply button on card — click the job title to open detail, then apply
        title_link = card.locator("a.title, a[class*='title']").first
        title_link.click()
        human_delay(2, 4)

        # Check for apply button on the job detail panel
        detail_apply = page.locator("#apply-button, button:has-text('Apply'), .apply-btn, button[class*='apply']")
        if detail_apply.count() > 0:
            detail_apply.first.scroll_into_view_if_needed()
            human_delay(0.5, 1)
            detail_apply.first.click()
            human_delay(2, 3)

            # Handle extra tabs
            pages = page.context.pages
            if len(pages) > 1:
                for p in pages[1:]:
                    p.close()

            print(f"    Applied: {job_info['title']}")
            return True

        print(f"    No Apply button found: {job_info['title']}")
        return False

    except Exception as e:
        print(f"    Error applying to {job_info['title']}: {e}")
        screenshot(page, "apply_error")
        return False


def process_search_results(page, applied_ids, applied_records, stats):
    """Process all job cards on the current results page."""
    try:
        cards = get_job_cards(page)
    except PwTimeout:
        print("  No job cards found on this page.")
        return

    print(f"  Found {len(cards)} job(s) on this page.")

    for i, card in enumerate(cards):
        if stats["applied"] >= config.MAX_APPLICATIONS_PER_RUN:
            print(f"\n  Reached max applications limit ({config.MAX_APPLICATIONS_PER_RUN}).")
            return

        job_info = extract_job_info(card)
        print(f"\n  [{i+1}/{len(cards)}] {job_info['title']} @ {job_info['company']}")

        if job_info["job_id"] in applied_ids:
            print(f"    Skipped (already applied)")
            stats["skipped"] += 1
            continue

        success = try_apply(page, card, job_info)

        if success:
            job_info["applied_at"] = datetime.now().isoformat()
            job_info["status"] = "applied"
            save_applied_job(applied_records, job_info)
            applied_ids.add(job_info["job_id"])
            stats["applied"] += 1
        else:
            stats["failed"] += 1

        human_delay()


def go_to_next_page(page):
    """Click the next page button. Returns True if navigated."""
    try:
        next_btn = page.locator("a.fright, a:has-text('Next'), a[class*='next']")
        if next_btn.count() > 0 and next_btn.first.is_visible():
            next_btn.first.click()
            human_delay(config.PAGE_LOAD_DELAY, config.PAGE_LOAD_DELAY + 2)
            return True
    except Exception:
        pass
    return False


# ── Main ──────────────────────────────────────────────────────────
def main():
    applied_ids, applied_records = load_applied_jobs()
    stats = {"applied": 0, "skipped": 0, "failed": 0}

    print("=" * 60)
    print("  Naukri Auto-Apply Agent")
    print(f"  Queries: {len(config.SEARCH_QUERIES)}")
    print(f"  Experience: {config.EXPERIENCE_MIN}-{config.EXPERIENCE_MAX} yrs")
    print(f"  Salary: {config.SALARY_MIN}-{config.SALARY_MAX} LPA")
    print(f"  Already applied: {len(applied_ids)} jobs")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=config.HEADLESS,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # Log in
        login(page)

        # Process each search query
        for qi, query in enumerate(config.SEARCH_QUERIES):
            if stats["applied"] >= config.MAX_APPLICATIONS_PER_RUN:
                break

            print(f"\n{'='*60}")
            print(f"  Search [{qi+1}/{len(config.SEARCH_QUERIES)}]: {query}")
            print(f"{'='*60}")

            url = build_search_url(query)
            page.goto(url, wait_until="domcontentloaded")
            human_delay(config.PAGE_LOAD_DELAY, config.PAGE_LOAD_DELAY + 2)

            # Paginate through results (max 5 pages per query)
            for page_num in range(1, 6):
                print(f"\n--- Page {page_num} ---")
                process_search_results(page, applied_ids, applied_records, stats)

                if stats["applied"] >= config.MAX_APPLICATIONS_PER_RUN:
                    break

                if not go_to_next_page(page):
                    print("  No more pages.")
                    break

        browser.close()

    # Summary
    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"  Applied:  {stats['applied']}")
    print(f"  Skipped:  {stats['skipped']} (already applied)")
    print(f"  Failed:   {stats['failed']}")
    print(f"  Total logged: {len(applied_records)}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
