#!/usr/bin/env python3
"""Generate print.html: one large, print-ready HTML document for The Regulated Pulse."""

from pathlib import Path
import html
import re

ROOT = Path('.')
INDEX_HTML = (ROOT / 'index.html').read_text(encoding='utf-8')

POSTS = [
    ('post-farmer', '“Equity is the Only Acceptable Goal”', 'The Enduring Legacy of Paul Farmer', 'History & Policy', 'November 2026 · 6 min read', '2026-11-26'),
    ('post-battlefield', 'Beyond the Battlefield', 'The Toll of PTSD and the Fight to Improve Veteran Mental Health', 'History & Policy', 'November 2026 · 7 min read', '2026-11-07'),
    ('post-art-cure', 'The Fifth Pillar: Why the Arts Belong in Clinical Care', 'How arts engagement can improve patient outcomes', 'Health & Wellbeing', 'October 2026 · 5 min read', '2026-10-25'),
    ('post-pain-brokers', 'The Pain Brokers', 'Defective healthcare technology and legal corruption', 'Health & Wellbeing', 'July 2026 · 6 min read', '2026-07-30'),
    ('post-malpractice', 'State Medical Malpractice Laws Comparison', 'Texas and Arizona', 'Law & Policy', 'July 2026 · 5 min read', '2026-07-01'),
    ('post-cdc-interview', 'From Anatomy Labs to Biosafety Laws', 'An Interview with CDC Attorney Taylor Revenew', 'Interview', 'July 2026 · 5 min read', '2026-07-01'),
    ('post-book-recs', 'Book Recommendations', 'My top 10 heathcare reads', 'Health & Wellbeing', 'June 2026 · 5 min read', '2026-06-01'),
    ('post-compassion', 'The Case for Compassionate Care', 'The medical necessity of compassionate care', 'Health & Wellbeing', 'June 2026 · 7 min read', '2026-06-01'),
    ('post-migration', 'Healing Without Borders', 'Bridging gaps in migrant health through innovation and policy', 'History & Policy', 'June 2026 · 8 min read', '2026-06-01'),
    ('post-na', '"If You Knew the Conditions"', 'The evolution of Native American health care', 'History & Policy', 'June 2026 · 7 min read', '2026-06-01'),
    ('post-giant-leap', 'A Giant Leap: Trust and Oversight in Healthcare AI', 'How AI will transform healthcare', 'AI & Tech', 'June 2026 · 7 min read', '2026-06-01'),
    ('post-ai', 'Beyond Compliance: The Intersection of AI, Inclusive UI/UX, and Digital Rights', 'How we build ethical, inclusive design', 'AI & Tech', 'June 2026 · 6 min read', '2026-06-01'),
    ('post-med-ed', 'The State of Medical Education', 'Medical knowledge doubles every few months', 'History & Policy', 'June 2026 · 2 min read', '2026-06-01'),
    ('post-epic', 'Stifled Innovation', 'The Cost of Monopolized Electronic Health Records', 'Law & Policy', 'June 2026 · 2 min read', '2026-06-01'),
    ('post-quote-spotlight', 'Quote Spotlight', 'Any sufficiently advanced technology is indistinguishable from magic.', 'AI & Tech', 'June 2026 · 1 min read', '2026-06-01'),
]

EPISODE_IDS = ['ep8', 'ep7', 'ep6', 'ep5', 'ep4', 'ep3', 'ep2', 'ep1']


def strip_tag_blocks(fragment: str, tag: str, attr_pattern: str = '') -> str:
    """Remove balanced <tag ...>...</tag> blocks matching attr_pattern."""
    open_re = re.compile(rf'<{tag}\b[^>]*{attr_pattern}[^>]*>', re.I | re.S)
    tag_re = re.compile(rf'</?{tag}\b[^>]*>', re.I)
    while True:
        m = open_re.search(fragment)
        if not m:
            break
        start = m.start()
        depth = 0
        pos = start
        end = None
        for tm in tag_re.finditer(fragment, start):
            tok = tm.group(0)
            if tok.startswith('</'):
                depth -= 1
                if depth == 0:
                    end = tm.end()
                    break
            elif not tok.endswith('/>'):
                depth += 1
        if end is None:
            fragment = fragment[:start] + fragment[m.end():]
        else:
            fragment = fragment[:start] + fragment[end:]
    return fragment


