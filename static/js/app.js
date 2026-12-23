document.addEventListener('DOMContentLoaded', () => {
  const loading = document.getElementById('loadingOverlay');
  const showLoading = () => { if (loading) loading.classList.add('active'); };
  const hideLoading = () => { if (loading) loading.classList.remove('active'); };

  // Generic form submit UX: validation feedback + loading state + persistence
  document.querySelectorAll('form[data-enhance="true"]').forEach((form) => {
    const storageKey = `nca-form-${window.location.pathname}`;

    // Restore persisted non-sensitive values (except passwords/csrf tokens)
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
      if (saved && typeof saved === 'object') {
        Object.entries(saved).forEach(([name, value]) => {
          const field = form.elements.namedItem(name);
          if (!field || field.type === 'password' || field.type === 'hidden' || field.type === 'file') return;
          if (field.type === 'checkbox') field.checked = !!value;
          else if (!field.value) field.value = value;
        });
      }
    } catch (e) {}

    const persist = () => {
      const data = {};
      Array.from(form.elements).forEach((el) => {
        if (!el.name || el.type === 'password' || el.type === 'hidden' || el.type === 'file') return;
        if (el.type === 'checkbox') data[el.name] = el.checked;
        else data[el.name] = el.value;
      });
      try { localStorage.setItem(storageKey, JSON.stringify(data)); } catch (e) {}
    };

    form.addEventListener('input', persist);
    form.addEventListener('change', persist);

    form.addEventListener('submit', (e) => {
      // Clear previous client-side messages
      const msg = form.querySelector('[data-form-message]');
      if (msg) msg.textContent = '';

      if (!form.checkValidity()) {
        e.preventDefault();
        if (msg) msg.textContent = 'Please correct the highlighted fields and try again.';
        form.reportValidity();
        return;
      }

      // Loading state on submit buttons
      form.querySelectorAll('button[type="submit"], input[type="submit"]').forEach((btn) => {
        btn.disabled = true;
        if (btn.dataset.loadingText) btn.dataset.originalText = btn.textContent;
        if (btn.dataset.loadingText) btn.textContent = btn.dataset.loadingText;
      });
      showLoading();

      // Clear persisted data on successful submit attempt (server may reject; acceptable for MVP UX)
      try { localStorage.removeItem(storageKey); } catch (err) {}
    });
  });

  // Show/hide password without changing what the user typed
  document.querySelectorAll('[data-password-toggle]').forEach((button) => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.dataset.passwordToggle);
      if (!input) return;
      const showing = input.type === 'text';
      input.type = showing ? 'password' : 'text';
      button.textContent = showing ? 'Show' : 'Hide';
      button.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
    });
  });

  // Hide loading on bfcache restore
  window.addEventListener('pageshow', hideLoading);
});
