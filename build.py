#!/usr/bin/env python3
"""
build.py — Generate index.html from content.yaml
================================================
Usage:
    python3 build.py

Reads content.yaml in the same directory and writes a fresh index.html.
All site content lives in content.yaml — this script should rarely need editing
unless you want to change the page structure or styling.

Sections rendered (in order):
    Nav → Hero/About → Skills → Experience → Research → Publications → Contact → Footer
"""

import re
import sys
import argparse
from html import escape
from itertools import groupby
from pathlib import Path

import yaml


# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------

HERE      = Path(__file__).parent
YAML_FILE = HERE / "content.yaml"
OUT_FILE  = HERE / "index.html"


# ===========================================================================
# Utility helpers
# ===========================================================================

def e(text: object) -> str:
    """HTML-escape any value, converting it to a string first.

    Prevents XSS when user-supplied content is injected into the template.
    """
    return escape(str(text or ""), quote=False)


def bold_name(authors: str) -> str:
    """Convert **name** markers in an author string to <strong> tags.

    Example:
        "A. Smith, **S. Bhattacharya**, C. Jones"
        → "A. Smith, <strong>S. Bhattacharya</strong>, C. Jones"
    """
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(authors))


def data_tags(tags: str) -> str:
    """Return a data-tags HTML attribute string used by the JS publication filter."""
    return f' data-tags="{e(tags)}"' if tags else ' data-tags=""'


def render_icon_svg(path_d: str, *, size: int = 16, stroke: bool = True) -> str:
    """Render a minimal inline SVG icon.

    Args:
        path_d: The SVG <path> or <polyline> d-attribute content.
        size:   Width and height in pixels.
        stroke: If True, use stroke style; otherwise fill style.
    """
    attrs = (
        'fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"'
        if stroke
        else 'fill="currentColor"'
    )
    return (
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" {attrs}>'
        f"{path_d}</svg>"
    )


# ===========================================================================
# SVG icon constants (reused across sections)
# ===========================================================================

# These are raw SVG path strings inserted via render_icon_svg() or directly.
ICON_LINKEDIN = '<path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>'
ICON_SCHOLAR  = '<path d="M12 24a7 7 0 110-14 7 7 0 010 14zm0-24L0 9.5l4.838 3.94A8 8 0 0112 9a8 8 0 017.162 4.44L24 9.5z"/>'
ICON_GITHUB   = '<path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/>'
ICON_EMAIL    = '<path d="M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z"/>'
ICON_DOWNLOAD = '<path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'
ICON_BRIEFCASE= '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/>'
ICON_SEND     = '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>'
ICON_LOCATION = '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/>'
ICON_PHONE    = '<path d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07A19.5 19.5 0 013.07 11a19.79 19.79 0 01-3.07-8.67A2 2 0 012 .18h3a2 2 0 012 1.72c.127.96.361 1.903.7 2.81a2 2 0 01-.45 2.11L6.09 7.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0122 16.92z"/>'
ICON_CLOCK    = '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>'
ICON_EXTERNAL = '<path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'


# ===========================================================================
# Section builders
# Each function receives the relevant slice of YAML data and returns an HTML
# string for that section. Keep presentation logic here; keep data in YAML.
# ===========================================================================

def build_nav(profile: dict, social: dict) -> str:
    """Sticky frosted-glass navigation bar with mobile hamburger menu."""
    return f"""
  <nav class="nav" id="navbar">
    <div class="nav-inner">
      <a href="#about" class="nav-logo">sourav<span>.ai</span></a>
      <ul class="nav-links">
        <li><a href="#about">About</a></li>
        <li><a href="#skills">Skills</a></li>
        <li><a href="#experience">Experience</a></li>
        <li><a href="#education">Education</a></li>
        <li><a href="#research">Research</a></li>
        <li><a href="#publications">Publications</a></li>
        <li><a href="#contact" class="nav-cta">Contact</a></li>
      </ul>
      <button class="nav-hamburger" id="hamburger" aria-label="Toggle menu">
        <span></span><span></span><span></span>
      </button>
    </div>
    <div class="nav-mobile" id="navMobile">
      <a href="#about"        class="mobile-nav-link">About</a>
      <a href="#skills"       class="mobile-nav-link">Skills</a>
      <a href="#experience"   class="mobile-nav-link">Experience</a>
      <a href="#education"    class="mobile-nav-link">Education</a>
      <a href="#research"     class="mobile-nav-link">Research</a>
      <a href="#publications" class="mobile-nav-link">Publications</a>
      <a href="#contact"      class="mobile-nav-link">Contact</a>
    </div>
  </nav>"""


