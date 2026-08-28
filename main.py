import sys
import time
from typing import List, Dict, Optional

from src.config import (
    DRY_RUN,
    HEADLESS_MODE,
    MAX_APPLICATIONS_PER_DAY,
    SEARCH_QUERIES,
    PREFERRED_LOCATIONS,
)
from src.bot import JobBot
from src.resume_manager import ResumeManager
from src.llm_engine import LLMEngine
from src.logger import JobLogger
from src.utils import human_sleep


def choose_resume(llm: Optional[LLMEngine], resumes: ResumeManager, description: str, title: str):
    """Select best resume for job. Returns (resume_name, match_score, confidence)"""
    available = resumes.list_available_resumes()
    
    if not available:
        return None, 0, 0.0
    
    if len(available) == 1:
        return available[0], 0, 1.0
    
    if llm:
        try:
            all_resumes = resumes.get_all_resumes()
            match = llm.select_best_resume(
                job_description=description or title,
                resumes=all_resumes,
                job_title=title
            )
            return match["selected_resume"], match.get("match_score", 0), match.get("confidence", 0.0)
        except Exception as e:
            print(f"LLM selection failed: {e}")
    
    return available[0], 0, 0.0


def apply_with_bot(bot, url: str, resume_path: str):
    """Apply to job using bot's apply method."""
    return bot.apply_to_job(url, resume_path)


def scrape_job_urls_with_bot(bot, keyword: str = "Python Developer", max_urls: int = 50) -> List[str]:
    """Scrape job URLs from LinkedIn search results."""
    from urllib.parse import quote_plus

    page = getattr(bot, "page", None)
    if page is None:
        return []

    try:
        # Build a direct search URL with Easy Apply filter enabled
        q = quote_plus(keyword)
        loc = quote_plus(keyword if not PREFERRED_LOCATIONS else PREFERRED_LOCATIONS[0])
        search_url = f"https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}&f_AL=true"
        page.goto(search_url, wait_until="domcontentloaded")
        human_sleep(1, 2)

        # Scroll to load more results
        for _ in range(4):
            try:
                page.evaluate("window.scrollBy(0, window.innerHeight);")
            except Exception:
                pass
            human_sleep(0.5, 1)

        # Try several link selectors to be robust against DOM changes
        candidate_selectors = [
            "a.job-card-container__link",
            "a.base-card__full-link",
            "a.result-card__full-card-link",
            "a[href*='/jobs/view/']",
        ]

        urls = []
        for sel in candidate_selectors:
            try:
                elems = page.locator(sel).all()
            except Exception:
                elems = []
            for el in elems:
                try:
                    href = el.get_attribute("href")
                    if not href:
                        continue
                    clean = href.split("?")[0]
                    if not clean.startswith("http"):
                        clean = f"https://www.linkedin.com{clean}"
                    urls.append(clean)
                    if len(urls) >= max_urls:
                        break
                except Exception:
                    continue
            if len(urls) >= max_urls:
                break

        # Unique preserve order
        seen = set()
        unique = []
        for u in urls:
            if u not in seen:
                seen.add(u)
                unique.append(u)
            if len(unique) >= max_urls:
                break

        if not unique:
            # Save diagnostic HTML snapshot for inspection
            try:
                ts = int(time.time())
                html_path = f"data/logs/no_jobs_{ts}.html"
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(page.content())
                print(f" Saved page HTML for inspection: {html_path}")
            except Exception:
                pass

        return unique
    except Exception:
        return []


