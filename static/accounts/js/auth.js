/* Login page. */
(function () {
  'use strict';
  const { $, api, showErrors, clearErrors, busy, safeNext } = LIP;

  function bind(id, handler) {
    const form = $(id);
    if (!form) return;
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      clearErrors(form);
      const btn = $('button[type=submit]', form);
      busy(btn, true);
      try { await handler(form, Object.fromEntries(new FormData(form))); } catch (err) { showErrors(form, err); } finally { busy(btn, false); }
    });
  }

  bind('#login-form', async (form, v) => {
    if (!v.identifier.trim() || !v.password) throw { message: 'Please enter your username/email and password.' };
    await api('/api/auth/login/', { method: 'POST', body: { identifier: v.identifier, password: v.password }, auth: false });
    location.href = safeNext(new URLSearchParams(location.search).get('next'));
  });
})();