def build_hero(profile: dict, social: dict) -> str:
    """Hero / About section: photo, bio, stats, social links, and CTA buttons."""

    # --- Stats row -----------------------------------------------------------
    stats_html = "".join(
        f"""
            <div class="hero-stat">
              <span class="hero-stat-value">{e(s["value"])}</span>
              <span class="hero-stat-label">{e(s["label"])}</span>
            </div>"""
        for s in profile.get("stats", [])
    )

    # --- Social icon links ---------------------------------------------------
    social_links = []

    if url := social.get("linkedin"):
        social_links.append(
            f'<a href="{e(url)}" target="_blank" rel="noopener" class="social-link" title="LinkedIn">'
            f'<svg viewBox="0 0 24 24">{ICON_LINKEDIN}</svg></a>'
        )
    if url := social.get("scholar"):
        social_links.append(
            f'<a href="{e(url)}" target="_blank" rel="noopener" class="social-link" title="Google Scholar">'
            f'<svg viewBox="0 0 24 24">{ICON_SCHOLAR}</svg></a>'
        )
    if url := social.get("github"):
        social_links.append(
            f'<a href="{e(url)}" target="_blank" rel="noopener" class="social-link" title="GitHub">'
            f'<svg viewBox="0 0 24 24">{ICON_GITHUB}</svg></a>'
        )
    if addr := social.get("email"):
        social_links.append(
            f'<a href="mailto:{e(addr)}" class="social-link" title="Email">'
            f'<svg viewBox="0 0 24 24">{ICON_EMAIL}</svg></a>'
        )

    social_html = "\n            ".join(social_links)

    # --- Photo with graceful emoji fallback ----------------------------------
    photo = profile.get("photo", "photo.jpg")

    # --- CTA buttons ---------------------------------------------------------
    cta_primary   = profile.get("cta_primary",   {"href": "#contact", "label": "Get in Touch"})
    cta_secondary = profile.get("cta_secondary", {"href": "resume.pdf", "label": "Download CV"})

    return f"""
  <!-- ===================== HERO / ABOUT ===================== -->
  <section id="about">
    <div class="container">
      <div class="hero-grid">

        <!-- Left: text content -->
        <div>
          <p class="hero-eyebrow">&#128075; Hello, I'm</p>
          <h1 class="hero-name">
            {e(profile["name_main"])} <span>{e(profile["name_highlight"])}</span>
          </h1>
          <p class="hero-title">{e(profile["title"])}</p>
          <p class="hero-location">
            {render_icon_svg(ICON_LOCATION, size=13)}
            {e(profile["location"])}
          </p>

          <div class="hero-stats">{stats_html}
          </div>

          <p class="hero-bio">{e(profile["bio"])}</p>

          <div class="hero-actions">
            <a href="{e(cta_primary["href"])}" class="btn btn-primary">
              {render_icon_svg(ICON_BRIEFCASE, size=14)}
              {e(cta_primary["label"])}
            </a>
            <a href="{e(cta_secondary["href"])}" class="btn btn-outline" download>
              {render_icon_svg(ICON_DOWNLOAD, size=14)}
              {e(cta_secondary["label"])}
            </a>
          </div>

          <div class="hero-social">
            {social_html}
          </div>
        </div>

        <!-- Right: avatar photo -->
        <div class="hero-avatar">
          <img
            src="{e(photo)}"
            alt="{e(profile["name_main"])} {e(profile["name_highlight"])}"
            onerror="this.style.display='none';this.nextElementSibling.style.display='block';"
          />
          <!-- Shown only when photo.jpg is missing -->
          <span class="hero-avatar-placeholder" style="display:none">&#129489;&#8205;&#128300;</span>
        </div>

      </div>
    </div>
  </section>"""


def build_skills(skills: list) -> str:
    """Skills grid: one card per skill category with tag chips."""

    def render_card(skill: dict) -> str:
        tags_html = "".join(
            f'<span class="skill-tag">{e(tag)}</span>'
            for tag in skill.get("tags", [])
        )
        return f"""
        <div class="skill-card reveal">
          <p class="skill-card-category">{e(skill["category"])}</p>
          <h3>{e(skill["title"])}</h3>
          <div class="skill-tags">{tags_html}</div>
        </div>"""

    cards_html = "".join(render_card(s) for s in skills)

    return f"""
  <!-- ===================== SKILLS ===================== -->
  <section id="skills" class="section section--alt">
    <div class="container">
      <p class="section-label reveal">Expertise</p>
      <h2 class="section-title reveal">Skills &amp; Technologies</h2>
      <p class="section-desc reveal">Research domains, frameworks, and tools I work with.</p>
      <div class="skills-grid">{cards_html}
      </div>
    </div>
  </section>"""


def build_experience(companies: list) -> str:
    """Vertical timeline grouped by company.

    Each company block shows the employer name, location, and overall tenure,
    then lists individual positions as indented sub-entries beneath it.
    """

    def render_position(pos: dict) -> str:
        """Render a single role within a company."""
        bullets_html = "".join(f"<li>{e(b)}</li>" for b in pos.get("bullets", []))
        return f"""
            <div class="timeline-position">
              <div class="timeline-position-header">
                <span class="timeline-role">{e(pos["role"])}</span>
                <span class="timeline-position-period">{e(pos["period"])}</span>
              </div>
              <ul class="timeline-bullets">{bullets_html}</ul>
            </div>"""

    # Map company names to logo src (local path takes priority, fallback to clearbit)
    COMPANY_LOGOS = {
        "NatWest Group":     "logos/natwest.jpeg",
        "Samsung AI Center": "logos/samsung.png",
        "Nokia Bell Labs":   "logos/nokia.jpg",
        "Aalto University":  "logos/aalto.png",
    }

    def render_company(company: dict) -> str:
        """Render a company block with all its positions nested inside."""
        badge = '<span class="timeline-badge">Current</span>' if company.get("current") else ""
        positions_html = "".join(render_position(p) for p in company.get("positions", []))
        src = COMPANY_LOGOS.get(company["company"], "")
        logo_html = (
            f'<img class="timeline-company-logo" '
            f'src="{src}" '
            f'alt="{e(company["company"])} logo" loading="lazy" '
            f'onerror="this.style.display=\'none\'">'
            if src else ""
        )
        return f"""
        <div class="timeline-item reveal">
          <div class="timeline-dot"></div>
          <div class="timeline-meta">
            <span class="timeline-period">{e(company["period"])}</span>{badge}
          </div>
          <div class="timeline-company-header">
            {logo_html}
            <div>
              <p class="timeline-company-name">{e(company["company"])}</p>
              <p class="timeline-company-location">{e(company["location"])}</p>
            </div>
          </div>
          <div class="timeline-positions">{positions_html}
          </div>
        </div>"""

    items_html = "".join(render_company(c) for c in companies)

    return f"""
  <!-- ===================== EXPERIENCE ===================== -->
  <section id="experience" class="section">
    <div class="container">
      <p class="section-label reveal">Career</p>
      <h2 class="section-title reveal">Work Experience</h2>
      <p class="section-desc reveal">
        Over 12 years leading AI research and deploying products to millions of users.
      </p>
      <div class="timeline">{items_html}
      </div>
    </div>
  </section>"""


