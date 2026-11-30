/* مانی رائیٹس: ورق پلٹنے کی آواز (WebAudio، کوئی بیرونی فائل نہیں)
   کاغذ کی ہلکی سرسراہٹ: فلٹر شدہ شور، 0.28 سیکنڈ۔
   صرف ورق پلٹنے پر بجتی ہے (صارف کے اشارے پر)، لوڈ پر کبھی نہیں۔
   ڈیفالٹ آن؛ پسند localStorage میں محفوظ رہتی ہے۔ */
(function () {
  'use strict';
  var KEY = 'mani-writes-sound';
  var enabled = true;
  try { enabled = localStorage.getItem(KEY) !== 'off'; } catch (e) { /* نظر انداز کریں */ }
  var ctx = null;

  function ensureCtx() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { ctx = new AC(); } catch (e) { return null; }
    }
    if (ctx.state === 'suspended') { ctx.resume(); }
    return ctx;
  }

  function playFlip() {
    if (!enabled) return;
    var ac = ensureCtx();
    if (!ac) return;
    var dur = 0.28;
    var len = Math.floor(ac.sampleRate * dur);
    var buf = ac.createBuffer(1, len, ac.sampleRate);
    var d = buf.getChannelData(0);
    for (var i = 0; i < len; i++) {
      d[i] = (Math.random() * 2 - 1) * (1 - i / len) * (1 - i / len);
    }
    var src = ac.createBufferSource();
    src.buffer = buf;
    var bp = ac.createBiquadFilter();
    bp.type = 'bandpass';
    bp.Q.value = 1.1;
    var t = ac.currentTime;
    bp.frequency.setValueAtTime(750, t);
    bp.frequency.exponentialRampToValueAtTime(2600, t + dur);
    var g = ac.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.10, t + 0.06);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(bp);
    bp.connect(g);
    g.connect(ac.destination);
    try { src.start(); } catch (e) { /* نظر انداز کریں */ }
  }

  window.__mwSound = {
    playFlip: playFlip,
    isEnabled: function () { return enabled; },
    setEnabled: function (v) {
      enabled = !!v;
      try { localStorage.setItem(KEY, enabled ? 'on' : 'off'); } catch (e) { /* نظر انداز کریں */ }
    }
  };
})();
