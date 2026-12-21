#!/usr/bin/env python3
# build_site.py — MANI-WRITES-website generator (v2, full site)
# Builds a static, Pages-ready site from the book manuscripts.
# Usage: python3 build_site.py   (run from anywhere; paths are absolute)
# Output: ~/workspace/files/mani-writes-site/
# Reads manuscripts from ~/workspace/files/... ; writes index.html + reader-*.html.
# style.css, reader.js, annotations.js are hand-written static files (not generated).

import json
import os
import re
import html as htmlmod

BASE = '/home/hatch/workspace/files'
OUT = BASE + '/mani-writes-site'
PRICING = BASE + '/book-pricing-2026-11-12'
CARDS = json.load(open(PRICING + '/book-cards-data.json'))['books']
CARD = {b['n']: b for b in CARDS}

STORE_URL = 'https://imranaslam.pk/ur/books.html'
SITE_TITLE = 'مانی رائیٹس'

# ---------------------------------------------------------------- helpers
def wc(s):
    return len(re.findall(r'\S+', s.replace('\u00a0', ' ')))

UR_DIG = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
def ur(n):
    """int -> Urdu digits with Urdu thousands separator."""
    s = f'{int(n):,}'
    return s.translate(UR_DIG).replace(',', '٬')

def esc(s):
    return htmlmod.escape(s)

def inline(s):
    """Inline markdown: **bold**, *italic*, checkbox, blank."""
    s = esc(s)
    s = s.replace('☐', '<span class="checkbox"></span>')
    s = re.sub(r'_{3,}', '<span class="fill">&nbsp;</span>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', s)
    return s

MARKER_RES = [
    re.compile(r'\[STORY NEEDED[^\]]*\]'),
    re.compile(r'\[[^\]]*NEEDED[^\]]*\]'),
    re.compile(r'\[IMAGE[^\]]*\]'),
    re.compile(r'\[TABLE[^\]]*\]'),
    re.compile(r'\[TODO[^\]]*\]'),
    re.compile(r'<!--.*?-->'),
]
def strip_markers(line):
    """Remove production markers; return (cleaned, count)."""
    n = 0
    for rx in MARKER_RES:
        line, k = rx.subn('', line)
        n += k
    return line, n

# ---------------------------------------------------------------- garden motifs (inline SVG, no external images)
BUTTERFLY_SVG = (
    '<svg class="motif-butterfly" viewBox="0 0 60 50" aria-hidden="true">'
    '<path d="M30 24 C20 4 5 7 8 21 C10 31 22 30 30 24 Z" fill="#F6C9D4"/>'
    '<path d="M30 24 C40 4 55 7 52 21 C50 31 38 30 30 24 Z" fill="#F2A9BC"/>'
    '<path d="M30 26 C24 33 20 42 24 46 C27 48 30 40 30 26 Z" fill="#F9DCE3"/>'
    '<path d="M30 26 C36 33 40 42 36 46 C33 48 30 40 30 26 Z" fill="#F4B8C9"/>'
    '<ellipse cx="30" cy="28" rx="2.4" ry="9" fill="#7FA98C"/>'
    '<path d="M28 20 Q26 14 22 12 M32 20 Q34 14 38 12" stroke="#7FA98C" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
    '</svg>'
)
FLOWER_SVG = (
    '<svg class="motif-flower" viewBox="0 0 40 40" aria-hidden="true">'
    '<g fill="#F6C9D4"><circle cx="20" cy="9" r="6"/><circle cx="30" cy="16" r="6"/>'
    '<circle cx="27" cy="29" r="6"/><circle cx="13" cy="29" r="6"/><circle cx="10" cy="16" r="6"/></g>'
    '<circle cx="20" cy="20" r="5" fill="#F2D98C"/>'
    '</svg>'
)
WAVE_SVG = (
    '<svg class="wave-svg" viewBox="0 0 200 20" aria-hidden="true">'
    '<path d="M0 10 Q25 2 50 10 T100 10 T150 10 T200 10" stroke="#A8C5A0" stroke-width="2" fill="none" stroke-linecap="round"/>'
    '</svg>'
)

def wave_divider():
    return '<div class="wave-divider" aria-hidden="true">' + WAVE_SVG + FLOWER_SVG + WAVE_SVG + '</div>'

