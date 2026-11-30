/* مانی رائیٹس لاگ ان گیٹ: مشترکہ لاگ ان اور پاس ورڈ۔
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