def build_research(items: list) -> str:
    """Research highlights: project cards with icon, description, and tech tags."""

    def render_card(r: dict) -> str:
        tags_html = "".join(
            f'<span class="tech-tag">{e(tag)}</span>'
            for tag in r.get("tags", [])
        )
        return f"""
        <div class="project-card reveal">
          <div class="project-icon">{r["icon"]}</div>
          <h3 class="project-title">{e(r["title"])}</h3>
          <p class="project-desc">{e(r["description"])}</p>
          <div class="project-tech">{tags_html}</div>
        </div>"""

    cards_html = "".join(render_card(r) for r in items)

    return f"""
  <!-- ===================== RESEARCH HIGHLIGHTS ===================== -->
  <section id="research" class="section">
    <div class="container">
      <p class="section-label reveal">Deployed AI</p>
      <h2 class="section-title reveal">Research Highlights</h2>
      <p class="section-desc reveal">
        Selected AI systems taken from research to production at scale.
      </p>
      <div class="projects-grid">{cards_html}
      </div>
    </div>
  </section>"""


def build_publications(pubs: list, scholar_url: str, stats: list = None) -> str:
    """Publications section with year grouping, search box, and topic filter buttons.

    Papers are sorted newest-first and grouped by year. The JS filter (in JS constant
    below) handles live search and topic filtering without a page reload.
    """
    total = len(pubs)

    # Pull citations and h-index from profile stats if available
    citations = next((s["value"] for s in (stats or []) if "citation" in s.get("label","").lower()), "")
    # h_index value is stored as "h-27"; strip the "h-" prefix for display as "h-index: 27"
    h_index_raw = next((s["value"] for s in (stats or []) if "h-index" in s.get("label","").lower()), "")
    h_index_num = h_index_raw.lstrip("h-") if h_index_raw else ""
    stats_str = ""
    if h_index_num: stats_str += f" h-index: {e(h_index_num)} &middot;"
    if citations:   stats_str += f" Citations: {e(citations)}"

    # Sort descending by year, then group
    sorted_pubs = sorted(pubs, key=lambda x: -int(x["year"]))

    def render_pub(pub: dict) -> str:
        """Render a single publication entry."""
        award_html = (
            f'<span class="pub-award">&#127942; {e(pub["award"])}</span>'
            if pub.get("award")
            else ""
        )
        return f"""
        <div class="pub-item"{data_tags(pub.get("tags", ""))}>
          <p class="pub-title">{e(pub["title"])}</p>
          <p class="pub-authors">{bold_name(pub["authors"])}</p>
          <div class="pub-meta">
            <span class="pub-venue">{e(pub["venue"])}</span>{award_html}
          </div>
        </div>"""

    def render_year_group(year: int, group_pubs) -> str:
        """Wrap a year's publications in a collapsible group div."""
        items_html = "".join(render_pub(p) for p in group_pubs)
        return f"""
      <div class="pub-year-group" data-year="{year}">
        <p class="pub-year-heading">{year}</p>
        <div class="pub-list">{items_html}
        </div>
      </div>"""

    groups_html = "".join(
        render_year_group(year, list(group))
        for year, group in groupby(sorted_pubs, key=lambda x: x["year"])
    )

    return f"""
  <!-- ===================== PUBLICATIONS ===================== -->
  <section id="publications" class="section section--alt">
    <div class="container">
      <p class="section-label reveal">Academia</p>
      <h2 class="section-title reveal">Publications</h2>
      <p class="section-desc reveal">
        {total} papers at premier ML, systems, and HCI venues.{stats_str}
      </p>

      <!-- Search + filter controls (wired up by JS below) -->
      <div class="pub-controls reveal">
        <input
          class="pub-search" type="search" id="pubSearch"
          placeholder="Search by title, venue, or co-author&hellip;"
        />
        <button class="pub-filter-btn active" data-filter="all">All</button>
        <button class="pub-filter-btn" data-filter="speech">Speech / Audio</button>
        <button class="pub-filter-btn" data-filter="vision">Vision / Diffusion</button>
        <button class="pub-filter-btn" data-filter="mobile">Mobile / IoT</button>
        <button class="pub-filter-btn" data-filter="llm">LLM / NLP</button>
        <span class="pub-count" id="pubCount">{total} papers</span>
      </div>

      <!-- Shown when no papers match the current filter/search -->
      <p class="pub-empty" id="pubEmpty">No papers match your search.</p>

      {groups_html}

      <a href="{e(scholar_url)}" target="_blank" rel="noopener" class="scholar-link reveal">
        {render_icon_svg(ICON_EXTERNAL, size=16)}
        View full profile on Google Scholar
      </a>
    </div>
  </section>"""


def build_education(items: list) -> str:
    """Education section: degree, institution, year, optional detail."""

    def render_item(item: dict) -> str:
        detail_html = f'<p class="edu-detail">{e(item["detail"])}</p>' if item.get("detail") else ""
        return f"""
        <div class="edu-item reveal">
          <div class="edu-year">{e(item.get("year", ""))}</div>
          <div class="edu-body">
            <p class="edu-degree">{e(item.get("degree", ""))}</p>
            <p class="edu-institution">{e(item.get("institution", ""))}<span class="edu-location"> · {e(item.get("location", ""))}</span></p>
            {detail_html}
          </div>
        </div>"""

    items_html = "".join(render_item(i) for i in items)

    return f"""
  <!-- ===================== EDUCATION ===================== -->
  <section id="education" class="section section--alt">
    <div class="container">
      <p class="section-label reveal">Academic Background</p>
      <h2 class="section-title reveal">Education</h2>
      <div class="edu-list">{items_html}
      </div>
    </div>
  </section>"""


def build_contact(contact: dict, social: dict) -> str:
    """Contact section: email, location, and social links."""

    def detail(icon_path: str, value: str, href: str = "") -> str:
        """Render a single contact detail row with icon, optionally as a link."""
        inner = (
            f'<a href="{e(href)}" target="_blank" rel="noopener">{e(value)}</a>'
            if href else e(value)
        )
        return f"""
          <div class="contact-detail">
            <svg viewBox="0 0 24 24">{icon_path}</svg>
            {inner}
          </div>"""

    ICON_LINKEDIN_STROKE = '<path d="M16 8a6 6 0 016 6v7h-4v-7a2 2 0 00-2-2 2 2 0 00-2 2v7h-4v-7a6 6 0 016-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>'
    ICON_SCHOLAR_STROKE  = '<path d="M12 14l9-5-9-5-9 5 9 5z"/><path d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z"/>'

    details_html = "".join([
        detail(ICON_EMAIL,           contact.get("email", ""),    href=f'mailto:{contact.get("email","")}'),
        detail(ICON_LOCATION,        contact.get("location", "")),
        detail(ICON_LINKEDIN_STROKE, "LinkedIn Profile",          href=social.get("linkedin", "")),
        detail(ICON_SCHOLAR_STROKE,  "Google Scholar Profile",    href=social.get("scholar", "")),
    ])

    return f"""
  <!-- ===================== CONTACT ===================== -->
  <section id="contact" class="section">
    <div class="container">
      <p class="section-label reveal">Get in Touch</p>
      <h2 class="section-title reveal">Contact Me</h2>
      <p class="section-desc reveal">
        Interested in collaboration, research partnerships, or just want to connect?
      </p>
      <div class="contact-info reveal">
        <h3>{e(contact.get("heading", ""))}</h3>
        <p>{e(contact.get("intro", ""))}</p>
        {details_html}
      </div>
    </div>
  </section>"""


