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
    if (!confirm('کیا آپ واقعی باہر نکلنا چاہتے ہیں؟')) return;
    try { sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* نظر انداز کریں */ }
    var overlay = document.getElementById('gate-overlay');
    var passInput = document.getElementById('gate-password');
    if (passInput) passInput.value = '';
    document.body.classList.add('gate-locked');
    if (overlay) overlay.hidden = false;
    btn.hidden = true;
    var loginInput = document.getElementById('gate-login');
    if (loginInput) loginInput.focus();
  });

  /* لاگ ان ہونے پر بٹن دکھائیں، لاگ آؤٹ پر چھپائیں */
  if (window.MutationObserver) {
    var obs = new MutationObserver(function () { paint(); });
    obs.observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }
  paint();
})();