# ---------------------------------------------------------------- block parser
def parse_blocks(lines, pid_prefix, pid_counter, stats):
    """Parse body lines into HTML block strings. pid_counter is a [int] list."""
    out = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        line, mk = strip_markers(raw)
        stats['markers'] += mk
        s = line.rstrip()
        if not s.strip():
            i += 1
            continue
        if s.strip() == '[END STORY]':
            # stray closing marker with no open storybox (book 1, unit u11);
            # drop it like the other production markers
            stats['markers'] += 1
            i += 1
            continue
        if s.startswith('!['):
            stats['images_dropped'] += 1
            i += 1
            continue
        if s.startswith('---'):
            out.append('<hr class="soft-rule">')
            i += 1
            continue
        m = re.match(r'^(#{1,4})\s+(.*)$', s)
        if m:
            lvl = min(len(m.group(1)) + 1, 4)  # H1 inside a unit -> h2, H2 -> h3, etc.
            out.append(f'<h{lvl}>{inline(m.group(2).strip())}</h{lvl}>')
            i += 1
            continue
        if s.startswith('[STORY]'):
            buf = []
            i += 1
            while i < n and not lines[i].startswith('[END STORY]'):
                l2, mk2 = strip_markers(lines[i])
                stats['markers'] += mk2
                if l2.strip():
                    buf.append(l2.strip())
                i += 1
            i += 1  # skip [END STORY]
            inner = ''.join(f'<p>{inline(p)}</p>' for p in buf)
            pid_counter[0] += 1
            out.append(f'<div class="storybox" data-pid="{pid_prefix}:p{pid_counter[0]:03d}">{inner}</div>')
            continue
        if s.startswith('> '):
            buf = []
            while i < n and lines[i].startswith('> '):
                l2, mk2 = strip_markers(lines[i])
                stats['markers'] += mk2
                buf.append(l2[2:].strip())
                i += 1
            pid_counter[0] += 1
            out.append(f'<blockquote data-pid="{pid_prefix}:p{pid_counter[0]:03d}">{inline(" ".join(buf))}</blockquote>')
            continue
        if s.startswith('- '):
            items = []
            while i < n and lines[i].startswith('- '):
                l2, mk2 = strip_markers(lines[i])
                stats['markers'] += mk2
                pid_counter[0] += 1
                items.append(f'<li data-pid="{pid_prefix}:p{pid_counter[0]:03d}">{inline(l2[2:].strip())}</li>')
                i += 1
            out.append('<ul>' + ''.join(items) + '</ul>')
            continue
        m = re.match(r'^(?:\d+|[۰-۹]+)[۔.]\s+(.*)$', s)
        if m:
            items = []
            while i < n:
                mm = re.match(r'^(?:\d+|[۰-۹]+)[۔.]\s+(.*)$', lines[i])
                if not mm:
                    break
                l2, mk2 = strip_markers(lines[i])
                stats['markers'] += mk2
                mm2 = re.match(r'^(?:\d+|[۰-۹]+)[۔.]\s+(.*)$', l2)
                pid_counter[0] += 1
                items.append(f'<li data-pid="{pid_prefix}:p{pid_counter[0]:03d}">{inline(mm2.group(1).strip())}</li>')
                i += 1
            out.append('<ol>' + ''.join(items) + '</ol>')
            continue
        if s.startswith('|'):
            rows = []
            while i < n and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                rows.append(cells)
                i += 1
            if len(rows) > 1 and all(set(c) <= set('-: ') for c in rows[1]):
                head = rows[0]
                body_rows = rows[2:]
            else:
                head = None
                body_rows = rows
            t = ['<div class="table-wrap"><table>']
            if head:
                t.append('<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + '</tr></thead>')
            t.append('<tbody>')
            for r in body_rows:
                t.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>')
            t.append('</tbody></table></div>')
            out.append(''.join(t))
            continue
        # plain paragraph (consecutive non-blank lines join)
        buf = [s.strip()]
        i += 1
        while i < n:
            nxt = lines[i]
            if not nxt.strip():
                break
            if nxt.strip() == '[END STORY]':
                break
            if re.match(r'^(#{1,4}\s|>\s|- |\||\[STORY\]|---)', nxt):
                break
            if re.match(r'^(?:\d+|[۰-۹]+)[۔.]\s+', nxt):
                break
            l2, mk2 = strip_markers(nxt)
            stats['markers'] += mk2
            buf.append(l2.strip())
            i += 1
        pid_counter[0] += 1
        out.append(f'<p data-pid="{pid_prefix}:p{pid_counter[0]:03d}">{inline(" ".join(buf))}</p>')
    return out

def split_sections(lines, level):
    """Split lines into (heading, body_lines) at the given markdown heading level."""
    sections = []
    cur_head = None
    cur_body = []
    pat = re.compile(r'^' + ('#' * level) + r'\s+(.*)$')
    for ln in lines:
        m = pat.match(ln)
        if m:
            if cur_head is not None or cur_body:
                sections.append((cur_head, cur_body))
            cur_head = m.group(1).strip()
            cur_body = []
        else:
            cur_body.append(ln)
    if cur_head is not None or cur_body:
        sections.append((cur_head, cur_body))
    return sections

BARE_BAB = re.compile(r'^باب\s+[۰-۹0-9]+$')
def is_bare(head):
    return bool(BARE_BAB.match(head or '')) or head in ('اختتامی کلام', 'اختتام')

def parse_manuscript(path, title, slug, mode='h1'):
    """Return dict: title, units[{id, heading, part, blocks}], stats, words."""
    text = open(path, encoding='utf-8').read()
    words = wc(text)
    stats = {'markers': 0, 'images_dropped': 0}
    lines = text.split('\n')
    units = []
    pid_counter = [0]
    if mode == 'h2':
        sections = split_sections(lines, 2)
        for idx, (head, body) in enumerate(sections, 1):
            if head is None:
                continue
            uid = f'u{idx:02d}'
            blocks = parse_blocks(body, f'{slug}:{uid}', pid_counter, stats)
            units.append({'id': uid, 'heading': head, 'part': None, 'blocks': blocks})
    else:  # h1 mode
        sections = split_sections(lines, 1)
        # drop a leading blank preamble (head None) before the title check
        while sections and sections[0][0] is None:
            sections = sections[1:]
        # drop a leading title section (first H1 == known title)
        if sections and sections[0][0] and (sections[0][0] == title or sections[0][0].startswith(title)):
            sections = sections[1:]
        pending_part = None
        k = 0
        while k < len(sections):
            head, body = sections[k]
            if head is None:
                k += 1
                continue
            body_nonempty = any(l.strip() for l in body)
            # rule (a): empty duplicate heading -> drop, keep the next one
            if not body_nonempty and k + 1 < len(sections) and sections[k + 1][0] == head:
                stats['dup_dropped'] = stats.get('dup_dropped', 0) + 1
                k += 1
                continue
            # part divider: "حصہ ..." with empty body -> attach to next unit
            if head.startswith('حصہ ') and not body_nonempty:
                pending_part = head
                k += 1
                continue
            # rule (b): bare heading with empty body merges with the next heading
            if is_bare(head) and not body_nonempty and k + 1 < len(sections):
                nxt_head, nxt_body = sections[k + 1]
                if not is_bare(nxt_head) and not nxt_head.startswith('حصہ '):
                    merged = head + ': ' + nxt_head
                    uid = f'u{len(units) + 1:02d}'
                    blocks = parse_blocks(nxt_body, f'{slug}:{uid}', pid_counter, stats)
                    units.append({'id': uid, 'heading': merged, 'part': pending_part, 'blocks': blocks})
                    pending_part = None
                    k += 2
                    continue
            uid = f'u{len(units) + 1:02d}'
            blocks = parse_blocks(body, f'{slug}:{uid}', pid_counter, stats)
            units.append({'id': uid, 'heading': head, 'part': pending_part, 'blocks': blocks})
            pending_part = None
            k += 1
    return {'title': title, 'units': units, 'stats': stats, 'words': words}

def parse_sections(sections_dir, order, title, slug):
    """A book whose settled source is a folder of section files (Book 4, Book 5):
    each file is one reader unit; the first heading line is the unit heading."""
    stats = {'markers': 0, 'images_dropped': 0}
    pid_counter = [0]
    units = []
    words = 0
    for idx, name in enumerate(order, 1):
        path = os.path.join(sections_dir, name + '.md')
        text = open(path, encoding='utf-8').read()
        words += wc(text)
        lines = text.split('\n')
        # first heading line (any level) is the unit heading
        head = None
        body_start = 0
        for j, ln in enumerate(lines):
            m = re.match(r'^#{1,4}\s+(.*)$', ln)
            if m:
                head = m.group(1).strip()
                body_start = j + 1
                break
        if head is None:
            head = name
        uid = f'u{idx:02d}'
        blocks = parse_blocks(lines[body_start:], f'{slug}:{uid}', pid_counter, stats)
        units.append({'id': uid, 'heading': head, 'part': None, 'blocks': blocks})
    return {'title': title, 'units': units, 'stats': stats, 'words': words}


# ---------------------------------------------------------------- registry
def load_slug_map():
    """Read the 55-book slug map from extract.py (never guess a slug)."""
    src = open(BASE + '/samples-build-2026-11-23/extract.py', encoding='utf-8').read()
    m = re.search(r'MAP\s*=\s*\{(.*?)\}', src, re.S)
    pairs = re.findall(r"(\d+):\s*'([^']+)'", m.group(1))
    return {int(n): s for n, s in pairs}

MAP = load_slug_map()

# Business books: five merged volumes (Imran, 21 Dec 2026), reader edition
# only. The internal research back matter (references, glossary, fiqh
# appendix) stays in separate internal files and never enters the site.
BIZ_VOLUMES = [
    ('biz-vol-1', 'لین دین اور دستخط',
     'بازار کے معاملات سے ضمانت، بیعانے اور شراکت تک',
     'volume-1-lenden-aur-dastakhat.md'),
    ('biz-vol-2', 'چھوٹا آغاز، دکان کا پیسہ',
     'ریڑھی اور گھر کے کام سے چلتی دکان کے حساب تک',
     'volume-2-chhota-aghaz-dukan-ka-paisa.md'),
    ('biz-vol-3', 'زمین خریدنا، زمین ہاتھ میں',
     'پلاٹ کے سودے سے قبضے، تعمیر اور کرایہ داری تک',
     'volume-3-zameen.md'),
    ('biz-vol-4', 'پردیس، ڈوبنا اور اٹھنا',
     'کمائی اور واپسی سے نقصان کے بعد دوبارہ آغاز تک',
     'volume-4-pardes-doobna-uthna.md'),
    ('biz-vol-5', 'مال بنانا، مال بیچنا',
     'ورکشاپ کی پیداوار سے ڈیجیٹل دنیا کی فروخت تک',
     'volume-5-maal-aur-digital.md'),
]

BOOK4_ORDER = ['tamheed', 'bab1', 'bab2', 'bab3', 'bab4', 'bab5', 'bab6',
               'bab7', 'bab8', 'ikhtitam', 'appendix']
# Book 4 settled source (4 Dec 2026): joint-voice text staged in
# book04/sections-v3 (tamheed + 8 babs + ikhtitam from the joint voice pass,
# appendix from appendix-print.md) = 30,394 words.

# Author colour themes (Imran, 4 Dec 2026): Imran solo -> AIDE scheme,
# Ammara sole -> Islah scheme, joint -> muted mix. All colours muted.
AMMARA_SOLE = {22, 23, 24, 25}
JOINT_BOOKS = {4, 11, 12, 13, 15, 19, 43, 45, 48, 52, 53, 54, 55}
def theme_for(n):
    if n in AMMARA_SOLE:
        return 'islah'
    if n in JOINT_BOOKS:
        return 'mix'
    return 'aide'

BOOK5_ORDER = ['v1-tamheed', 'v1-bab1a', 'v1-bab1b', 'v1-bab1c',
               'v1-bab2a', 'v1-bab2b', 'v1-bab2c',
               'v1-bab3a', 'v1-bab3b', 'v1-bab3c',
               'v1-bab4a', 'v1-bab4b', 'v1-bab4c',
               'v1-bab5a', 'v1-bab5b', 'v1-bab5c', 'v1-refs',
               'v2-bab6a', 'v2-bab6b', 'v2-bab6c',
               'v2-bab7a', 'v2-bab7b', 'v2-bab7c',
               'v2-bab8a', 'v2-bab8b', 'v2-bab8c',
               'v2-bab9a', 'v2-bab9b', 'v2-bab9c',
               'v2-bab10a', 'v2-bab10b', 'v2-bab10c',
               'v2-murammat', 'v2-zameema', 'v2-refs']

# Status-only cards (no manuscript yet; never invent their text)
STATUS_CARDS = {
    'marriage': [
        {'title': 'ازدواجیات', 'note': 'منصوبہ تیار ہے', 'status': 'جلد آ رہا ہے'},
        {'title': 'گھر کے پریکٹیکل مسئلے اور ان کا پریکٹیکل حل', 'note': 'خاکہ تیار ہے', 'status': 'جلد آ رہا ہے'},
    ],
    'business': [
        {'title': 'موقف سے آگے', 'note': 'خاکہ تیار ہے', 'status': 'مسودہ آنا باقی ہے'},
    ],
}

LOG_ENTRIES = [
    ('رشد کی دہلیز', '۶ دسمبر ۲۰۲۶', 'مسودہ فائنل', '۶۸٬۷۴۹ الفاظ'),
    ('سگھڑ', '۱ دسمبر ۲۰۲۶', 'مسودہ فائنل', '۳۷٬۸۰۵ الفاظ'),
    ('عورت کا سگھڑاپا: تاریخ', '۲۸ نومبر ۲۰۲۶', 'مسودہ فائنل', '۳۳٬۳۱۳ الفاظ (متن)'),
    ('بزنس بکس (پانچ جلدیں + ورک بک)', '۲۲ دسمبر ۲۰۲۶', 'مکمل صورت، تحقیقی مواد کے بغیر', '۲۲۱٬۵۴۲ الفاظ'),
    ('۵۵ کتابوں کا پروگرام', '۴ دسمبر ۲۰۲۶', 'آواز پاس مکمل، حتمی صورت', 'ایڈ پبلشڈ'),
    ('اکبریاں', '۱۴ نومبر ۲۰۲۶', 'مسودہ جزوی (تمہید + ۲ باب)', '۴٬۱۸۸ الفاظ'),
]

# ---------------------------------------------------------------- HTML templates
FONT_LINK = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap" rel="stylesheet">')

ANNOTATION_UI = '''
<div id="note-toolbar" class="note-toolbar" hidden>
  <button type="button" data-act="highlight">نمایاں کریں</button>
  <button type="button" data-act="note">حاشیہ لکھیں</button>
  <button type="button" data-act="change">تبدیلی کی ہدایت</button>
</div>
<div id="note-dialog" class="note-dialog" hidden>
  <h3 id="note-dialog-title">حاشیہ</h3>
  <p id="note-dialog-quote" class="note-dialog-quote"></p>
  <label for="note-dialog-text" id="note-dialog-label">اپنا نوٹ لکھیں</label>
  <textarea id="note-dialog-text" rows="4" dir="rtl"></textarea>
  <div class="note-dialog-actions">
    <button type="button" id="note-dialog-save">محفوظ کریں</button>
    <button type="button" id="note-dialog-cancel">منسوخ کریں</button>
  </div>
</div>
<aside id="notes-panel" class="notes-panel" hidden aria-label="نوٹس">
  <div class="notes-panel-head">
    <h2>اس کتاب کے نوٹس <span id="notes-count"></span></h2>
    <div class="notes-panel-actions">
      <button type="button" id="export-notes-panel">تمام نوٹس ایکسپورٹ کریں</button>
      <button type="button" id="notes-panel-close-text">بند کریں</button>
      <button type="button" id="notes-panel-close" aria-label="بند کریں">✕</button>
    </div>
  </div>
  <p class="notes-panel-hint">نوٹ آپ کے براؤزر میں محفوظ رہتے ہیں۔ ایکسپورٹ سے تمام کتابوں کے نوٹس ایک فائل میں مل جائیں گے۔</p>
  <div id="notes-list" class="notes-list"></div>
  <div class="notes-panel-foot">
    <button type="button" id="notes-clear-book">اس کتاب کے نوٹس صاف کریں</button>
  </div>
</aside>
<div id="note-toast" class="note-toast" hidden></div>
'''

# ---------------------------------------------------------------- login gate
# Shared login + password gate (Imran, 1 Dec 2026 03:24 PKT): only readers who
# were given the login/password may read the full text. The password itself is
# NEVER stored here; only its SHA-256 hash. The gate is client-side: it hides
# the text from a casual visitor, it is not encryption of the files.
GATE_LOGIN = 'mani-writes'
GATE_HASH = '463993f7ddc889dd4855814a620c94dd85abab7f03de10ae6eecdb6b1f9066f9'
GATE_SESSION_KEY = 'mw-auth'

GATE_CSS = '''
<style>
/* login gate: hide every direct body child except the overlay and logout */
body.gate-locked > *:not(#gate-overlay):not(#gate-logout) { display: none !important; }
#gate-overlay { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: center; justify-content: center; padding: 20px; background: #FDF9F0; overflow-y: auto; }
#gate-overlay[hidden] { display: none; }
.gate-card { width: 100%; max-width: 420px; text-align: center; background: #FFFDF8; border: 1px solid #E7DCC8; border-radius: 24px; padding: 32px 28px; box-shadow: 0 10px 30px rgba(51, 80, 63, 0.12); }
.gate-motifs { display: flex; justify-content: center; gap: 12px; align-items: center; }
.gate-motifs .motif-butterfly { width: 56px; height: auto; }
.gate-motifs .motif-flower { width: 30px; height: auto; }
.gate-card h1 { font-size: 1.6rem; color: #33503F; margin: 12px 0 4px; }
.gate-sub { color: #5A6B5E; margin: 0 0 20px; }
.gate-field { text-align: right; margin-bottom: 14px; }
.gate-field label { display: block; font-weight: 600; color: #33503F; margin-bottom: 4px; }
.gate-field input { width: 100%; box-sizing: border-box; padding: 10px 12px; font-family: inherit; font-size: 1rem; line-height: 1.8; border: 1px solid #A8C5A0; border-radius: 12px; background: #FDF9F0; color: #33503F; direction: ltr; text-align: left; }
.gate-field input:focus { outline: 2px solid #7FA98C; outline-offset: 1px; }
.gate-submit { width: 100%; padding: 12px; font-family: inherit; font-size: 1.05rem; font-weight: 700; color: #FFFDF8; background: #7FA98C; border: none; border-radius: 14px; cursor: pointer; }
.gate-submit:hover { background: #6B9678; }
.gate-error { color: #A85B5B; background: #F9E8E8; border-radius: 10px; padding: 8px 10px; margin: 14px 0 0; }
.gate-hint { color: #7A8A7D; font-size: 0.85rem; margin: 16px 0 0; }
#gate-logout { position: fixed; top: 12px; inset-inline-start: 12px; z-index: 900; padding: 6px 12px; font-family: inherit; font-size: 0.85rem; color: #33503F; background: #FFFDF8; border: 1px solid #A8C5A0; border-radius: 999px; cursor: pointer; box-shadow: 0 2px 8px rgba(51, 80, 63, 0.10); }
#gate-logout[hidden] { display: none; }
/* v3: گیٹ کا "باہر نکلیں" بٹن ہر جگہ چھپا دیا گیا (gate.js کو ہاتھ نہیں لگایا)؛
   لاگ آؤٹ صرف شیلف کے ہیڈر سے ہوتا ہے (shelf.js)، تصدیق پوچھ کر۔ */
#gate-logout { display: none !important; }
</style>
'''

GATE_HTML = (
    '<div id="gate-overlay" role="dialog" aria-label="لاگ ان">'
    '<div class="gate-card">'
    '<div class="gate-motifs">' + BUTTERFLY_SVG + FLOWER_SVG + '</div>'
    '<h1>مانی رائیٹس</h1>'
    '<p class="gate-sub">کتابیں پڑھنے کے لیے لاگ ان کریں</p>'
    '<form id="gate-form" method="post" action="#">'
    '<div class="gate-field"><label for="gate-login">لاگ ان</label>'
    '<input id="gate-login" name="login" type="text" autocomplete="username" required></div>'
    '<div class="gate-field"><label for="gate-password">پاس ورڈ</label>'
    '<input id="gate-password" name="password" type="password" autocomplete="current-password" required></div>'
    '<p id="gate-error" class="gate-error" hidden>لاگ ان یا پاس ورڈ درست نہیں ہے، دوبارہ کوشش کریں</p>'
    '<button class="gate-submit" type="submit">داخل ہوں</button>'
    '</form>'
    '<p class="gate-hint">لاگ ان اور پاس ورڈ اسی سے لیں جس نے آپ کو یہ لنک بھیجا ہے۔</p>'
    '</div></div>'
    '<button type="button" id="gate-logout" hidden>باہر نکلیں</button>'
)

GATE_JS = r'''/* مانی رائیٹس لاگ ان گیٹ: مشترکہ لاگ ان اور پاس ورڈ۔
   پاس ورڈ یہاں صرف SHA-256 ہیش کی صورت میں ہے؛ اصل پاس ورڈ کہیں نہیں لکھا گیا۔
   یہ گیٹ عام قاری کو روکتا ہے؛ یہ فائلوں کی خفیہ کاری نہیں ہے۔ */
(function () {
  'use strict';
  var LOGIN_NAME = 'mani-writes';
  var PASS_HASH = '463993f7ddc889dd4855814a620c94dd85abab7f03de10ae6eecdb6b1f9066f9';
  var SESSION_KEY = 'mw-auth';
  var SESSION_VALUE = 'ok';

  function hex(buf) {
    var bytes = new Uint8Array(buf);
    var out = '';
    for (var i = 0; i < bytes.length; i++) {
      var h = bytes[i].toString(16);
      out += (h.length < 2 ? '0' : '') + h;
    }
    return out;
  }

  /* SHA-256 (fallback، جب crypto.subtle دستیاب نہ ہو) */
  function sha256Ascii(ascii) {
    function rightRotate(value, amount) {
      return (value >>> amount) | (value << (32 - amount));
    }
    var mathPow = Math.pow;
    var maxWord = mathPow(2, 32);
    var lengthProperty = 'length';
    var i, j;
    var result = '';
    var words = [];
    var asciiBitLength = ascii[lengthProperty] * 8;
    var hash = sha256Ascii.h = sha256Ascii.h || [];
    var k = sha256Ascii.k = sha256Ascii.k || [];
    var primeCounter = k[lengthProperty];
    var isComposite = {};
    for (var candidate = 2; primeCounter < 64; candidate++) {
      if (!isComposite[candidate]) {
        for (i = 0; i < 313; i += candidate) {
          isComposite[i] = candidate;
        }
        hash[primeCounter] = (mathPow(candidate, 0.5) * maxWord) | 0;
        k[primeCounter++] = (mathPow(candidate, 1 / 3) * maxWord) | 0;
      }
    }
    ascii += '\x80';
    while (ascii[lengthProperty] % 64 - 56) ascii += '\x00';
    for (i = 0; i < ascii[lengthProperty]; i++) {
      j = ascii.charCodeAt(i);
      if (j >> 8) return '';
      words[i >> 2] |= j << ((3 - i) % 4) * 8;
    }
    words[words[lengthProperty]] = ((asciiBitLength / maxWord) | 0);
    words[words[lengthProperty]] = (asciiBitLength);
    for (j = 0; j < words[lengthProperty];) {
      var w = words.slice(j, j += 16);
      var oldHash = hash;
      hash = hash.slice(0, 8);
      for (i = 0; i < 64; i++) {
        var w15 = w[i - 15], w2 = w[i - 2];
        var a = hash[0], e = hash[4];
        var temp1 = hash[7]
          + (rightRotate(e, 6) ^ rightRotate(e, 11) ^ rightRotate(e, 25))
          + ((e & hash[5]) ^ ((~e) & hash[6]))
          + k[i]
          + (w[i] = (i < 16) ? w[i] : (w[i - 16] + (rightRotate(w15, 7) ^ rightRotate(w15, 18) ^ (w15 >>> 3)) + w[i - 7] + (rightRotate(w2, 17) ^ rightRotate(w2, 19) ^ (w2 >>> 10))) | 0);
        var temp2 = (rightRotate(a, 2) ^ rightRotate(a, 13) ^ rightRotate(a, 22))
          + ((a & hash[1]) ^ (a & hash[2]) ^ (hash[1] & hash[2]));
        hash = [(temp1 + temp2) | 0].concat(hash);
        hash[4] = (hash[4] + temp1) | 0;
      }
      for (i = 0; i < 8; i++) {
        hash[i] = (hash[i] + oldHash[i]) | 0;
      }
    }
    for (i = 0; i < 8; i++) {
      for (j = 3; j + 1; j--) {
        var b = (hash[i] >> (j * 8)) & 255;
        result += ((b < 16) ? 0 : '') + b.toString(16);
      }
    }
    return result;
  }

  function sha256Sync(text) {
    return sha256Ascii(unescape(encodeURIComponent(text)));
  }

  function sha256Hex(text) {
    if (window.crypto && window.crypto.subtle && window.crypto.subtle.digest && window.TextEncoder) {
      var data = new TextEncoder().encode(text);
      return window.crypto.subtle.digest('SHA-256', data).then(function (buf) { return hex(buf); });
    }
    return Promise.resolve(sha256Sync(text));
  }

  function same(a, b) {
    if (a.length !== b.length) return false;
    var diff = 0;
    for (var i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
    return diff === 0;
  }

  var overlay = document.getElementById('gate-overlay');
  var logoutBtn = document.getElementById('gate-logout');
  var form = document.getElementById('gate-form');
  var loginInput = document.getElementById('gate-login');
  var passInput = document.getElementById('gate-password');
  var errorBox = document.getElementById('gate-error');

  function isUnlocked() {
    try { return sessionStorage.getItem(SESSION_KEY) === SESSION_VALUE; } catch (e) { return false; }
  }
  function showContent() {
    document.body.classList.remove('gate-locked');
    if (overlay) overlay.hidden = true;
    if (logoutBtn) logoutBtn.hidden = false;
  }
  function showGate() {
    document.body.classList.add('gate-locked');
    if (overlay) overlay.hidden = false;
    if (logoutBtn) logoutBtn.hidden = true;
    if (loginInput) loginInput.focus();
  }
  function fail() {
    if (errorBox) errorBox.hidden = false;
    if (passInput) { passInput.value = ''; passInput.focus(); }
  }

  if (form) {
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (errorBox) errorBox.hidden = true;
      var name = loginInput ? loginInput.value.replace(/^\s+|\s+$/g, '') : '';
      var pass = passInput ? passInput.value : '';
      if (name !== LOGIN_NAME || !pass) { fail(); return; }
      sha256Hex(pass).then(function (hash) {
        if (same(hash, PASS_HASH)) {
          try { sessionStorage.setItem(SESSION_KEY, SESSION_VALUE); } catch (e) {}
          showContent();
        } else { fail(); }
      }).catch(function () { fail(); });
    });
  }
  if (logoutBtn) {
    logoutBtn.addEventListener('click', function () {
      try { sessionStorage.removeItem(SESSION_KEY); } catch (e) {}
      if (passInput) passInput.value = '';
      showGate();
    });
  }
  if (isUnlocked()) { showContent(); } else { showGate(); }
})();
'''

# ---------------------------------------------------------------- flip pagination (build-time)
# The flip reader shows fixed pages, so chapters are paginated here at build
# time (about PAGE_WORDS words per Nastaliq page). Splits keep data-pid so
# annotations still attach to paragraphs; split fragments share the pid.
PAGE_WORDS = 70

def _block_words(block):
    return wc(re.sub(r'<[^>]+>', ' ', block))

def _split_html_words(inner):
    """Split inner HTML into word chunks; tags stay attached to a word.
    Joining the chunks rebuilds the inner HTML."""
    chunks = []
    pending = ''
    for tok in re.split(r'(<[^>]+>)', inner):
        if not tok:
            continue
        if tok.startswith('<'):
            pending += tok
            continue
        for b in re.split(r'(\s+)', tok):
            if not b:
                continue
            if b.isspace():
                if chunks:
                    chunks[-1] += b
                else:
                    pending += b
            else:
                chunks.append(pending + b)
                pending = ''
    if pending:
        if chunks:
            chunks[-1] += pending
        else:
            chunks.append(pending)
    return chunks

def _split_para_block(block):
    """Split a <p>/<blockquote> block into word chunks.
    Returns (tag, pid, chunks) or None if the block is not splittable."""
    m = re.match(r'^<(p|blockquote) data-pid="([^"]+)"[^>]*>(.*)</\1>$', block, re.S)
    if not m:
        return None
    chunks = _split_html_words(m.group(3))
    if len(chunks) < 2:
        return None
    return (m.group(1), m.group(2), chunks)

def _split_storybox(block):
    """Split a storybox into its inner <p> pieces. Returns (pid, [p-html]) or None."""
    m = re.match(r'^<div class="storybox" data-pid="([^"]+)">(.*)</div>$', block, re.S)
    if not m:
        return None
    paras = re.findall(r'<p>.*?</p>', m.group(2), re.S)
    if not paras:
        return None
    return (m.group(1), paras)

def _split_list(block):
    """Split a <ul>/<ol> into its <li> items. Returns (tag, [li-html]) or None."""
    m = re.match(r'^<(ul|ol)>(.*)</\1>$', block, re.S)
    if not m:
        return None
    items = re.findall(r'<li data-pid="[^"]+">.*?</li>', m.group(2), re.S)
    if not items:
        return None
    return (m.group(1), items)

def paginate_unit(unit):
    """Split one unit's blocks into pages; returns a list of block-lists."""
    pages = []
    cur = []
    cur_words = [0]

    def push_page():
        nonlocal cur
        # orphan rule: a heading alone at the bottom moves to the next page
        carry = []
        while len(cur) > 1 and cur[-1].startswith('<h'):
            carry.insert(0, cur.pop())
        if cur:
            pages.append(cur)
        cur = carry
        cur_words[0] = sum(_block_words(b) for b in carry)

    def add_block(block, words):
        if cur_words[0] + words > PAGE_WORDS and cur:
            push_page()
        cur.append(block)
        cur_words[0] += words

    def add_word_fragments(tag, pid, chunks):
        i = 0
        first = True
        while i < len(chunks):
            room = PAGE_WORDS - cur_words[0]
            if room <= 0:
                push_page()
                room = PAGE_WORDS
            take = chunks[i:i + room]
            i += len(take)
            cls = '' if first else ' class="cont"'
            cur.append(f'<{tag} data-pid="{pid}"{cls}>' + ''.join(take).strip() + f'</{tag}>')
            cur_words[0] += len(take)
            first = False
            if i < len(chunks):
                push_page()

    head = []
    if unit.get('part'):
        head.append(f'<div class="part-divider" aria-hidden="true">{FLOWER_SVG}<span>{esc(unit["part"])}</span>{FLOWER_SVG}</div>')
    head.append(f'<div class="page-unit-head">{FLOWER_SVG}<h2>{esc(unit["heading"])}</h2>{FLOWER_SVG}</div>')
    cur.extend(head)
    cur_words[0] += sum(_block_words(b) for b in head)

    for block in unit['blocks']:
        w = _block_words(block)
        if block.startswith('<h') or block.startswith('<hr') or block.startswith('<div class="table-wrap"'):
            add_block(block, w)
            continue
        sp = _split_para_block(block)
        if sp:
            tag, pid, chunks = sp
            if cur_words[0] + len(chunks) <= PAGE_WORDS:
                add_block(block, len(chunks))
            else:
                add_word_fragments(tag, pid, chunks)
            continue
        sb = _split_storybox(block)
        if sb:
            pid, paras = sb
            pw = sum(_block_words(p) for p in paras)
            if cur_words[0] + pw <= PAGE_WORDS:
                add_block(block, pw)
            else:
                # split the box across pages by its inner paragraphs; a single
                # over-long paragraph splits by words. Continuation fragments
                # carry class "cont" so the box reads as one continuous box.
                box_first = True
                for p in paras:
                    m2 = re.match(r'^<p>(.*)</p>$', p, re.S)
                    chunks = _split_html_words(m2.group(1)) if m2 else [p]
                    if not chunks:
                        continue
                    i = 0
                    para_first = True
                    while i < len(chunks):
                        room = PAGE_WORDS - cur_words[0]
                        if room <= 0:
                            push_page()
                            room = PAGE_WORDS
                        take = chunks[i:i + room]
                        i += len(take)
                        box_cls = 'storybox' if box_first else 'storybox cont'
                        p_cls = '' if para_first else ' class="cont"'
                        cur.append(f'<div class="{box_cls}" data-pid="{pid}"><p{p_cls}>' + ''.join(take).strip() + '</p></div>')
                        cur_words[0] += len(take)
                        box_first = False
                        para_first = False
                        if i < len(chunks):
                            push_page()
            continue
        li = _split_list(block)
        if li:
            tag, items = li
            iw = [_block_words(it) for it in items]
            if cur_words[0] + sum(iw) <= PAGE_WORDS:
                add_block(block, sum(iw))
            else:
                j = 0
                while j < len(items):
                    room = PAGE_WORDS - cur_words[0]
                    if room <= 0:
                        push_page()
                        room = PAGE_WORDS
                    take = []
                    tw = 0
                    while j < len(items) and tw + iw[j] <= room:
                        take.append(items[j])
                        tw += iw[j]
                        j += 1
                    if not take:
                        # one item longer than a page: split it by words;
                        # value="N" keeps the original numbering across pages
                        it = items[j]
                        m3 = re.match(r'^<li data-pid="([^"]+)">(.*)</li>$', it, re.S)
                        pid3 = m3.group(1) if m3 else ''
                        inner3 = m3.group(2) if m3 else it
                        chunks3 = _split_html_words(inner3)
                        k = 0
                        first3 = True
                        while k < len(chunks3):
                            room2 = PAGE_WORDS - cur_words[0]
                            if room2 <= 0:
                                push_page()
                                room2 = PAGE_WORDS
                            tk = chunks3[k:k + room2]
                            k += len(tk)
                            cls3 = '' if first3 else ' class="cont"'
                            frag = f'<li data-pid="{pid3}" value="{j + 1}"{cls3}>' + ''.join(tk).strip() + '</li>'
                            cur.append(f'<{tag}>' + frag + f'</{tag}>')
                            cur_words[0] += len(tk)
                            first3 = False
                            if k < len(chunks3):
                                push_page()
                        j += 1
                        continue
                    # number the items explicitly so numbering survives page splits
                    numbered = []
                    for t_i, it in enumerate(take):
                        idx = j - len(take) + t_i  # 0-based original index
                        numbered.append(re.sub(r'^<li ', f'<li value="{idx + 1}" ', it, count=1))
                    cur.append(f'<{tag}>' + ''.join(numbered) + f'</{tag}>')
                    cur_words[0] += tw
                    if j < len(items):
                        push_page()
            continue
        # anything else: atomic
        add_block(block, w)
    if cur:
        push_page()
    return pages

def paginate_book(book):
    """Return (pages_html, toc_page): flip-page divs in order (cover first,
    end page last) and a map of unit id -> its first page index (0-based)."""
    pages = []
    toc_page = {}
    cover_sub = f'<p class="cover-sub">{esc(book["subtitle"])}</p>' if book.get('subtitle') else ''
    pages.append(
        '<div class="flip-page cover" data-unit="cover" data-unit-title="سرورق">'
        '<p class="cover-kicker">مانی رائیٹس</p>'
        f'{BUTTERFLY_SVG}'
        f'<h2>{esc(book["title"])}</h2>'
        f'{cover_sub}'
        f'<div class="cover-author">{esc(book.get("author", "عمران اسلم"))}</div>'
        f'<p>{ur(len(book["units"]))} حصے · {ur(book["words"])} الفاظ</p>'
        '</div>'
    )
    for u in book['units']:
        toc_page[u['id']] = len(pages)
        unit_pages = paginate_unit(u)
        for pi, blocks in enumerate(unit_pages):
            attrs = f'data-unit="{u["id"]}" data-unit-title="{esc(u["heading"])}"'
            if pi == 0:
                attrs += f' id="{u["id"]}"'
            pages.append(f'<div class="flip-page" {attrs}>' + '\n'.join(blocks) + '</div>')
    pages.append(
        '<div class="flip-page endpage" data-unit="end" data-unit-title="اختتام">'
        f'{BUTTERFLY_SVG}'
        '<h3>کتاب مکمل ہوئی۔</h3>'
        '<p><a href="index.html">شیلف پر واپس</a></p>'
        '</div>'
    )
    return pages, toc_page

def reader_page(book):
    """book: dict with slug, title, subtitle, author, words, units, dir, lang, reader_file."""
    slug = book['slug']
    units = book['units']
    is_en = book.get('dir') == 'ltr'
    body_dir = 'ltr' if is_en else 'rtl'
    body_lang = 'en' if is_en else 'ur'
    pages, toc_page = paginate_book(book)
    # table of contents (with part group labels); each link jumps to its page
    toc = []
    cur_part = None
    for u in units:
        if u['part'] and u['part'] != cur_part:
            cur_part = u['part']
            toc.append(f'<li class="toc-part">{esc(cur_part)}</li>')
        toc.append(f'<li><a href="#{u["id"]}" data-page="{toc_page[u["id"]]}">{esc(u["heading"])}</a></li>')
    toc_html = '<nav class="toc" aria-label="فہرست"><h2>فہرست</h2><ol>' + ''.join(toc) + '</ol></nav>'
    pages_html = '\n'.join(pages)
    subtitle_html = f'<p class="book-subtitle">{esc(book["subtitle"])}</p>' if book.get('subtitle') else ''
    price_html = ''
    if book.get('price'):
        price_html = f'<p class="book-price">قیمت: {ur(book["price"])} روپے</p>'
    elif book.get('price_note'):
        price_html = f'<p class="book-price">{esc(book["price_note"])}</p>'
    html_out = f'''<!DOCTYPE html>
<html lang="ur" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(book['title'])} | مانی رائیٹس</title>
{FONT_LINK}
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="reader.css">
{GATE_CSS}
</head>
<body class="reader-page gate-locked theme-{book.get('theme', 'aide')}" data-book-slug="{esc(slug)}" data-book-title="{esc(book['title'])}">
{GATE_HTML}
<div class="reader-progress"><div id="progress-bar"></div></div>
<header class="garden-header">
  <div class="garden-motifs">{BUTTERFLY_SVG}{FLOWER_SVG}</div>
  <p class="garden-kicker">مانی رائیٹس</p>
  <h1>{esc(book['title'])}</h1>
  {subtitle_html}
  <p class="book-author">{esc(book.get('author', 'عمران اسلم'))}</p>
  <p class="book-meta">{ur(len(units))} حصے · {ur(book['words'])} الفاظ</p>
  {price_html}
  <div class="reader-toolbar">
    <button type="button" id="font-smaller" aria-label="خط چھوٹا کریں">ا-</button>
    <button type="button" id="font-bigger" aria-label="خط بڑا کریں">ا+</button>
    <button type="button" id="sound-toggle">آواز: آن</button>
    <button type="button" id="notes-toggle">نوٹس</button>
    <button type="button" id="export-notes">ایکسپورٹ</button>
    <a class="tool-link" href="index.html">شیلف پر واپس</a>
  </div>
</header>
<main class="reader-main">
  {toc_html}
  <div id="book-stage">
    <div class="book{' en' if is_en else ''}" id="book" data-dir="{body_dir}" lang="{body_lang}" dir="{body_dir}">
{pages_html}
    </div>
    <div class="rd-controls">
      <button class="rd-btn" id="prevBtn" type="button">پچھلا</button>
      <div class="rd-dots" id="dots" role="tablist" aria-label="صفحات"></div>
      <button class="rd-btn" id="nextBtn" type="button">اگلا</button>
      <span class="rd-count" id="count"></span>
    </div>
  </div>
</main>
{ANNOTATION_UI}
<script src="gate.js"></script>
<script src="sound.js"></script>
<script src="reader.js"></script>
<script src="annotations.js"></script>
</body>
</html>
'''
    return html_out

def book_card(book):
    """A shelf card. book: dict with title, subtitle, author, meta, reader_file or None, badges, price."""
    badges = ''.join(f'<span class="badge {b[0]}">{esc(b[1])}</span>' for b in book.get('badges', []))
    meta = esc(book.get('meta', ''))
    price_line = ''
    if book.get('price'):
        price_line = f'<p class="card-price">قیمت: {ur(book["price"])} روپے</p>'
    elif book.get('price_note'):
        price_line = f'<p class="card-price">{esc(book["price_note"])}</p>'
    if book.get('reader_file'):
        action = f'<a class="btn btn-read" href="{esc(book["reader_file"])}">پڑھیں</a>'
    else:
        action = f'<span class="card-status">{esc(book.get("status", "جلد آ رہا ہے"))}</span>'
    store_btn = ''
    if book.get('store'):
        store_btn = f'<a class="btn btn-store" href="{STORE_URL}">خریدیں</a>'
    subtitle = f'<p class="book-subtitle">{esc(book["subtitle"])}</p>' if book.get('subtitle') else ''
    note = f'<p class="card-note">{esc(book["note"])}</p>' if book.get('note') else ''
    return (f'<article class="book-card theme-{book.get("theme", "aide")}">'
            f'<div class="book-cover"><h3>{esc(book["title"])}</h3>{subtitle}</div>'
            f'<div class="book-card-body">'
            f'<p class="book-author">{esc(book.get("author", "عمران اسلم"))}</p>'
            f'<p class="book-meta">{meta}</p>'
            f'{price_line}{note}{badges}'
            f'<div class="card-actions">{action}{store_btn}</div>'
            f'</div></article>')

def category_section(title, subtitle, cards_html):
    return (f'<section class="category"><h2 class="category-title">{esc(title)}</h2>'
            f'<p class="category-sub">{esc(subtitle)}</p>'
            f'<div class="book-grid">{cards_html}</div></section>')

def subgroup_block(title, cards_html):
    return (f'<div class="subgroup"><h3 class="subgroup-title">{esc(title)}</h3>'
            f'<div class="book-grid">{cards_html}</div></div>')


# ---------------------------------------------------------------- build
def build_books():
    """Parse every manuscript; return list of book dicts + report rows."""
    books = []
    report = []

    def add_book(slug, title, subtitle, author, path, mode, category, price=None,
                 price_note=None, store=False, badges=None, display_words=None,
                 reader_file=None, expected_words=None):
        parsed = parse_manuscript(path, title, slug, mode)
        if expected_words is not None and parsed['words'] != expected_words:
            raise SystemExit(f'WORD COUNT MISMATCH {slug}: parsed {parsed["words"]} != expected {expected_words}')
        b = {'slug': slug, 'title': title, 'subtitle': subtitle, 'author': author,
             'words': display_words if display_words is not None else parsed['words'],
             'units': parsed['units'], 'dir': 'rtl', 'lang': 'ur',
             'category': category, 'price': price, 'price_note': price_note,
             'store': store, 'badges': badges or [], 'theme': 'aide',
             'reader_file': reader_file or f'reader-{slug}.html',
             'stats': parsed['stats'], 'raw_words': parsed['words']}
        books.append(b)
        report.append((slug, title, len(parsed['units']), parsed['words'],
                       parsed['stats'].get('markers', 0), parsed['stats'].get('images_dropped', 0)))
        return b

    # --- Saghar books
    add_book('saghar', 'سگھڑ', 'خاندانی سلیقہ، کردار اور معاملہ فہمی', 'عمران اسلم',
             BASE + '/saghar-book-2026-11-26/draft/manuscript-unified.md', 'h1', 'saghar',
             price_note='قیمت طے ہونا باقی ہے', expected_words=37805)
    add_book('saghar-history', 'عورت کا سگھڑاپا: تاریخ', None, 'عمران اسلم',
             BASE + '/saghar-history-book-2026-11-26/draft/manuscript-unified.md', 'h1', 'saghar',
             price_note='قیمت طے ہونا باقی ہے', display_words=33313, expected_words=33862)

    # --- Business books: five merged volumes + workbook (reader edition)
    biz_dir = BASE + '/business-books-10/five-volumes-2026-12-21'
    for slug, title, subtitle, fname in BIZ_VOLUMES:
        path = os.path.join(biz_dir, fname)
        first = open(path, encoding='utf-8').read().split('\n')[0]
        assert first.lstrip('# ').strip() == title, f'volume title mismatch: {first!r} != {title!r}'
        add_book(slug, title, subtitle, 'عمران اسلم', path, 'h1', 'business')
    add_book('biz-workbook', 'پانچ کاروباری جلدوں کی ورک بک شیٹس',
             'ہر جلد کے دونوں حصوں کے لیے خالی عملی شیٹس', 'عمران اسلم',
             BASE + '/business-books-10/repair-2026-12-21/workbook-sheets.md',
             'h2', 'business')

    # --- Letters book (marriage)
    add_book('rushd-ki-dahleez', 'رشد کی دہلیز', 'باپ کے خطوط، ماں کے خطوط: بلوغت سے رشد تک', 'عمران اسلم',
             BASE + '/letters-book-sex-education/manuscript-site-2026-12-06.md', 'h1', 'marriage',
             price_note='قیمت طے ہونا باقی ہے')

    # --- Akbariyan (partial draft)
    add_book('akbariyan', 'اکبریاں', None, 'عمران اسلم',
             BASE + '/book-akbariyan/chapters/draft-tamheed-bab1-bab2-2026-11-14.md', 'h1', 'marriage',
             badges=[('badge-draft', 'مسودہ جزوی')], expected_words=4188)

    # --- 55-book programme
    for n in range(1, 56):
        slug = MAP[n]
        c = CARD[n]
        if n == 4:
            # Settled source: joint-voice sections (sections-v3), 30,394 words.
            parsed = parse_sections(BASE + '/books-translation-2026-11-25/book04/sections-v3',
                                    BOOK4_ORDER, c['title'], slug)
            assert parsed['words'] == 30394, f"book 4 words {parsed['words']} != 30394"
            b = {'slug': slug, 'title': c['title'], 'subtitle': c.get('subtitle'), 'author': c['author'],
                 'words': parsed['words'], 'units': parsed['units'], 'dir': 'rtl', 'lang': 'ur',
                 'category': 'published', 'price': c['price'], 'price_note': None, 'store': True,
                 'theme': theme_for(n), 'n': n,
                 'badges': [('badge-published', 'ایڈ پبلشڈ')],
                 'reader_file': f'reader-book-{n:02d}.html', 'stats': parsed['stats'],
                 'raw_words': parsed['words'], 'cluster': c['cluster'], 'chapters': c['chapters'],
                 'chapters_label': c.get('chapters_label'), 'opening_price': c.get('opening_price')}
            books.append(b)
            report.append((slug, c['title'], len(parsed['units']), parsed['words'],
                           parsed['stats'].get('markers', 0), parsed['stats'].get('images_dropped', 0)))
            continue
        if n == 5:
            parsed = parse_sections(BASE + '/books-translation-2026-11-25/book05/sections',
                                 BOOK5_ORDER, c['title'], slug)
            assert parsed['words'] == 184787, f"book 5 words {parsed['words']} != 184787"
            b = {'slug': slug, 'title': c['title'], 'subtitle': c.get('subtitle'), 'author': c['author'],
                 'words': parsed['words'], 'units': parsed['units'], 'dir': 'rtl', 'lang': 'ur',
                 'category': 'published', 'price': c['price'], 'price_note': None, 'store': True,
                 'theme': theme_for(n), 'n': n,
                 'badges': [('badge-published', 'ایڈ پبلشڈ')],
                 'reader_file': f'reader-book-{n:02d}.html', 'stats': parsed['stats'],
                 'raw_words': parsed['words'], 'cluster': c['cluster'], 'chapters': c['chapters'],
                 'chapters_label': c.get('chapters_label'), 'opening_price': c.get('opening_price')}
            books.append(b)
            report.append((slug, c['title'], len(parsed['units']), parsed['words'],
                           parsed['stats'].get('markers', 0), parsed['stats'].get('images_dropped', 0)))
            continue
        path = None
        for cand in (BASE + f'/{slug}/manuscript-unified.md', BASE + f'/{slug}/manuscript-unified-refs.md'):
            if os.path.exists(cand):
                path = cand
                break
        if path is None:
            raise SystemExit(f'MISSING manuscript for book {n} ({slug})')
        mode = 'h2' if n in (1, 2, 3) else 'h1'
        b = add_book(slug, c['title'], c.get('subtitle'), c['author'], path, mode, 'published',
                     price=c['price'], store=True,
                     badges=[('badge-published', 'ایڈ پبلشڈ')],
                     reader_file=f'reader-book-{n:02d}.html')
        b['cluster'] = c['cluster']
        b['theme'] = theme_for(n)
        b['n'] = n
        b['chapters'] = c['chapters']
        b['chapters_label'] = c.get('chapters_label')
        b['opening_price'] = c.get('opening_price')
        if n == 3:
            b['dir'] = 'ltr'
            b['lang'] = 'en'
    return books, report

def card_meta(book):
    if book['category'] == 'published':
        label = book.get('chapters_label') or 'ابواب'
        return f"کتاب {ur(book['n'])} · {ur(book['chapters'])} {label} · {ur(book['words'])} الفاظ"
    if book['slug'] == 'saghar':
        return f"تمہید + {ur(21)} ابواب + اختتام · {ur(book['words'])} الفاظ"
    if book['slug'] == 'saghar-history':
        return f"تمہید + {ur(22)} ابواب + اختتام · {ur(book['words'])} الفاظ"
    if book['slug'] == 'biz-workbook':
        return f"{ur(20)} خالی شیٹس · {ur(book['words'])} الفاظ"
    if book['slug'] == 'akbariyan':
        return f"تمہید + {ur(2)} باب · {ur(book['words'])} الفاظ"
    bab = sum(1 for u in book['units'] if u['heading'].startswith('باب '))
    return f"{ur(bab)} ابواب · {ur(book['words'])} الفاظ"

def build_index(books):
    by_cat = {'marriage': [], 'saghar': [], 'business': [], 'published': []}
    for b in books:
        by_cat[b['category']].append(b)
    # marriage: Akbariyan first, then status cards
    marriage_cards = ''.join(book_card({**b, 'meta': card_meta(b)}) for b in by_cat['marriage'])
    marriage_cards += ''.join(book_card({'title': s['title'], 'note': s['note'], 'status': s['status'],
                                        'badges': [('badge-soon', 'جلد آ رہا ہے')]}) for s in STATUS_CARDS['marriage'])
    saghar_cards = ''.join(book_card({**b, 'meta': card_meta(b)}) for b in by_cat['saghar'])
    business_cards = ''.join(book_card({**b, 'meta': card_meta(b)}) for b in by_cat['business'])
    business_cards += ''.join(book_card({'title': s['title'], 'note': s['note'], 'status': s['status'],
                                        'badges': [('badge-soon', s['status'])]}) for s in STATUS_CARDS['business'])
    # published: strict numeric order 1..55 (Imran, 4 Dec 2026)
    pub_sorted = sorted(by_cat['published'], key=lambda b: b['n'])
    pub_html = '<div class="book-grid">' + ''.join(
        book_card({**b, 'meta': card_meta(b)}) for b in pub_sorted) + '</div>'
    # store table (55 books)
    rows = []
    for b in by_cat['published']:
        op = f" · افتتاحی قیمت {ur(b['opening_price'])} روپے" if b.get('opening_price') else ''
        rows.append(f'<tr><td>{esc(b["title"])}</td><td>{ur(b["price"])} روپے{op}</td></tr>')
    store_table = '<table class="price-table"><tbody>' + ''.join(rows) + '</tbody></table>'
    log_rows = ''.join(f'<tr><td>{esc(t)}</td><td>{esc(d)}</td><td>{esc(s)}</td><td>{esc(w)}</td></tr>'
                       for t, d, s, w in LOG_ENTRIES)
    html_out = f'''<!DOCTYPE html>
<html lang="ur" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>مانی رائیٹس | کتابوں کی شیلف</title>
{FONT_LINK}
<link rel="stylesheet" href="style.css">
{GATE_CSS}
</head>
<body class="shelf-page gate-locked">
{GATE_HTML}
<header class="site-header">
  <h1>مانی رائیٹس</h1>
  <p class="site-tagline">عمران اسلم کی کتابیں: شیلف، ریڈر اور سٹور</p>
  <nav class="site-nav">
    <a href="#shelf">شیلف</a>
    <a href="#log">مسودوں کا لاگ</a>
    <a href="#store">سٹور</a>
  </nav>
  <button type="button" id="shelf-logout" class="shelf-logout" hidden>باہر نکلیں</button>
</header>
<main id="shelf">
  <p class="shelf-intro">ہر کتاب کا مسودہ یہاں پڑھا جا سکتا ہے۔ کسی بھی عبارت کو منتخب کر کے اسے نمایاں کریں، حاشیہ لکھیں یا تبدیلی کی ہدایت لکھیں، اور نوٹس ایکسپورٹ کر کے بھیجیں۔</p>
  <p class="theme-legend"><span class="legend-chip theme-aide">عمران اسلم</span><span class="legend-chip theme-islah">سیدہ عمارہ زیدی</span><span class="legend-chip theme-mix">مشترکہ تصنیف</span></p>
  {category_section('میریج بکس', 'شادی، گھر اور رشتوں کی کتابیں', marriage_cards)}
  {category_section('سگھڑاپا بکس', 'عورت کے سگھڑاپے کی کتابیں', saghar_cards)}
  {category_section('بزنس بکس', 'کاروبار، لین دین اور پیسے کی کتابیں', business_cards)}
  <section class="category" id="published-cat">
    <h2 class="category-title">ایڈ پبلشڈ</h2>
    <p class="category-sub">یہ کتابیں ایڈ پر شائع ہو چکی ہیں۔ ہر کتاب پر ایڈ پبلشڈ کا نشان ہے، اور خریدنے کا لنک موجود ہے۔</p>
    {pub_html}
  </section>
  <section class="log-section" id="log">
    <h2>مسودوں کا لاگ</h2>
    <table class="log-table"><thead><tr><th>کتاب</th><th>تاریخ</th><th>حالت</th><th>الفاظ</th></tr></thead>
    <tbody>{log_rows}</tbody></table>
  </section>
  <section class="store-section" id="store">
    <h2>سٹور</h2>
    <p>سگھڑ کتاب کی قیمت طے ہونا باقی ہے۔ باقی کتابیں ایڈ کے سٹور سے خریدی جا سکتی ہیں۔</p>
    <a class="btn btn-store" href="{STORE_URL}">ایڈ سٹور پر جائیں</a>
    {store_table}
  </section>
</main>
<footer class="site-footer">
  <p>مانی رائیٹس · عمران اسلم</p>
  <p><a href="{STORE_URL}">ایڈ سٹور</a></p>
</footer>
<script src="gate.js"></script>
<script src="shelf.js"></script>
</body>
</html>
'''
    return html_out

def verify_links():
    """Check every internal href in every generated HTML file resolves."""
    problems = []
    for fname in sorted(os.listdir(OUT)):
        if not fname.endswith('.html'):
            continue
        path = os.path.join(OUT, fname)
        text = open(path, encoding='utf-8').read()
        anchors = set(re.findall(r'id="([^"]+)"', text))
        for href in re.findall(r'href="([^"]+)"', text):
            if href.startswith(('http', 'mailto:', '#')):
                if href.startswith('#') and href[1:] not in anchors:
                    problems.append(f'{fname}: missing anchor {href}')
                continue
            if not os.path.exists(os.path.join(OUT, href)):
                problems.append(f'{fname}: missing file {href}')
    return problems

def main():
    books, report = build_books()
    # write reader pages
    for b in books:
        with open(os.path.join(OUT, b['reader_file']), 'w', encoding='utf-8') as f:
            f.write(reader_page(b))
    # write index
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(build_index(books))
    # write the shared login gate (generated; the hash is the only secret stored)
    with open(os.path.join(OUT, 'gate.js'), 'w', encoding='utf-8') as f:
        f.write(GATE_JS)
    # remove stale v1 files
    for stale in ('reader.html',):
        p = os.path.join(OUT, stale)
        if os.path.exists(p):
            os.remove(p)
    # em-dash check on UI text (index + static assets; reader pages may carry
    # the manuscripts' own em-dashes, counted per book below)
    em_problems = []
    for fname in ('index.html', 'style.css', 'reader.css', 'reader.js', 'sound.js', 'shelf.js',
                  'annotations.js', 'gate.js'):
        p = os.path.join(OUT, fname)
        if os.path.exists(p) and '—' in open(p, encoding='utf-8').read():
            em_problems.append(fname)
    # per-book em-dash counts in reader pages (from the manuscripts themselves)
    em_counts = {}
    for b in books:
        t = open(os.path.join(OUT, b['reader_file']), encoding='utf-8').read()
        em_counts[b['slug']] = t.count('—')
    # link verification
    link_problems = verify_links()
    # totals
    total_units = sum(len(b['units']) for b in books)
    total_words = sum(b['raw_words'] for b in books)
    biz_words = sum(b['raw_words'] for b in books if b['category'] == 'business')
    print(f'books: {len(books)} (marriage {sum(1 for b in books if b["category"]=="marriage")}, '
          f'saghar {sum(1 for b in books if b["category"]=="saghar")}, '
          f'business {sum(1 for b in books if b["category"]=="business")}, '
          f'published {sum(1 for b in books if b["category"]=="published")})')
    print(f'units total: {total_units}; words total (raw): {total_words}; business words: {biz_words}')
    print('em-dash in UI files:', em_problems or 'none')
    print('link problems:', link_problems or 'none')
    print('em-dash counts per reader (manuscript text):',
          {k: v for k, v in em_counts.items() if v})
    print('markers stripped per book:', {r[0]: r[4] for r in report if r[4]})
    print('images dropped per book:', {r[0]: r[5] for r in report if r[5]})
    print(f'login gate: login={GATE_LOGIN} sha256={GATE_HASH} pages={len(books) + 1}')
    with open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8') as f:
        json.dump({'books': [{'slug': r[0], 'title': r[1], 'units': r[2], 'words': r[3],
                              'markers': r[4], 'images_dropped': r[5],
                              'em_dash': em_counts.get(r[0], 0)} for r in report],
                   'total_units': total_units, 'total_words': total_words,
                   'business_words': biz_words, 'em_dash_ui_files': em_problems,
                   'link_problems': link_problems,
                   'gate': {'login': GATE_LOGIN, 'sha256': GATE_HASH,
                            'pages': len(books) + 1}}, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()