def build_footer(profile: dict, social: dict) -> str:
    """Minimal footer with copyright, location, and quick links."""
    linkedin = social.get("linkedin", "#")
    scholar  = social.get("scholar",  "#")
    name     = f'{e(profile["name_main"])} {e(profile["name_highlight"])}'
    location = e(profile["location"])

    return f"""
  <footer class="footer">
    <div class="footer-inner">
      <p class="footer-copy">
        &copy; <span id="year"></span> {name} &middot; {location}
        &middot; Built with &hearts; and hosted on GitHub Pages.
      </p>
      <div class="footer-links">
        <a href="#about">Top</a>
        <a href="{e(linkedin)}" target="_blank" rel="noopener">LinkedIn</a>
        <a href="{e(scholar)}"  target="_blank" rel="noopener">Scholar</a>
      </div>
    </div>
  </footer>"""


# ===========================================================================
# Embedded CSS
# Kept here rather than in a separate file so the site deploys as a single
# self-contained index.html. Edit with care — the design is intentionally
# minimal and uses CSS custom properties for easy theming.
# ===========================================================================

CSS = """
    /* ---- Reset & base ---- */
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    /* ---- Design tokens ---- */
    :root {
      --color-bg:           #ffffff;
      --color-bg-subtle:    #f8f9fa;
      --color-border:       #e9ecef;
      --color-text:         #212529;
      --color-text-muted:   #6c757d;
      --color-accent:       #2563eb;
      --color-accent-light: #dbeafe;
      --color-accent-dark:  #1d4ed8;
      --font-sans:  'Inter', system-ui, sans-serif;
      --font-mono:  'JetBrains Mono', monospace;
      --radius-sm:  4px;
      --radius-md:  8px;
      --radius-lg:  16px;
      --shadow-sm:  0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
      --shadow-md:  0 4px 12px rgba(0,0,0,.08);
      --shadow-lg:  0 12px 32px rgba(0,0,0,.1);
      --transition: 220ms ease;
      --max-w:      920px;
    }

    html { scroll-behavior: smooth; }
    body {
      font-family: var(--font-sans);
      font-size: 16px;
      line-height: 1.7;
      color: var(--color-text);
      background: var(--color-bg);
      -webkit-font-smoothing: antialiased;
    }
    .container { max-width: var(--max-w); margin: 0 auto; padding: 0 24px; }
    .section { padding: 96px 0; }
    .section--alt { background: var(--color-bg-subtle); }
    .section-label {
      font-family: var(--font-mono);
      font-size: 12px; font-weight: 500;
      letter-spacing: .12em; text-transform: uppercase;
      color: var(--color-accent); margin-bottom: 12px;
    }
    .section-title  { font-size: clamp(24px,4vw,32px); font-weight: 700; margin-bottom: 16px; }
    .section-desc   { font-size: 17px; color: var(--color-text-muted); max-width: 580px; margin-bottom: 56px; }
    a { color: var(--color-accent); text-decoration: none; transition: color var(--transition); }
    a:hover { color: var(--color-accent-dark); }

    /* ---- Navigation ---- */
    .nav {
      position: fixed; top: 0; left: 0; right: 0; z-index: 100;
      background: rgba(255,255,255,.88);
      backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid transparent;
      transition: border-color var(--transition), box-shadow var(--transition);
    }
    .nav.scrolled { border-bottom-color: var(--color-border); box-shadow: var(--shadow-sm); }
    .nav-inner {
      max-width: var(--max-w); margin: 0 auto; padding: 0 24px;
      height: 64px; display: flex; align-items: center; justify-content: space-between;
    }
    .nav-logo { font-family: var(--font-mono); font-size: 15px; font-weight: 500; color: var(--color-text); }
    .nav-logo span { color: var(--color-accent); }
    .nav-links { display: flex; align-items: center; gap: 28px; list-style: none; }
    .nav-links a { font-size: 14px; font-weight: 500; color: var(--color-text-muted); }
    .nav-links a:hover { color: var(--color-text); }
    .nav-cta {
      font-size: 14px !important; font-weight: 600 !important;
      color: var(--color-accent) !important;
      border: 1.5px solid var(--color-accent) !important;
      padding: 6px 16px; border-radius: var(--radius-md);
      transition: background var(--transition), color var(--transition) !important;
    }
    .nav-cta:hover { background: var(--color-accent) !important; color: #fff !important; }
    .nav-hamburger {
      display: none; flex-direction: column; gap: 5px;
      cursor: pointer; padding: 4px; background: none; border: none;
    }
    .nav-hamburger span {
      display: block; width: 22px; height: 2px;
      background: var(--color-text); border-radius: 2px;
      transition: transform var(--transition), opacity var(--transition);
    }
    .nav-hamburger.open span:nth-child(1) { transform: translateY(7px) rotate(45deg); }
    .nav-hamburger.open span:nth-child(2) { opacity: 0; }
    .nav-hamburger.open span:nth-child(3) { transform: translateY(-7px) rotate(-45deg); }
    .nav-mobile {
      display: none; flex-direction: column; padding: 8px 24px 16px;
      border-top: 1px solid var(--color-border); background: rgba(255,255,255,.96);
    }
    .nav-mobile a {
      font-size: 15px; font-weight: 500; color: var(--color-text-muted);
      padding: 10px 0; border-bottom: 1px solid var(--color-border);
    }
    .nav-mobile a:last-child { border-bottom: none; }
    .nav-mobile.open { display: flex; }

    /* ---- Hero ---- */
    #about { padding-top: 140px; padding-bottom: 96px; }
    .hero-grid { display: grid; grid-template-columns: 1fr auto; gap: 48px; align-items: center; }
    .hero-eyebrow  { font-family: var(--font-mono); font-size: 14px; color: var(--color-accent); margin-bottom: 16px; }
    .hero-name     { font-size: clamp(36px,6vw,52px); font-weight: 700; line-height: 1.15; letter-spacing: -.02em; margin-bottom: 12px; }
    .hero-name span { color: var(--color-accent); }
    .hero-title    { font-size: 18px; font-weight: 500; color: var(--color-text-muted); margin-bottom: 8px; }
    .hero-location {
      font-family: var(--font-mono); font-size: 13px; color: var(--color-text-muted);
      margin-bottom: 22px; display: flex; align-items: center; gap: 6px;
    }
    .hero-stats    { display: flex; gap: 28px; margin-bottom: 24px; flex-wrap: wrap; }
    .hero-stat     { display: flex; flex-direction: column; gap: 2px; }
    .hero-stat-value { font-size: 22px; font-weight: 700; color: var(--color-accent); line-height: 1; }
    .hero-stat-label { font-size: 12px; color: var(--color-text-muted); }
    .hero-bio      { font-size: 15.5px; color: var(--color-text-muted); max-width: 540px; margin-bottom: 32px; line-height: 1.75; }
    .hero-actions  { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
    .btn {
      display: inline-flex; align-items: center; gap: 8px;
      font-size: 14px; font-weight: 600; padding: 10px 22px;
      border-radius: var(--radius-md); text-decoration: none;
      transition: all var(--transition); cursor: pointer; border: none;
    }
    .btn-primary { background: var(--color-accent); color: #fff; }
    .btn-primary:hover {
      background: var(--color-accent-dark); color: #fff;
      box-shadow: 0 4px 14px rgba(37,99,235,.35); transform: translateY(-1px);
    }
    .btn-outline { background: transparent; color: var(--color-text); border: 1.5px solid var(--color-border); }
    .btn-outline:hover { border-color: var(--color-accent); color: var(--color-accent); transform: translateY(-1px); }
    .hero-avatar {
      width: 225px; height: 225px; border-radius: 50%; overflow: hidden;
      border: 3px solid var(--color-border); flex-shrink: 0;
      background: var(--color-bg-subtle); display: flex; align-items: center; justify-content: center;
    }
    .hero-avatar img { width: 100%; height: 100%; object-fit: cover; }
    .hero-avatar-placeholder { font-size: 64px; line-height: 1; user-select: none; }
    .hero-social   { display: flex; gap: 12px; margin-top: 28px; }
    .social-link {
      display: inline-flex; align-items: center; justify-content: center;
      width: 38px; height: 38px; border-radius: var(--radius-md);
      border: 1.5px solid var(--color-border); color: var(--color-text-muted);
      transition: all var(--transition);
    }
    .social-link:hover {
      border-color: var(--color-accent); color: var(--color-accent);
      background: var(--color-accent-light); transform: translateY(-2px);
    }
    .social-link svg { width: 16px; height: 16px; fill: currentColor; }

    /* ---- Skills ---- */
    .skills-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px,1fr)); gap: 16px; }
    .skill-card {
      background: var(--color-bg); border: 1.5px solid var(--color-border);
      border-radius: var(--radius-md); padding: 20px; transition: all var(--transition);
    }
    .skill-card:hover { border-color: var(--color-accent); box-shadow: var(--shadow-md); transform: translateY(-2px); }
    .skill-card-category {
      font-size: 11px; font-weight: 600; letter-spacing: .1em;
      text-transform: uppercase; color: var(--color-accent); margin-bottom: 10px;
    }
    .skill-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 8px; }
    .skill-tags    { display: flex; flex-wrap: wrap; gap: 6px; }
    .skill-tag {
      font-family: var(--font-mono); font-size: 11px;
      background: var(--color-bg-subtle); border: 1px solid var(--color-border);
      color: var(--color-text-muted); padding: 2px 8px; border-radius: var(--radius-sm);
    }

    /* ---- Experience timeline ---- */
    .timeline { position: relative; padding-left: 28px; }
    .timeline::before {
      content: ''; position: absolute; left: 0; top: 8px; bottom: 8px;
      width: 2px; background: var(--color-border); border-radius: 2px;
    }
    /* Company block */
    .timeline-item { position: relative; padding-bottom: 48px; }
    .timeline-item:last-child { padding-bottom: 0; }
    .timeline-dot {
      position: absolute; left: -34px; top: 6px;
      width: 12px; height: 12px; border-radius: 50%;
      background: var(--color-accent); border: 2px solid var(--color-bg);
      box-shadow: 0 0 0 2px var(--color-accent);
    }
    .timeline-meta { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 4px; }
    .timeline-period { font-family: var(--font-mono); font-size: 12px; color: var(--color-text-muted); }
    .timeline-badge {
      font-size: 11px; font-weight: 600;
      background: var(--color-accent-light); color: var(--color-accent);
      padding: 2px 10px; border-radius: 999px;
    }
    /* Company header: logo + name/location */
    .timeline-company-header {
      display: flex; align-items: center; gap: 12px; margin-bottom: 14px;
    }
    .timeline-company-logo {
      width: 80px; height: 80px; object-fit: contain;
      border-radius: 8px; border: 1px solid var(--color-border);
      background: #fff; flex-shrink: 0;
    }
    .timeline-company-header > div { display: flex; flex-direction: column; }
    .timeline-company-name     { font-size: 18px; font-weight: 700; margin-bottom: 2px; }
    .timeline-company-location { font-size: 13px; color: var(--color-text-muted); }
    /* Positions container — left border ties roles to the company */
    .timeline-positions {
      display: flex; flex-direction: column; gap: 16px;
      border-left: 2px solid var(--color-accent-light);
      padding-left: 16px; margin-left: 4px;
    }
    /* Individual role within a company */
    .timeline-position { display: flex; flex-direction: column; gap: 6px; }
    .timeline-position-header {
      display: flex; align-items: baseline;
      justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }
    .timeline-role {
      font-size: 15px; font-weight: 600; color: var(--color-text);
    }
    .timeline-position-period {
      font-family: var(--font-mono); font-size: 11px;
      color: var(--color-text-muted); white-space: nowrap;
    }
    /* Bullet points */
    .timeline-bullets { list-style: none; padding: 0; display: flex; flex-direction: column; gap: 4px; margin-top: 2px; }
    .timeline-bullets li {
      font-size: 13.5px; color: var(--color-text-muted); line-height: 1.6;
      padding-left: 14px; position: relative;
    }
    .timeline-bullets li::before { content: '–'; position: absolute; left: 0; color: var(--color-accent); }

    /* ---- Education ---- */
    .edu-list { display: flex; flex-direction: column; gap: 24px; max-width: 720px; }
    .edu-item  { display: flex; gap: 24px; align-items: flex-start; }
    .edu-year  {
      font-family: var(--font-mono); font-size: 13px; color: var(--color-accent);
      font-weight: 600; white-space: nowrap; min-width: 40px; padding-top: 2px;
    }
    .edu-body  { display: flex; flex-direction: column; gap: 2px; }
    .edu-degree      { font-size: 16px; font-weight: 700; color: var(--color-text); }
    .edu-institution { font-size: 13.5px; color: var(--color-text-muted); }
    .edu-location    { color: var(--color-text-muted); }
    .edu-detail      { font-size: 13px; color: var(--color-text-muted); font-style: italic; margin-top: 2px; }

    /* ---- Research highlights ---- */
    .projects-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px,1fr)); gap: 24px; }
    .project-card {
      background: var(--color-bg); border: 1.5px solid var(--color-border);
      border-radius: var(--radius-lg); padding: 28px;
      display: flex; flex-direction: column; gap: 12px; transition: all var(--transition);
    }
    .project-card:hover { border-color: var(--color-accent); box-shadow: var(--shadow-lg); transform: translateY(-3px); }
    .project-icon  { font-size: 26px; line-height: 1; }
    .project-title { font-size: 16px; font-weight: 600; }
    .project-desc  { font-size: 14px; color: var(--color-text-muted); line-height: 1.65; flex: 1; }
    .project-tech  { display: flex; flex-wrap: wrap; gap: 6px; }
    .tech-tag {
      font-family: var(--font-mono); font-size: 11px; font-weight: 500;
      background: var(--color-accent-light); color: var(--color-accent);
      padding: 3px 9px; border-radius: var(--radius-sm);
    }

    /* ---- Publications ---- */
    .pub-controls { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 32px; }
    .pub-search {
      font-family: var(--font-sans); font-size: 14px;
      color: var(--color-text); background: var(--color-bg);
      border: 1.5px solid var(--color-border); border-radius: var(--radius-md);
      padding: 8px 14px; outline: none; flex: 1; min-width: 200px;
      transition: border-color var(--transition), box-shadow var(--transition);
    }
    .pub-search:focus { border-color: var(--color-accent); box-shadow: 0 0 0 3px rgba(37,99,235,.1); }
    .pub-filter-btn {
      font-family: var(--font-mono); font-size: 11px; font-weight: 600;
      padding: 6px 14px; border-radius: 999px;
      border: 1.5px solid var(--color-border); background: var(--color-bg);
      color: var(--color-text-muted); cursor: pointer; transition: all var(--transition); white-space: nowrap;
    }
    .pub-filter-btn:hover, .pub-filter-btn.active {
      background: var(--color-accent); border-color: var(--color-accent); color: #fff;
    }
    .pub-count { font-family: var(--font-mono); font-size: 12px; color: var(--color-text-muted); margin-left: auto; white-space: nowrap; }
    .pub-year-group { margin-bottom: 36px; }
    .pub-year-heading {
      font-family: var(--font-mono); font-size: 13px; font-weight: 600;
      color: var(--color-accent); letter-spacing: .06em;
      margin-bottom: 14px; padding-bottom: 8px;
      border-bottom: 1.5px solid var(--color-border);
    }
    .pub-list { display: flex; flex-direction: column; gap: 10px; }
    .pub-item {
      background: var(--color-bg); border: 1.5px solid var(--color-border);
      border-radius: var(--radius-md); padding: 16px 20px;
      border-left: 3px solid var(--color-accent); transition: all var(--transition);
    }
    .pub-item:hover { box-shadow: var(--shadow-md); transform: translateX(3px); }
    .pub-title   { font-size: 14px; font-weight: 600; margin-bottom: 4px; line-height: 1.5; }
    .pub-authors { font-size: 12.5px; color: var(--color-text-muted); margin-bottom: 8px; line-height: 1.5; }
    .pub-authors strong { color: var(--color-text); }
    .pub-meta    { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .pub-venue {
      display: inline-flex; align-items: center;
      font-family: var(--font-mono); font-size: 11px; font-weight: 600;
      background: var(--color-accent-light); color: var(--color-accent);
      padding: 2px 10px; border-radius: 999px;
    }
    .pub-award {
      display: inline-flex; align-items: center; gap: 4px;
      font-size: 11px; font-weight: 600;
      background: #fef3c7; color: #92400e;
      padding: 2px 10px; border-radius: 999px;
    }
    .pub-empty { font-size: 14px; color: var(--color-text-muted); padding: 32px 0; text-align: center; display: none; }
    .scholar-link { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 500; margin-top: 32px; }

    /* ---- Contact ---- */
    .contact-grid { display: grid; grid-template-columns: 1fr 1.4fr; gap: 64px; align-items: start; }
    .contact-info h3 { font-size: 20px; font-weight: 600; margin-bottom: 12px; }
    .contact-info p  { font-size: 15px; color: var(--color-text-muted); margin-bottom: 28px; }
    .contact-detail  { display: flex; align-items: center; gap: 10px; font-size: 14px; color: var(--color-text-muted); margin-bottom: 14px; }
    .contact-detail svg {
      width: 16px; height: 16px; flex-shrink: 0;
      fill: none; stroke: var(--color-accent); stroke-width: 2;
      stroke-linecap: round; stroke-linejoin: round;
    }
    .contact-form    { display: flex; flex-direction: column; gap: 18px; }
    .form-row        { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .form-group      { display: flex; flex-direction: column; gap: 6px; }
    .form-label      { font-size: 13px; font-weight: 500; }
    .form-input, .form-textarea {
      font-family: var(--font-sans); font-size: 14px;
      color: var(--color-text); background: var(--color-bg);
      border: 1.5px solid var(--color-border); border-radius: var(--radius-md);
      padding: 10px 14px; outline: none; resize: none;
      transition: border-color var(--transition), box-shadow var(--transition);
    }
    .form-input:focus, .form-textarea:focus { border-color: var(--color-accent); box-shadow: 0 0 0 3px rgba(37,99,235,.12); }
    .form-textarea   { min-height: 120px; }
    .form-status     { font-size: 13px; padding: 10px 14px; border-radius: var(--radius-md); display: none; }
    .form-status.success { background: #d1fae5; color: #065f46; display: block; }
    .form-status.error   { background: #fee2e2; color: #991b1b; display: block; }

    /* ---- Footer ---- */
    .footer { border-top: 1px solid var(--color-border); padding: 32px 0; }
    .footer-inner {
      max-width: var(--max-w); margin: 0 auto; padding: 0 24px;
      display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px;
    }
    .footer-copy  { font-size: 13px; color: var(--color-text-muted); }
    .footer-links { display: flex; gap: 20px; }
    .footer-links a { font-size: 13px; color: var(--color-text-muted); }
    .footer-links a:hover { color: var(--color-accent); }

    /* ---- Scroll-reveal animation ---- */
    .reveal { opacity: 0; transform: translateY(24px); transition: opacity 500ms ease, transform 500ms ease; }
    .reveal.visible { opacity: 1; transform: none; }

    /* ---- Responsive breakpoints ---- */
    @media (max-width: 768px) {
      .section { padding: 72px 0; }
      #about { padding-top: 112px; }
      .nav-links { display: none; }
      .nav-hamburger { display: flex; }
      .hero-grid { grid-template-columns: 1fr; text-align: center; }
      .hero-avatar { width: 150px; height: 150px; margin: 0 auto; order: -1; }
      .hero-bio { max-width: 100%; }
      .hero-actions, .hero-social, .hero-stats, .hero-location { justify-content: center; }
      .contact-grid { grid-template-columns: 1fr; gap: 40px; }
      .form-row { grid-template-columns: 1fr; }
      .footer-inner { flex-direction: column; text-align: center; }
    }
    @media (max-width: 480px) {
      .projects-grid { grid-template-columns: 1fr; }
      .skills-grid   { grid-template-columns: 1fr 1fr; }
    }
"""


