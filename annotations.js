/* مانی رائیٹس ایڈٹ سسٹم: نمایاں کریں، حاشیہ، تبدیلی کی ہدایت، ایکسپورٹ
   نوٹس براؤزر کے localStorage میں محفوظ رہتے ہیں۔
   ایکسپورٹ سے تمام کتابوں کے نوٹس ایک مارک ڈاؤن فائل میں مل جاتے ہیں۔ */
(function () {
  'use strict';
  var KEY = 'mani-writes-notes-v1';
  var bodyEl = document.body;
  var SLUG = bodyEl.getAttribute('data-book-slug') || '';
  var BOOK_TITLE = bodyEl.getAttribute('data-book-title') || '';
  var readerBody = document.querySelector('.reader-body');
  var toolbar = document.getElementById('note-toolbar');
  var dialog = document.getElementById('note-dialog');
  var panel = document.getElementById('notes-panel');
  var listEl = document.getElementById('notes-list');
  var countEl = document.getElementById('notes-count');
  var toastEl = document.getElementById('note-toast');
  var TYPE_LABEL = { highlight: 'نمایاں', note: 'حاشیہ', change: 'تبدیلی کی ہدایت' };

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || '[]'); }
    catch (e) { return []; }
  }
  function save(notes) {
    try { localStorage.setItem(KEY, JSON.stringify(notes)); } catch (e) { /* نظر انداز کریں */ }
  }
  function uid() {
    return 'n' + Date.now().toString(36) + Math.floor(Math.random() * 10000).toString(36);
  }
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.hidden = false;
    setTimeout(function () { toastEl.hidden = true; }, 2200);
  }
  function chapterOf(el) {
    var sec = el.closest('section.unit');
    if (!sec) return { id: '', title: '' };
    var h = sec.querySelector('h2');
    return { id: sec.id, title: h ? h.textContent.trim() : '' };
  }

  /* --- انتخاب کو نشان زد کرنا --- */
  function wrapRange(range, markClass, noteId) {
    var startNode = range.startContainer;
    var endNode = range.endContainer;
    if (startNode.nodeType === 3 && range.startOffset > 0) {
      startNode.splitText(range.startOffset);
      range.setStart(startNode.nextSibling, 0);
    }
    if (endNode.nodeType === 3 && range.endOffset < endNode.length) {
      endNode.splitText(range.endOffset);
    }
    var walker = document.createTreeWalker(readerBody, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        if (!node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        return range.intersectsNode(node) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    var nodes = [];
    var n;
    while ((n = walker.nextNode())) nodes.push(n);
    var marks = [];
    nodes.forEach(function (tn) {
      var mark = document.createElement('mark');
      mark.className = markClass;
      if (noteId) mark.setAttribute('data-note-id', noteId);
      tn.parentNode.replaceChild(mark, tn);
      mark.appendChild(tn);
      marks.push(mark);
    });
    return marks;
  }
  function findTextRange(container, quote) {
    var walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT);
    var nodes = [];
    var tn;
    while ((tn = walker.nextNode())) nodes.push(tn);
    var full = nodes.map(function (x) { return x.nodeValue; }).join('');
    var at = full.indexOf(quote);
    if (at < 0) return null;
    var end = at + quote.length;
    var startNode = null, startOff = 0, endNode = null, endOff = 0;
    var pos = 0;
    for (var i = 0; i < nodes.length; i++) {
      var len = nodes[i].nodeValue.length;
      if (startNode === null && at >= pos && at <= pos + len) {
        startNode = nodes[i]; startOff = at - pos;
      }
      if (end >= pos && end <= pos + len) {
        endNode = nodes[i]; endOff = end - pos;
        break;
      }
      pos += len;
    }
    if (!startNode || !endNode) return null;
    var r = document.createRange();
    r.setStart(startNode, startOff);
    r.setEnd(endNode, endOff);
    return r;
  }

  /* --- نوٹ بنانا --- */
  var pending = null; // {range, text, pid, chapter}
  function hideToolbar() { if (toolbar) toolbar.hidden = true; }
  function currentSelection() {
    var sel = window.getSelection();
    if (!sel || sel.isCollapsed || sel.rangeCount === 0) return null;
    var range = sel.getRangeAt(0);
    if (!readerBody.contains(range.commonAncestorContainer)) return null;
    var text = sel.toString().replace(/\s+/g, ' ').trim();
    if (!text) return null;
    return { range: range, text: text };
  }
  function showToolbar(sel) {
    if (!toolbar) return;
    var rect = sel.range.getBoundingClientRect();
    toolbar.hidden = false;
    var top = window.scrollY + rect.top - toolbar.offsetHeight - 8;
    var left = window.scrollX + Math.min(Math.max(rect.left, 8), window.innerWidth - toolbar.offsetWidth - 8);
    toolbar.style.top = Math.max(window.scrollY + 8, top) + 'px';
    toolbar.style.left = left + 'px';
  }
  document.addEventListener('mouseup', function () {
    if (dialog && !dialog.hidden) return;
    var sel = currentSelection();
    if (sel) showToolbar(sel); else hideToolbar();
  });
  document.addEventListener('mousedown', function (e) {
    if (toolbar && !toolbar.hidden && !toolbar.contains(e.target)) hideToolbar();
  });

  function addNote(type, text) {
    if (!pending) return;
    var notes = load();
    var note = {
      id: uid(), book: SLUG, bookTitle: BOOK_TITLE,
      chapter: pending.chapter.title, chapterId: pending.chapter.id,
      type: type, quote: pending.text, text: text || '',
      pid: pending.pid, created: new Date().toISOString()
    };
    var marks = wrapRange(pending.range, 'hl-' + type, note.id);
    if (!marks.length) { toast('انتخاب نشان زد نہ ہو سکا'); return; }
    notes.push(note);
    save(notes);
    renderPanel();
    toast(type === 'highlight' ? 'نمایاں کر دیا گیا' : 'نوٹ محفوظ ہو گیا');
    window.getSelection().removeAllRanges();
    hideToolbar();
    pending = null;
  }
  function openDialog(type) {
    var sel = currentSelection();
    if (!sel) return;
    var anchor = sel.range.startContainer.nodeType === 1
      ? sel.range.startContainer : sel.range.startContainer.parentElement;
    var pidEl = anchor.closest ? anchor.closest('[data-pid]') : null;
    pending = {
      range: sel.range.cloneRange(), text: sel.text,
      pid: pidEl ? pidEl.getAttribute('data-pid') : '',
      chapter: chapterOf(anchor)
    };
    document.getElementById('note-dialog-title').textContent =
      type === 'note' ? 'حاشیہ لکھیں' : 'تبدیلی کی ہدایت لکھیں';
    document.getElementById('note-dialog-label').textContent =
      type === 'note' ? 'اپنا حاشیہ لکھیں' : 'کیا بدلنا ہے اور کیسے، لکھیں';
    var q = document.getElementById('note-dialog-quote');
    q.textContent = 'اقتباس: ' + (pending.text.length > 160 ? pending.text.slice(0, 160) + '...' : pending.text);
    document.getElementById('note-dialog-text').value = '';
    dialog.dataset.type = type;
    dialog.hidden = false;
    document.getElementById('note-dialog-text').focus();
  }
  if (toolbar) toolbar.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-act]');
    if (!btn) return;
    var act = btn.getAttribute('data-act');
    if (act === 'highlight') {
      var sel = currentSelection();
      if (!sel) return;
      var anchor = sel.range.startContainer.nodeType === 1
        ? sel.range.startContainer : sel.range.startContainer.parentElement;
      var pidEl = anchor.closest ? anchor.closest('[data-pid]') : null;
      pending = {
        range: sel.range.cloneRange(), text: sel.text,
        pid: pidEl ? pidEl.getAttribute('data-pid') : '',
        chapter: chapterOf(anchor)
      };
      addNote('highlight', '');
    } else {
      openDialog(act);
    }
  });
  var saveBtn = document.getElementById('note-dialog-save');
  if (saveBtn) saveBtn.addEventListener('click', function () {
    var text = document.getElementById('note-dialog-text').value.trim();
    var type = dialog.dataset.type || 'note';
    if (!text) { toast('پہلے کچھ لکھیں'); return; }
    dialog.hidden = true;
    addNote(type, text);
  });
  var cancelBtn = document.getElementById('note-dialog-cancel');
  if (cancelBtn) cancelBtn.addEventListener('click', function () {
    dialog.hidden = true; pending = null; hideToolbar();
    window.getSelection().removeAllRanges();
  });

  /* --- سائیڈ پینل --- */
  function renderPanel() {
    if (!listEl) return;
    var notes = load().filter(function (x) { return x.book === SLUG; });
    countEl.textContent = notes.length ? '(' + notes.length + ')' : '';
    if (!notes.length) {
      listEl.innerHTML = '<p class="notes-panel-hint">ابھی کوئی نوٹ نہیں۔ کتاب میں سے کوئی عبارت منتخب کریں۔</p>';
      return;
    }
    listEl.innerHTML = '';
    notes.forEach(function (note) {
      var div = document.createElement('div');
      div.className = 'note-item';
      var quote = note.quote.length > 120 ? note.quote.slice(0, 120) + '...' : note.quote;
      var textHtml = note.text ? '<p class="note-text"></p>' : '';
      div.innerHTML =
        '<span class="note-badge type-' + note.type + '">' + TYPE_LABEL[note.type] + '</span>' +
        '<p class="note-chapter"></p>' +
        '<p class="note-quote"></p>' + textHtml +
        '<div class="note-actions">' +
        '<button type="button" data-jump="' + note.id + '">عبارت دیکھیں</button>' +
        '<button type="button" data-del="' + note.id + '">حذف کریں</button>' +
        '</div>';
      div.querySelector('.note-chapter').textContent = note.chapter || '';
      div.querySelector('.note-quote').textContent = '"' + quote + '"';
      if (note.text) div.querySelector('.note-text').textContent = note.text;
      listEl.appendChild(div);
    });
  }
  listEl.addEventListener('click', function (e) {
    var jump = e.target.closest('button[data-jump]');
    var del = e.target.closest('button[data-del]');
    if (jump) {
      var id = jump.getAttribute('data-jump');
      var mark = document.querySelector('mark[data-note-id="' + id + '"]');
      if (mark) {
        mark.scrollIntoView({ behavior: 'smooth', block: 'center' });
        mark.classList.add('hl-flash');
        setTimeout(function () { mark.classList.remove('hl-flash'); }, 2000);
      } else {
        toast('یہ عبارت اس صفحے پر نہیں ملی');
      }
    }
    if (del) {
      var id2 = del.getAttribute('data-del');
      document.querySelectorAll('mark[data-note-id="' + id2 + '"]').forEach(function (m) {
        var parent = m.parentNode;
        while (m.firstChild) parent.insertBefore(m.firstChild, m);
        parent.removeChild(m);
        parent.normalize();
      });
      save(load().filter(function (x) { return x.id !== id2; }));
      renderPanel();
      toast('نوٹ حذف کر دیا گیا');
    }
  });
  var toggle = document.getElementById('notes-toggle');
  if (toggle) toggle.addEventListener('click', function () {
    panel.hidden = !panel.hidden;
    if (!panel.hidden) renderPanel();
  });
  var closeBtn = document.getElementById('notes-panel-close');
  if (closeBtn) closeBtn.addEventListener('click', function () { panel.hidden = true; });
  var clearBtn = document.getElementById('notes-clear-book');
  if (clearBtn) clearBtn.addEventListener('click', function () {
    if (!confirm('اس کتاب کے تمام نوٹس حذف کر دیے جائیں؟')) return;
    document.querySelectorAll('mark[data-note-id]').forEach(function (m) {
      var parent = m.parentNode;
      while (m.firstChild) parent.insertBefore(m.firstChild, m);
      parent.removeChild(m);
      parent.normalize();
    });
    save(load().filter(function (x) { return x.book !== SLUG; }));
    renderPanel();
    toast('اس کتاب کے نوٹس صاف کر دیے گئے');
  });

  /* --- ایکسپورٹ --- */
  function exportNotes() {
    var notes = load();
    if (!notes.length) { toast('کوئی نوٹ نہیں ہے'); return; }
    var lines = [];
    lines.push('# مانی رائیٹس: نوٹس اور تبدیلی کی ہدایات');
    lines.push('');
    lines.push('کل نوٹس: ' + notes.length);
    lines.push('');
    notes.forEach(function (note, i) {
      lines.push('## ' + (i + 1) + '۔ کتاب: ' + note.bookTitle + ' ۔ باب: ' + (note.chapter || ''));
      lines.push('قسم: ' + TYPE_LABEL[note.type]);
      lines.push('اقتباس: "' + note.quote + '"');
      if (note.text) lines.push('نوٹ: ' + note.text);
      if (note.pid) lines.push('پیراگراف: ' + note.pid);
      lines.push('تاریخ: ' + note.created.slice(0, 10));
      lines.push('');
      lines.push('---');
      lines.push('');
    });
    var blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'mani-writes-notes.md';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    toast('نوٹس ڈاؤن لوڈ ہو گئے');
  }
  var exp1 = document.getElementById('export-notes');
  if (exp1) exp1.addEventListener('click', exportNotes);
  var exp2 = document.getElementById('export-notes-panel');
  if (exp2) exp2.addEventListener('click', exportNotes);

  /* --- محفوظ شدہ نوٹس واپس لگائیں --- */
  function restore() {
    var notes = load().filter(function (x) { return x.book === SLUG; });
    notes.forEach(function (note) {
      var container = null;
      if (note.pid) {
        container = document.querySelector('[data-pid="' + note.pid + '"]');
      }
      if (!container && note.chapterId) {
        container = document.getElementById(note.chapterId);
      }
      if (!container) container = readerBody;
      var range = findTextRange(container, note.quote);
      if (!range) return;
      wrapRange(range, 'hl-' + note.type, note.id);
    });
    renderPanel();
  }
  restore();
})();