def extract_article(pid: str) -> str:
    m = re.search(rf'<article id="{re.escape(pid)}-container"[^>]*>(.*?)</article>', INDEX_HTML, re.S)
    if not m:
        return ''
    inner = m.group(1)
    cut = inner.find('<div class="mt-16 rounded-2xl')
    if cut != -1:
        inner = inner[:cut]
    inner = strip_tag_blocks(inner, 'div', r'class="[^"]*\baudio-player\b[^"]*"')
    inner = strip_tag_blocks(inner, 'div', r'class="[^"]*\bshare-bar\b[^"]*"')
    inner = strip_tag_blocks(inner, 'button', '')
    inner = strip_tag_blocks(inner, 'form', '')
    return inner.strip()


def extract_episode(ep_id: str) -> str:
    m = re.search(rf'<article id="podcast-{re.escape(ep_id)}-container"[^>]*>(.*?)</article>', INDEX_HTML, re.S)
    if not m:
        return ''
    inner = m.group(1)
    inner = strip_tag_blocks(inner, 'div', r'aria-label="Episode [^"]*video player"')
    inner = strip_tag_blocks(inner, 'div', r'class="[^"]*\bepisode-listen-links\b[^"]*"')
    inner = strip_tag_blocks(inner, 'button', '')
    return inner.strip()


def extract_section(sec_id: str) -> str:
    m = re.search(rf'<section id="{re.escape(sec_id)}"[^>]*>(.*?)</section>', INDEX_HTML, re.S)
    if not m:
        return ''
    inner = m.group(1)
    if sec_id == 'section-faq':
        inner = strip_tag_blocks(inner, 'div', r'id="faq-filter-tags"')
        # Convert FAQ accordion buttons into clean headings
        inner = re.sub(
            r'<button[^>]*class="[^"]*faq-trigger[^"]*"[^>]*>(.*?)</button>',
            lambda bm: '<h3 class="faq-question">' + re.sub(r'<svg\b.*?</svg>', '', bm.group(1), flags=re.S).strip() + '</h3>',
            inner,
            flags=re.S,
        )
    return inner.strip()


articles_html = []
toc_articles = []
for pid, title, subtitle, cat, meta, _date in POSTS:
    body = extract_article(pid)
    if not body:
        continue
    toc_articles.append(
        f'<li><a href="#{pid}">{html.escape(title)}</a> '
        f'<span class="toc-meta">({html.escape(cat)} · {html.escape(meta)})</span></li>'
    )
    articles_html.append(
        f'<article id="{pid}" class="print-article">\n'
        f'  <div class="section-kicker">{html.escape(cat)}</div>\n'
        f'  {body}\n'
        f'</article>'
    )

episodes_html = []
toc_episodes = []
for ep_id in EPISODE_IDS:
    body = extract_episode(ep_id)
    if not body:
        continue
    title_m = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
    ep_title = re.sub(r'<[^>]+>', '', title_m.group(1)).strip() if title_m else ep_id.upper()
    toc_episodes.append(f'<li><a href="#podcast-{ep_id}">{html.escape(ep_title)}</a></li>')
    episodes_html.append(
        f'<article id="podcast-{ep_id}" class="print-episode">\n'
        f'  {body}\n'
        f'</article>'
    )

major_html = extract_section('section-major')
faq_html = extract_section('section-faq')
about_html = extract_section('section-about')

doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>The Regulated Pulse — Complete Printable Edition</title>
    <meta name="description" content="Complete printable edition of The Regulated Pulse: all blog articles, podcast episode guides, My Major, FAQ, and About Me.">
    <link rel="stylesheet" href="./fonts/fonts.css">
    <style>
        :root {{
            --ink: #0f172a;
            --ink-body: #1e293b;
            --ink-muted: #475569;
            --border: #cbd5e1;
            --surface-soft: #f8fafc;
            --accent: #1d4ed8;
        }}
        * {{ box-sizing: border-box; }}
        html {{ font-size: 16px; }}
        body {{
            margin: 0;
            background: #ffffff;
            color: var(--ink);
            font-family: 'Source Serif 4', Georgia, serif;
            line-height: 1.65;
        }}
        a {{
            color: var(--accent);
            text-decoration: underline;
            word-break: break-word;
        }}
        img {{
            max-width: 100%;
            height: auto;
            border-radius: 4px;
        }}
        .print-toolbar {{
            position: sticky;
            top: 0;
            z-index: 50;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding: 0.85rem 1.5rem;
            background: #f8fafc;
            border-bottom: 1px solid var(--border);
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.875rem;
        }}
        .print-toolbar-actions {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}
        .print-btn {{
            background: var(--accent);
            color: #ffffff;
            border: 0;
            border-radius: 0.375rem;
            padding: 0.5rem 1rem;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.85rem;
            font-weight: 600;
            cursor: pointer;
        }}
        .print-btn:hover {{ background: #1e40af; }}
        .back-link {{
            color: var(--ink-body);
            text-decoration: none;
            font-weight: 600;
        }}
        .back-link:hover {{ color: var(--accent); }}
        .doc-container {{
            max-width: 820px;
            margin: 0 auto;
            padding: 2.5rem 2rem 4rem;
        }}
        .cover-header {{
            border-top: 4px solid var(--accent);
            border-bottom: 1px solid var(--border);
            padding: 2rem 0;
            margin-bottom: 2.25rem;
        }}
        .cover-brand {{
            display: flex;
            align-items: center;
            gap: 0.85rem;
            margin-bottom: 0.75rem;
        }}
        .cover-title {{
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 2.35rem;
            font-weight: 700;
            line-height: 1.1;
            margin: 0;
            color: var(--ink);
        }}
        .cover-subtitle {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.85rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            color: var(--accent);
            margin: 0 0 0.75rem;
        }}
        .cover-lead {{
            font-size: 1.08rem;
            color: var(--ink-body);
            margin: 0 0 0.75rem;
        }}
        .cover-meta {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.82rem;
            color: var(--ink-muted);
            margin: 0;
        }}
        .toc-section {{
            margin-bottom: 3rem;
            padding: 1.25rem 1.5rem;
            background: var(--surface-soft);
            border: 1px solid var(--border);
            border-radius: 6px;
        }}
        .toc-section h2 {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1.1rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin: 0 0 1rem;
            color: var(--ink);
        }}
        .toc-section h3 {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.9rem;
            margin: 1rem 0 0.4rem;
            color: var(--accent);
        }}
        .toc-section ol, .toc-section ul {{
            margin: 0 0 0.5rem;
            padding-left: 1.35rem;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.88rem;
            line-height: 1.6;
        }}
        .toc-meta {{
            color: var(--ink-muted);
            font-size: 0.8rem;
        }}
        .part-banner {{
            margin: 3rem 0 1.75rem;
            padding-bottom: 0.5rem;
            border-bottom: 2px solid var(--accent);
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1.35rem;
            font-weight: 800;
            letter-spacing: -0.01em;
            color: var(--ink);
            page-break-before: always;
            break-before: page;
        }}
        .section-kicker {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: var(--accent);
            margin-bottom: 0.45rem;
        }}
        .print-article {{
            margin-bottom: 3rem;
            padding-bottom: 2rem;
            border-bottom: 1px solid var(--border);
            page-break-before: always;
            break-before: page;
        }}
        .print-article:first-of-type {{
            page-break-before: auto;
            break-before: auto;
        }}
        .print-episode {{
            margin-bottom: 2.25rem;
            padding: 1.25rem 1.5rem;
            border: 1px solid var(--border);
            border-radius: 6px;
            background: #ffffff;
            break-inside: avoid;
        }}
        /* Normalize SPA inline dark-theme colors for crisp print */
        .doc-container [style*="color: rgb(241, 245, 249)"],
        .doc-container [style*="color: rgb(226, 232, 240)"],
        .doc-container .text-white,
        .doc-container .text-slate-200 {{
            color: var(--ink) !important;
        }}
        .doc-container [style*="color: rgb(148, 163, 184)"],
        .doc-container [style*="color: rgb(203, 213, 225)"],
        .doc-container .text-slate-300,
        .doc-container .text-slate-400,
        .doc-container .text-slate-500 {{
            color: var(--ink-body) !important;
        }}
        .doc-container [style*="color: rgb(56, 189, 248)"],
        .doc-container [style*="color: rgb(59, 130, 246)"],
        .doc-container [style*="color: rgb(254, 205, 211)"],
        .doc-container .text-cyan-400 {{
            color: var(--accent) !important;
        }}
        .doc-container [style*="background:"] {{
            background: var(--surface-soft) !important;
            border-color: var(--border) !important;
            box-shadow: none !important;
        }}
        .print-article h2, .print-episode h3, .print-section h2 {{
            font-family: 'Source Serif 4', Georgia, serif;
            font-size: 1.75rem;
            line-height: 1.2;
            margin: 0 0 0.45rem;
            color: var(--ink) !important;
        }}
        .print-article h3 {{
            font-family: 'Source Serif 4', Georgia, serif;
            font-size: 1.15rem;
            font-weight: 600;
            margin: 0 0 0.75rem;
            color: var(--ink-muted) !important;
        }}
        .blog-post-content p, .blog-post-content li {{
            font-size: 1.05rem;
            line-height: 1.68;
            color: var(--ink-body) !important;
            margin: 0 0 1rem;
        }}
        .blog-post-content h2, .blog-post-content h3 {{
            font-size: 1.22rem;
            margin: 1.5rem 0 0.6rem;
            color: var(--ink) !important;
        }}
        .blog-post-content blockquote {{
            margin: 1.25rem 0;
            padding: 0.4rem 0 0.4rem 1rem;
            border-left: 3px solid var(--accent);
            font-style: italic;
            color: var(--ink-body) !important;
            break-inside: avoid;
        }}
        .blog-post-content cite {{
            display: block;
            margin-top: 0.4rem;
            font-size: 0.85rem;
            font-style: normal;
            color: var(--ink-muted) !important;
        }}
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 1.25rem 0;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.9rem;
        }}
        .comparison-table th, .comparison-table td {{
            border: 1px solid #94a3b8;
            padding: 0.5rem 0.65rem;
            text-align: left;
            vertical-align: top;
            color: var(--ink) !important;
        }}
        .comparison-table th {{
            background: #e2e8f0 !important;
            font-weight: 700;
        }}
        .comparison-table .group-row td {{
            background: #f1f5f9 !important;
            font-weight: 700;
            text-transform: uppercase;
            font-size: 0.78rem;
            letter-spacing: 0.05em;
        }}
        .works-cited {{
            font-size: 0.88rem;
            color: var(--ink-muted) !important;
            padding-left: 1.25rem;
        }}
        .works-cited li {{
            font-size: 0.88rem !important;
            margin-bottom: 0.45rem;
        }}
        .img-a11y-desc {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.78rem;
            color: var(--ink-muted) !important;
            margin-top: 0.35rem;
        }}
        .faq-card {{
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 1rem 1.25rem;
            margin-bottom: 1rem;
            break-inside: avoid;
        }}
        .faq-question {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1rem;
            font-weight: 700;
            margin: 0 0 0.5rem;
            color: var(--ink) !important;
        }}
        .faq-content {{
            display: block !important;
            max-height: none !important;
            overflow: visible !important;
            opacity: 1 !important;
        }}
        .faq-content-inner {{
            font-size: 0.96rem;
            color: var(--ink-body) !important;
        }}
        .course-card, .emphasis-card {{
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.85rem;
            break-inside: avoid;
        }}
        .credential-pill {{
            display: inline-block;
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 0.2rem 0.7rem;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.78rem;
            margin: 0.2rem 0.25rem 0 0;
            color: var(--ink-body) !important;
        }}
        .hidden {{ display: block !important; }}
        @page {{ margin: 0.7in; }}
        @media print {{
            .no-print {{ display: none !important; }}
            .doc-container {{ max-width: none; padding: 0; }}
            a {{ text-decoration: none; color: var(--ink) !important; }}
            .toc-section {{ background: #ffffff !important; }}
        }}
    </style>
</head>
<body>
    <div class="print-toolbar no-print">
        <a href="./index.html" class="back-link">&larr; Back to The Regulated Pulse</a>
        <div class="print-toolbar-actions">
            <span>{len(articles_html)} Articles · {len(episodes_html)} Episodes · My Major · FAQ · About</span>
            <button type="button" class="print-btn" onclick="window.print()">Print / Save as PDF</button>
        </div>
    </div>

    <main class="doc-container">
        <header class="cover-header">
            <div class="cover-brand">
                <svg width="40" height="40" viewBox="0 0 160 160" fill="none" aria-hidden="true">
                    <polyline points="20,80 40,80 50,50 60,110 70,80 80,80 85,65 90,95 100,80 120,80 140,80" stroke="#1d4ed8" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"></polyline>
                </svg>
                <div>
                    <p class="cover-subtitle">Complete Printable Edition</p>
                    <h1 class="cover-title">The Regulated Pulse</h1>
                </div>
            </div>
            <p class="cover-lead">The Regulated Pulse investigates the policies, technologies, and ethical frameworks driving equitable, accessible healthcare.</p>
            <p class="cover-meta">By Priya Chaudhari · https://theregulatedpulse.com · hello@theregulatedpulse.com</p>
        </header>

        <nav class="toc-section" aria-label="Table of Contents">
            <h2>Table of Contents</h2>
            <h3>Part I — Blog Articles ({len(articles_html)})</h3>
            <ol>
                {''.join(toc_articles)}
            </ol>
            <h3>Part II — Podcast Episodes ({len(episodes_html)})</h3>
            <ol>
                {''.join(toc_episodes)}
            </ol>
            <h3>Additional Sections</h3>
            <ul>
                <li><a href="#part-major">Part III — My Major: Healthcare Technology Law &amp; Regulation</a></li>
                <li><a href="#part-faq">Part IV — Frequently Asked Questions</a></li>
                <li><a href="#part-about">Part V — About Me (Priya Chaudhari)</a></li>
            </ul>
        </nav>

        <h2 class="part-banner" id="part-articles">Part I — Blog Articles</h2>
        {''.join(articles_html)}

        <h2 class="part-banner" id="part-podcast">Part II — Podcast Episodes</h2>
        {''.join(episodes_html)}

        <h2 class="part-banner" id="part-major">Part III — My Major</h2>
        <section class="print-section">
            {major_html}
        </section>

        <h2 class="part-banner" id="part-faq">Part IV — Frequently Asked Questions</h2>
        <section class="print-section">
            {faq_html}
        </section>

        <h2 class="part-banner" id="part-about">Part V — About Me</h2>
        <section class="print-section">
            {about_html}
        </section>
    </main>
</body>
</html>
'''

(ROOT / 'print.html').write_text(doc, encoding='utf-8')
print(f'Generated print.html ({len(articles_html)} articles, {len(episodes_html)} episodes, {len(doc):,} bytes)')