# ===========================================================================
# Embedded JavaScript
# Inline JS keeps the site self-contained with no external dependencies.
# Three concerns are handled here:
#   1. Nav — scroll shadow + active-section highlight + mobile menu toggle
#   2. Scroll-reveal — IntersectionObserver fade-in for .reveal elements
#   3. Contact form — validation + Formspree submission
#   4. Publications — live search + topic filter
# ===========================================================================

JS = """
    // ---- Utility: current year in footer --------------------------------
    document.getElementById('year').textContent = new Date().getFullYear();

    // ---- Nav: frosted shadow on scroll ----------------------------------
    const navbar = document.getElementById('navbar');
    window.addEventListener('scroll', () => {
      navbar.classList.toggle('scrolled', window.scrollY > 10);
    }, { passive: true });

    // ---- Nav: mobile hamburger toggle -----------------------------------
    const hamburger = document.getElementById('hamburger');
    const navMobile = document.getElementById('navMobile');
    hamburger.addEventListener('click', () => {
      hamburger.classList.toggle('open');
      navMobile.classList.toggle('open');
    });
    // Close mobile menu when a link is tapped
    document.querySelectorAll('.mobile-nav-link').forEach(link => {
      link.addEventListener('click', () => {
        hamburger.classList.remove('open');
        navMobile.classList.remove('open');
      });
    });

    // ---- Nav: highlight active section link while scrolling -------------
    const sections = document.querySelectorAll('section[id]');
    const navItems = document.querySelectorAll('.nav-links a');
    const sectionObserver = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          navItems.forEach(a => {
            a.style.color = (a.getAttribute('href') === '#' + entry.target.id)
              ? 'var(--color-text)'
              : '';
          });
        }
      });
    }, { rootMargin: '-40% 0px -55% 0px' });
    sections.forEach(s => sectionObserver.observe(s));

    // ---- Scroll-reveal: fade-in elements with .reveal class -------------
    const revealObserver = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          revealObserver.unobserve(entry.target); // animate once only
        }
      });
    }, { threshold: 0.1 });
    document.querySelectorAll('.reveal').forEach((el, i) => {
      el.style.transitionDelay = (i % 4) * 60 + 'ms'; // stagger cards
      revealObserver.observe(el);
    });

    // ---- Publications: live search + topic filter -----------------------
    (function () {
      const pubItems  = Array.from(document.querySelectorAll('.pub-item'));
      const pubGroups = Array.from(document.querySelectorAll('.pub-year-group'));
      const countEl   = document.getElementById('pubCount');
      const emptyEl   = document.getElementById('pubEmpty');
      const searchEl  = document.getElementById('pubSearch');
      let activeFilter = 'all';

      function filterPubs() {
        const query = searchEl ? searchEl.value.toLowerCase().trim() : '';
        let visible = 0;

        pubItems.forEach(item => {
          const tags    = (item.dataset.tags || '').split(' ');
          const text    = item.textContent.toLowerCase();
          const matches =
            (activeFilter === 'all' || tags.includes(activeFilter)) &&
            (!query || text.includes(query));

          item.style.display = matches ? '' : 'none';
          if (matches) visible++;
        });

        // Hide year headings that have no visible papers
        pubGroups.forEach(grp => {
          const anyVisible = Array.from(grp.querySelectorAll('.pub-item'))
            .some(el => el.style.display !== 'none');
          grp.style.display = anyVisible ? '' : 'none';
        });

        if (countEl) countEl.textContent = visible + ' paper' + (visible !== 1 ? 's' : '');
        if (emptyEl) emptyEl.style.display = visible === 0 ? 'block' : 'none';
      }

      // Wire up filter buttons
      document.querySelectorAll('.pub-filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('.pub-filter-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          activeFilter = btn.dataset.filter;
          filterPubs();
        });
      });

      // Wire up search input
      if (searchEl) searchEl.addEventListener('input', filterPubs);
    })();
"""


