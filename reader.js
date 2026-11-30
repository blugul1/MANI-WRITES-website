/* مانی رائیٹس ریڈر: خط کا سائز اور پیش رفت کی پٹی */
(function () {
  var body = document.querySelector('.reader-body');
  var bar = document.getElementById('progress-bar');
  var KEY = 'mani-writes-font-size';
  var sizes = [18, 20, 22, 24];
  var idx = 1;
  try {
    var saved = parseInt(localStorage.getItem(KEY), 10);
    if (sizes.indexOf(saved) >= 0) idx = sizes.indexOf(saved);
  } catch (e) { /* localStorage دستیاب نہیں */ }
  function apply() {
    if (!body) return;
    body.style.fontSize = sizes[idx] + 'px';
    try { localStorage.setItem(KEY, String(sizes[idx])); } catch (e) { /* نظر انداز کریں */ }
  }
  var smaller = document.getElementById('font-smaller');
  var bigger = document.getElementById('font-bigger');
  if (smaller) smaller.addEventListener('click', function () {
    if (idx > 0) { idx--; apply(); }
  });
  if (bigger) bigger.addEventListener('click', function () {
    if (idx < sizes.length - 1) { idx++; apply(); }
  });
  apply();
  function onScroll() {
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    var p = max > 0 ? (h.scrollTop / max) * 100 : 0;
    if (bar) bar.style.width = p + '%';
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
})();
