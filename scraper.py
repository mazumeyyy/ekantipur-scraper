"""
scraper.py — ekantipur.com Data Extraction
Audio Bee — Data Extraction Intern Assessment

Extracts:
  - Top 5 entertainment news articles (title, image_url, category, author)
  - Cartoon of the Day (title, image_url, author)
"""

import json
import sys
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# ─────────────────────────────────────────────────────────────────────────────
# TASK 1 — Entertainment News
# ─────────────────────────────────────────────────────────────────────────────

def scrape_entertainment(page) -> list[dict]:
    """
    Navigate to the Entertainment section and extract the top 5 articles.

    Confirmed DOM structure (via DevTools inspection):
      div.category-inner-wrapper          <- card root
        div.category-image
          img.loaded  (src=full URL)      <- thumbnail
        div.category-description
          h2 > a                          <- title (no classes on h2/a)
          div.author-name > a             <- author name + profile link
    """

    articles = []

    print("\n── Task 1: Entertainment News ──────────────────────────────")
    print("[info] Navigating to https://ekantipur.com/entertainment")

    try:
        page.goto(
            "https://ekantipur.com/entertainment",
            wait_until="domcontentloaded",
            timeout=30_000,
        )
    except PlaywrightTimeoutError:
        print("[warn] Page load timed out — continuing with what loaded")

    # Wait for article cards to appear
    try:
        page.wait_for_selector("div.category-inner-wrapper", timeout=15_000)
        print("[info] Article cards found")
    except PlaywrightTimeoutError:
        print("[warn] Timed out waiting for article cards")
        return articles

    # Scroll down to ensure all images are loaded
    page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
    page.wait_for_timeout(1_500)

    # Grab all article cards
    cards = page.query_selector_all("div.category-inner-wrapper")
    print(f"[info] Found {len(cards)} article card(s) — extracting top 5")

    for i, card in enumerate(cards[:5]):
        article = {
            "title": None,
            "image_url": None,
            "category": None,
            "author": None,
        }

        # ── Title ─────────────────────────────────────────────────────────
        # Confirmed: div.category-description > h2 > a (no classes)
        try:
            title_el = card.query_selector("div.category-description h2 a")
            if title_el:
                article["title"] = title_el.text_content().strip()
        except Exception as e:
            print(f"  [warn] Card {i+1}: could not extract title — {e}", file=sys.stderr)

        # ── Image URL ─────────────────────────────────────────────────────
        # Confirmed: div.category-image > img.loaded  (uses src, no data-src)
        try:
            img_el = card.query_selector("div.category-image img")
            if img_el:
                article["image_url"] = img_el.get_attribute("src")
        except Exception as e:
            print(f"  [warn] Card {i+1}: could not extract image — {e}", file=sys.stderr)

        # ── Category ──────────────────────────────────────────────────────
        # DevTools inspection found no dedicated category label element on
        # article cards. We are on the entertainment section, so we use
        # "मनोरञ्जन" as the category. Avoid broad selectors like
        # [class*='category'] — they match div.category-description and
        # pull the entire card text content.
        article["category"] = "मनोरञ्जन"

        # ── Author ────────────────────────────────────────────────────────
        # Confirmed: div.author-name > a  (contains author display name)
        try:
            author_el = card.query_selector("div.author-name a")
            if author_el:
                article["author"] = author_el.text_content().strip()
        except Exception as e:
            print(f"  [warn] Card {i+1}: could not extract author — {e}", file=sys.stderr)

        articles.append(article)
        print(f"  [{i+1}] {(article['title'] or 'no title')[:65]}")
        print(f"       image : {article['image_url'] or 'NOT FOUND'}")
        print(f"       author: {article['author'] or 'null'}")

    return articles


# ─────────────────────────────────────────────────────────────────────────────
# TASK 2 — Cartoon of the Day
# ─────────────────────────────────────────────────────────────────────────────

def _parse_cartoon_description_line(line: str) -> tuple[str | None, str | None]:
    """Parse div.cartoon-description > p (e.g. 'गजब छ बा! -' or 'गजब छ बा! - अविन')."""
    line = line.strip()
    if not line:
        return None, None
    if " - " in line:
        title, author = line.split(" - ", 1)
        title = title.strip() or None
        author = author.strip() or None
    else:
        title, author = line, None
    if title and not author:
        if title.endswith(" -"):
            title = title[:-2].strip() or title
        elif title.endswith("-"):
            title = title[:-1].strip() or title
    return title, author


def scrape_cartoon(page) -> dict:
    """
    Extract the Cartoon of the Day from https://ekantipur.com/cartoon.

    Confirmed DOM (via DevTools):
      div.cartoon-wrapper              <- first card = latest cartoon
        div.cartoon-image > img        <- image_url
        div.cartoon-description > p    <- "title -" or "title - author"
    """

    cartoon = {
        "title": None,
        "image_url": None,
        "author": None,
    }

    print("\n── Task 2: Cartoon of the Day ──────────────────────────────")
    print("[info] Navigating to https://ekantipur.com/cartoon")

    try:
        page.goto(
            "https://ekantipur.com/cartoon",
            wait_until="domcontentloaded",
            timeout=30_000,
        )
    except PlaywrightTimeoutError:
        print("[warn] Cartoon page timed out — continuing with what loaded")

    try:
        page.wait_for_selector("div.cartoon-wrapper", timeout=15_000)
    except PlaywrightTimeoutError:
        print("[warn] Timed out waiting for cartoon cards", file=sys.stderr)
        return cartoon

    page.wait_for_timeout(1_000)

    card = page.query_selector("div.cartoon-wrapper")
    if card is None:
        print("[warn] No cartoon card found", file=sys.stderr)
        return cartoon

    try:
        img_el = card.query_selector("div.cartoon-image img")
        if img_el:
            cartoon["image_url"] = img_el.get_attribute("src")
    except Exception as e:
        print(f"[warn] Cartoon image error: {e}", file=sys.stderr)

    try:
        desc_el = card.query_selector("div.cartoon-description > p")
        if desc_el:
            cartoon["title"], cartoon["author"] = _parse_cartoon_description_line(
                desc_el.text_content() or ""
            )
        else:
            img_el = card.query_selector("div.cartoon-image img")
            if img_el:
                alt = (img_el.get_attribute("alt") or "").strip()
                if alt:
                    cartoon["title"] = alt
    except Exception as e:
        print(f"[warn] Cartoon title/author error: {e}", file=sys.stderr)

    print(f"  title : {cartoon['title'] or 'NOT FOUND'}")
    print(f"  image : {cartoon['image_url'] or 'NOT FOUND'}")
    print(f"  author: {cartoon['author'] or 'null'}")

    return cartoon


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # Run both tasks
        entertainment_news = scrape_entertainment(page)
        cartoon_of_the_day = scrape_cartoon(page)

        browser.close()

        # Build final output matching the required schema exactly
        output = {
            "entertainment_news": entertainment_news,
            "cartoon_of_the_day": cartoon_of_the_day,
        }

        # Save — ensure_ascii=False preserves Devanagari script correctly
        with open("output.json", "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print("\n════════════════════════════════════════════════════════════")
        print("✓ output.json saved")
        print("════════════════════════════════════════════════════════════")
        print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