# ===========================================================================
# Top-level page assembler
# ===========================================================================

def build(data: dict) -> str:
    """Assemble the complete HTML page from parsed YAML data.

    Args:
        data: The full parsed content.yaml dictionary.

    Returns:
        A complete, self-contained HTML string ready to write to index.html.
    """
    profile = data["profile"]
    social  = profile.get("social", {})
    site    = data.get("site", {})
    scholar = social.get("scholar", "#")

    page_title = site.get(
        "title",
        f'{profile["name_main"]} {profile["name_highlight"]}'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(page_title)}</title>
  <meta name="description" content="{e(site.get("description", ""))}" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <style>{CSS}</style>
</head>
<body>
{build_nav(profile, social)}
{build_hero(profile, social)}
{build_skills(data.get("skills", []))}
{build_experience(data.get("experience", []))}
{build_education(data.get("education", []))}
{build_research(data.get("research", []))}
{build_publications(data.get("publications", []), scholar, data.get("profile", {}).get("stats", []))}
{build_contact(data.get("contact", {}), social)}
{build_footer(profile, social)}
  <script>{JS}</script>
</body>
</html>"""


# ===========================================================================
# Google Scholar stats fetcher
# ===========================================================================

def fetch_scholar_stats(scholar_url: str) -> dict | None:
    """Fetch citation count, h-index, and i10-index from a Google Scholar profile.

    Uses only the Python standard library (urllib). Returns a dict with keys:
        citations, h_index, i10_index
    or None if the page could not be fetched or parsed.

    Google Scholar is fairly permissive with plain urllib requests; no API key
    is needed. Run this on your local machine — it will be blocked in some CI
    or sandboxed environments.
    """
    import urllib.request

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    try:
        req = urllib.request.Request(scholar_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception as ex:
        print(f"  WARNING: Could not fetch Scholar page — {ex}")
        return None

    # The stats table has cells with class "gsc_rsb_std".
    # Row order: All-time citations, Since-year citations, h-index, h-index since,
    #            i10-index, i10-index since.
    values = re.findall(r'<td[^>]*class="gsc_rsb_std"[^>]*>(\d+)<', html)
    if len(values) < 5:
        print(f"  WARNING: Scholar stats not found in page (got {len(values)} values). "
              "Google may have returned a CAPTCHA — try again later.")
        return None

    return {
        "citations": int(values[0]),   # all-time total citations
        "h_index":   int(values[2]),   # all-time h-index
        "i10_index": int(values[4]),   # all-time i10-index
    }


def update_stats_in_yaml(data: dict, stats: dict) -> bool:
    """Patch the profile.stats list in-place with live Scholar figures.

    Looks for stat entries whose label contains 'Citation' or 'h-index'
    (case-insensitive) and updates their value. Returns True if any
    values were changed.
    """
    changed = False
    for stat in data.get("profile", {}).get("stats", []):
        label = stat.get("label", "").lower()
        if "citation" in label:
            new_val = f'{stats["citations"]:,}+'
            if stat.get("value") != new_val:
                print(f"  Citations: {stat.get('value')} → {new_val}")
                stat["value"] = new_val
                changed = True
        elif "h-index" in label or "h index" in label:
            new_val = f'h-{stats["h_index"]}'
            if stat.get("value") != new_val:
                print(f"  h-index:   {stat.get('value')} → {new_val}")
                stat["value"] = new_val
                changed = True
    return changed


# ===========================================================================
# Entry point
# ===========================================================================

def main() -> None:
    """Read content.yaml, optionally refresh Scholar stats, then write index.html.

    Usage:
        python3 build.py                 # normal build
        python3 build.py --update-stats  # fetch live citations & h-index first
    """
    parser = argparse.ArgumentParser(description="Build index.html from content.yaml")
    parser.add_argument(
        "--update-stats",
        action="store_true",
        help="Fetch live citation count and h-index from Google Scholar before building",
    )
    args = parser.parse_args()

    if not YAML_FILE.exists():
        print(f"ERROR: {YAML_FILE} not found. Run this script from the same folder as content.yaml.")
        sys.exit(1)

    print(f"Reading  {YAML_FILE.name} ...")
    with open(YAML_FILE) as f:
        data = yaml.safe_load(f)

    # ---- Optionally refresh Scholar stats ----------------------------------
    if args.update_stats:
        scholar_url = data.get("profile", {}).get("social", {}).get("scholar", "")
        if not scholar_url:
            print("  WARNING: No scholar URL found in profile.social.scholar — skipping.")
        else:
            print(f"Fetching Scholar stats from:\n  {scholar_url}")
            stats = fetch_scholar_stats(scholar_url)
            if stats:
                print(f"  Raw values → citations: {stats['citations']}, "
                      f"h-index: {stats['h_index']}, i10-index: {stats['i10_index']}")
                changed = update_stats_in_yaml(data, stats)
                if changed:
                    # Write updated stats back to content.yaml so they persist
                    with open(YAML_FILE, "w") as f:
                        yaml.dump(data, f, allow_unicode=True, sort_keys=False, default_flow_style=False)
                    print(f"  Saved updated stats to {YAML_FILE.name}")
                else:
                    print("  Stats are already up to date.")

    # ---- Build HTML --------------------------------------------------------
    print("Building HTML ...")
    html = build(data)

    with open(OUT_FILE, "w") as f:
        f.write(html)

    size  = OUT_FILE.stat().st_size
    npubs = len(data.get("publications", []))
    print(f"Done!    {OUT_FILE.name}  ({size:,} bytes, {npubs} publications)")


if __name__ == "__main__":
    main()
