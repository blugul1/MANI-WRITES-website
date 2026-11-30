/* مانی رائیٹس شیلف: "باہر نکلیں" بٹن (صرف شیلف پر)
   دبانے پر پہلے پوچھتا ہے، پھر سیشن ختم کر کے لاگ ان سکرین دکھاتا ہے۔
   gate.js کو ہاتھ نہیں لگایا گیا؛ یہ صرف DOM سے کام لیتا ہے۔ */
(function () {
  'use strict';
  var SESSION_KEY = 'mw-auth';
  var btn = document.getElementById('shelf-logout');
  if (!btn) return;

  function isUnlocked() {
    return !document.body.classList.contains('gate-locked');
  }
  function paint() {
    btn.hidden = !isUnlocked();
  }
  btn.addEventListener('click', function () {
    showConfirm();
  });

  /* صفحے کے اندر تصدیقی ڈبہ (براؤزر کے confirm کی جگہ، تاکہ ہر جگہ نظر آئے اور جانچا جا سکے) */
  function showConfirm() {
    if (document.getElementById('shelf-logout-confirm')) return;
    var wrap = document.createElement('div');
    wrap.id = 'shelf-logout-confirm';
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-label', 'باہر نکلنے کی تصدیق');
    wrap.style.cssText = 'position:fixed;inset:0;z-index:200;display:flex;align-items:center;justify-content:center;background:rgba(51,80,63,0.45);';
    var box = document.createElement('div');
    box.style.cssText = 'background:#FDF9F0;border:1px solid #A8C5A0;border-radius:16px;padding:1.4rem 1.6rem;max-width:min(92vw,380px);text-align:center;box-shadow:0 8px 32px rgba(51,80,63,0.25);font-family:inherit;';
    var q = document.createElement('p');
    q.textContent = 'کیا آپ واقعی باہر نکلنا چاہتے ہیں؟';
    q.style.cssText = 'margin:0 0 1rem;font-size:1.05rem;color:#33503F;';
    var yes = document.createElement('button');
    yes.type = 'button';
    yes.textContent = 'جی ہاں، باہر نکلیں';
    yes.style.cssText = 'font-family:inherit;cursor:pointer;border-radius:999px;padding:0.3rem 1.1rem;margin:0 0.3rem;background:#33503F;color:#fff;border:1px solid #33503F;';
    var no = document.createElement('button');
    no.type = 'button';
    no.textContent = 'نہیں، رہنے دیں';
    no.style.cssText = 'font-family:inherit;cursor:pointer;border-radius:999px;padding:0.3rem 1.1rem;margin:0 0.3rem;background:transparent;border:1px solid #A8C5A0;color:#33503F;';
    yes.addEventListener('click', function () { wrap.remove(); doLogout(); });
    no.addEventListener('click', function () { wrap.remove(); });
    wrap.addEventListener('click', function (e) { if (e.target === wrap) wrap.remove(); });
    box.appendChild(q);
    box.appendChild(yes);
    box.appendChild(no);
    wrap.appendChild(box);
    document.body.appendChild(wrap);
    no.focus();
  }

  function doLogout() {
    try { sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* نظر انداز کریں */ }
    var overlay = document.getElementById('gate-overlay');
    var passInput = document.getElementById('gate-password');
    if (passInput) passInput.value = '';
    document.body.classList.add('gate-locked');
    if (overlay) overlay.hidden = false;
    btn.hidden = true;
    var loginInput = document.getElementById('gate-login');
    if (loginInput) loginInput.focus();
  }

  /* لاگ ان ہونے پر بٹن دکھائیں، لاگ آؤٹ پر چھپائیں */
  if (window.MutationObserver) {
    var obs = new MutationObserver(function () { paint(); });
    obs.observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }
  paint();
})();