def main(max_jobs: int = 10):
    print("\n" + "=" * 60)
    print("LinkedIn Job Application Bot")
    print("=" * 60)

    resumes = ResumeManager()
    
    try:
        llm = LLMEngine()
    except Exception as e:
        print(f"Warning: LLM engine not available: {e}")
        llm = None
    
    logger = JobLogger()
    
    bot = JobBot(headless=HEADLESS_MODE)
    bot.start_browser()
    human_sleep(0.5, 1)

    try:
        # choose search query & location
        keyword = SEARCH_QUERIES[0] if SEARCH_QUERIES else "Python Developer"
        location = PREFERRED_LOCATIONS[0] if PREFERRED_LOCATIONS else "India"

        print(f"\nScraping jobs for: {keyword} in {location}")
        job_urls = scrape_job_urls_with_bot(bot, keyword=keyword, max_urls=max_jobs)
        
        if not job_urls:
            print("No job URLs found.")
            if not HEADLESS_MODE:
                try:
                    page = getattr(bot, "page", None)
                    if page:
                        ts = int(time.time())
                        path = f"data/logs/no_jobs_{ts}.png"
                        page.screenshot(path=path, full_page=True)
                        print(f"Screenshot saved: {path}")
                except Exception:
                    pass

                try:
                    resp = input("Type 'r' to retry after logging in, or press Enter to exit: ")
                    if resp.strip().lower() == 'r':
                        print("Retrying...")
                        job_urls = scrape_job_urls_with_bot(bot, keyword=keyword, max_urls=max_jobs)
                        if not job_urls:
                            print("Still no jobs found. Exiting.")
                            return
                    else:
                        return
                except KeyboardInterrupt:
                    print("\nExiting.")
                    return
            else:
                return

        print(f"Found {len(job_urls)} jobs (processing up to {max_jobs})")

        applied_count = 0
        for idx, url in enumerate(job_urls[:max_jobs], start=1):
            print("\n" + "-" * 60)
            print(f"Job {idx}/{min(len(job_urls), max_jobs)}")
            print(url)
            # load job page & try to extract useful info
            page = getattr(bot, "page", None)
            title = "Unknown"
            company = "Unknown"
            description = ""
            if page is not None:
                try:
                    page.goto(url, timeout=60000)
                    human_sleep(1, 2)
                    
                    # Try multiple selectors for title/company/description to avoid 'Unknown'
                    t_selectors = [
                        ".job-details-jobs-unified-top-card__job-title h1 a",  # Specific: h1 > a inside job title div
                        "h1.t-24.t-bold a",  # Class-based match for h1 > a
                        ".job-details-jobs-unified-top-card__job-title h1",  # Fallback: just the h1
                        "h1",  # Any h1 tag (usually job title)
                        ".topcard__title",
                        "h1.top-card-layout__title",
                    ]
                    c_selectors = [
                        ".job-details-jobs-unified-top-card__company-name a",  # Specific: a inside company name div
                        "div.job-details-jobs-unified-top-card__company-name a",  # More specific version
                        ".topcard__org-name-link",
                        "a[data-tracking-control-name='public_jobs_topcard-org-name']",
                        "a[href*='/company/']",  # Any company link
                    ]
                    d_selectors = [
                        ".jobs-description__content",
                        ".jobs-description-content__text",
                        "div.jobs-description",
                        "article.jobs-description",
                        ".description__text",
                        ".description",
                    ]

                    for sel in t_selectors:
                        try:
                            loc = page.locator(sel)
                            if loc.count() > 0:
                                text = loc.first.inner_text().strip()
                                if text:
                                    title = text
                                    break
                        except Exception:
                            continue

                    for sel in c_selectors:
                        try:
                            loc = page.locator(sel)
                            if loc.count() > 0:
                                text = loc.first.inner_text().strip()
                                if text:
                                    company = text
                                    break
                        except Exception:
                            continue

                    for sel in d_selectors:
                        try:
                            loc = page.locator(sel)
                            if loc.count() > 0:
                                description = loc.first.inner_text().strip()
                                break
                        except Exception:
                            continue
                except Exception as e:
                    print(f"Could not load page: {e}")

            selected_resume, score, confidence = choose_resume(llm, resumes, description, title)
            if not selected_resume:
                print("No resume available, skipping.")
                continue

            resume_path = resumes.get_resume_path(selected_resume)
            if not resume_path:
                print(f"Resume path missing for {selected_resume}, skipping.")
                continue
            
            print(f"Using resume: {selected_resume} -> {resume_path}")

            if DRY_RUN:
                print("DRY RUN - not submitting.")
                result = "DRY_RUN"
                success = True
            else:
                print("Applying...")
                result = apply_with_bot(bot, url, resume_path)
                # Check if actually succeeded (not just returned a string)
                success = result == "Success" if isinstance(result, str) else bool(result)

            # Determine status from result
            if success:
                status = "Success"
            elif result == "Skipped" or "Skipped" in str(result):
                status = "Skipped"
            else:
                status = "Failed"
                
            logger.log_application(
                job_title=title,
                company=company,
                platform="LinkedIn",
                resume_used=selected_resume,
                match_score=score,
                confidence=confidence,
                status=status,
                location=location,
                application_url=url,
                notes=str(result)[:1000] if result else ""
            )

            if success:
                applied_count += 1
                human_sleep(0.3, 0.6)
            
            today_count = logger.get_today_count()
            if today_count >= MAX_APPLICATIONS_PER_DAY:
                print(f"\nReached daily limit ({today_count}/{MAX_APPLICATIONS_PER_DAY}). Stopping.")
                break

        print("\n" + "=" * 60)
        print(f"Applied to {applied_count} jobs this session")
        stats = logger.get_statistics()
        print("Statistics:", stats)

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    except Exception as e:
        print(f"Error in main loop: {e}")
    finally:
        if bot:
            bot.close()
        logger.close()

    print("\nDone. Check data/job_tracker.xlsx for details.")


if __name__ == "__main__":
    main(max_jobs=10)