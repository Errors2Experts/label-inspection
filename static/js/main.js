/* LabelInspect shared front-end helpers: API client, toasts, dialogs, layout behaviour. */
(function () {
  'use strict';
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const cookie = (name) => (document.cookie.split('; ').find((r) => r.startsWith(name + '=')) || '').split('=')[1] || '';

  /** Turn a DRF error payload into one readable sentence. */
  function messageFrom(data) {
    if (!data) return 'Something went wrong. Please try again.';
    if (typeof data === 'string') return data;
    if (data.detail) return data.detail;
    const first = Object.values(data)[0];
    return Array.isArray(first) ? first[0] : String(first);
  }

  class ApiError extends Error {
    constructor(status, data) { super(messageFrom(data)); this.status = status; this.data = data; }
  }

  /** fetch wrapper: JSON in/out, CSRF header, redirect to login when the session has ended. */
    async function api(url, { method = 'GET', body, auth = true } = {}) {
    const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
    const res = await fetch(url, {
      method, credentials: 'same-origin',
      headers: { Accept: 'application/json', ...(body && !isForm ? { 'Content-Type': 'application/json' } : {}), 'X-CSRFToken': cookie('csrftoken') },
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });
    let data = null;
    try { data = await res.json(); } catch (_) { /* empty body */ }
    if (!res.ok) {
      const sessionEnded = res.status === 401 || (res.status === 403 && /credentials were not provided/i.test((data && data.detail) || ''));
      if (auth && sessionEnded) { location.href = '/login/?next=' + encodeURIComponent(location.pathname); return new Promise(() => {}); }
      throw new ApiError(res.status, data);
    }
    return data;
  }

  function toast(message, kind = '') {
    const el = Object.assign(document.createElement('div'), { className: 'toast ' + kind, textContent: message });
    $('#toasts').appendChild(el);
    setTimeout(() => el.remove(), 4000);
  }

  function confirmDialog({ title, message, confirmText = 'Confirm', danger = false }) {
    return new Promise((resolve) => {
      const back = document.createElement('div');
      back.className = 'modal-back';
      back.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><h3>${esc(title)}</h3><p>${esc(message)}</p>
        <div class="btns"><button class="btn secondary" data-no>Cancel</button>
        <button class="btn ${danger ? 'danger' : ''}" data-yes>${esc(confirmText)}</button></div></div>`;
      const done = (v) => { back.remove(); resolve(v); };
      back.addEventListener('click', (e) => { if (e.target === back || e.target.hasAttribute('data-no')) done(false); if (e.target.hasAttribute('data-yes')) done(true); });
      document.body.appendChild(back);
      $('[data-yes]', back).focus();
    });
  }

  /** Show server-side validation errors next to the matching inputs, or in the form banner. */
  function showErrors(form, err) {
    clearErrors(form);
    const data = err && err.data;
    let banner = '';
    if (data && typeof data === 'object' && !data.detail) {
      Object.entries(data).forEach(([field, msgs]) => {
        const input = form.elements[field];
        const text = Array.isArray(msgs) ? msgs.join(' ') : String(msgs);
        if (!input) { banner = banner || text; return; }
        input.classList.add('invalid');
        const small = Object.assign(document.createElement('div'), { className: 'field-error', textContent: text });
        input.closest('.field').appendChild(small);
      });
    } else {
      banner = (err && err.message) || 'Something went wrong.';
    }
    const box = $('.alert.error', form);
    if (box) { box.textContent = banner; box.hidden = !banner; }
  }
  function clearErrors(form) {
    $$('.field-error', form).forEach((n) => n.remove());
    $$('.invalid', form).forEach((n) => n.classList.remove('invalid'));
    const box = $('.alert.error', form);
    if (box) box.hidden = true;
  }
  function busy(btn, on, label) {
    if (!btn) return;
    if (on) { btn.dataset.label = btn.textContent; btn.textContent = label || 'Please wait...'; } else { btn.textContent = btn.dataset.label || btn.textContent; }
    btn.disabled = on;
  }

  const ROLE_PILL = { admin: 'teal', supervisor: 'amber', inspector: 'gray' };
  const roleLabel = (r) => ({ admin: 'Admin', supervisor: 'Supervisor', inspector: 'Inspector' }[r] || r);
  const rolePill = (r) => `<span class="pill ${ROLE_PILL[r] || 'gray'}">${esc(roleLabel(r))}</span>`;
  const statusPill = (active) => `<span class="pill ${active ? 'green' : 'red'}">${active ? 'Active' : 'Inactive'}</span>`;
  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : 'Never');
  const safeNext = (n) => (n && n.startsWith('/') && !n.startsWith('//') ? n : '/dashboard/');
  const userEl = $('#lip-user');
  const user = userEl ? JSON.parse(userEl.textContent) : null;

  async function logout() {
    try { await api('/api/auth/logout/', { method: 'POST' }); } finally { location.href = '/login/'; }
  }

  document.addEventListener('click', (e) => {
    const soon = e.target.closest('[data-soon]');
    if (soon) { e.preventDefault(); toast(soon.dataset.soon + ' is part of an upcoming module.'); }
    if (e.target.closest('[data-logout]')) logout();
    if (e.target.closest('#menuBtn')) $('#sidebar').classList.toggle('open');
    const trigger = e.target.closest('.user-trigger');
    const menu = $('.user-dropdown');
    if (menu) menu.hidden = trigger ? !menu.hidden : true;
  });

  /** Add a show / hide (eye) button to every password box so people can check what they typed. */
  const EYE = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  const EYE_OFF = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17.94 17.94A10.94 10.94 0 0 1 12 19c-7 0-11-7-11-7a19.8 19.8 0 0 1 5.06-5.94M9.9 4.24A10.9 10.9 0 0 1 12 4c7 0 11 7 11 7a19.9 19.9 0 0 1-3.17 4.19M14.12 14.12a3 3 0 1 1-4.24-4.24M1 1l22 22"/></svg>';
  function addPasswordToggles(root = document) {
    $$('input[type=password]', root).forEach((input) => {
      if (input.dataset.eye) return;
      input.dataset.eye = '1';
      const wrap = document.createElement('div');
      wrap.className = 'pw-wrap';
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pw-eye';
      btn.setAttribute('aria-label', 'Show password');
      btn.setAttribute('aria-pressed', 'false');
      btn.innerHTML = EYE;
      btn.addEventListener('click', () => {
        const show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.innerHTML = show ? EYE_OFF : EYE;
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        btn.setAttribute('aria-pressed', String(show));
      });
      wrap.appendChild(btn);
    });
  }
  addPasswordToggles();

  window.LIP = { addPasswordToggles, $, $$, esc, api, ApiError, toast, confirm: confirmDialog, showErrors, clearErrors, busy, rolePill, statusPill, roleLabel, fmtDate, safeNext, user };
})();
