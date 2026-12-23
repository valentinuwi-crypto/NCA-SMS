/* NCA-School-Management-System - progressive enhancement for forms and navigation. */
document.addEventListener('DOMContentLoaded', () => {
  const loadingOverlay = document.getElementById('loadingOverlay');
  const setLoading = (active) => {
    if (loadingOverlay) loadingOverlay.classList.toggle('active', active);
  };

  const persistableTypes = new Set(['checkbox', 'text', 'search', 'email', 'tel', 'url', 'number', 'date', 'datetime-local', 'time', 'month', 'week', 'select-one', 'select-multiple', 'textarea']);
  const isPersistable = (field) => (
    Boolean(field.name) &&
    !['password', 'hidden', 'file', 'submit', 'button', 'reset'].includes(field.type) &&
    (field.tagName === 'SELECT' || field.tagName === 'TEXTAREA' || persistableTypes.has(field.type))
  );
  const storageKeyFor = (form) => `nca-form-${window.location.pathname}`;

  const restoreFormValues = (form) => {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKeyFor(form)) || 'null');
      if (!saved || typeof saved !== 'object') return;

      Object.entries(saved).forEach(([name, value]) => {
        const field = form.elements.namedItem(name);
        if (!field || !isPersistable(field)) return;
        if (field.type === 'checkbox') field.checked = Boolean(value);
        else if (!field.value) field.value = value;
      });
    } catch {
      /* Storage can be unavailable or contain invalid JSON; restore is optional. */
    }
  };

  const persistFormValues = (form) => {
    const data = {};
    Array.from(form.elements).forEach((field) => {
      if (!isPersistable(field)) return;
      if (field.type === 'checkbox') data[field.name] = field.checked;
      else data[field.name] = field.value;
    });
    try {
      localStorage.setItem(storageKeyFor(form), JSON.stringify(data));
    } catch {
      /* Ignore quota/privacy-mode errors; persistence is an optional enhancement. */
    }
  };

  document.querySelectorAll('form[data-enhance="true"]').forEach((form) => {
    restoreFormValues(form);
    form.addEventListener('input', () => persistFormValues(form));
    form.addEventListener('change', () => persistFormValues(form));

    form.addEventListener('submit', (event) => {
      const message = form.querySelector('[data-form-message]');
      if (message) message.textContent = '';

      if (!form.checkValidity()) {
        event.preventDefault();
        if (message) message.textContent = 'Please correct the highlighted fields and try again.';
        form.reportValidity();
        return;
      }

      form.querySelectorAll('button[type="submit"], input[type="submit"]').forEach((button) => {
        if (button.dataset.loadingText) {
          button.dataset.originalText = button.textContent;
          button.textContent = button.dataset.loadingText;
        }
        button.disabled = true;
      });
      setLoading(true);

      try {
        localStorage.removeItem(storageKeyFor(form));
      } catch {
        /* Ignore storage errors; the form still submits normally. */
      }
    });
  });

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

  /* -----------------------------------------------------------------------
   * Public landing page enhancements
   * -------------------------------------------------------------------- */
  const landing = document.querySelector('[data-landing]');
  if (landing) {
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    landing.classList.add('is-enhanced');

    // Scroll reveal
    const revealItems = Array.from(landing.querySelectorAll('[data-reveal]'));
    if (reduceMotion || !('IntersectionObserver' in window)) {
      revealItems.forEach((item) => item.classList.add('is-visible'));
    } else {
      const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('is-visible');
          revealObserver.unobserve(entry.target);
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
      revealItems.forEach((item) => revealObserver.observe(item));
    }

    // Animated counters
    const counters = Array.from(landing.querySelectorAll('[data-count]'));
    if (!reduceMotion && counters.length && 'IntersectionObserver' in window) {
      const animateCounter = (element) => {
        const target = Number(element.dataset.count);
        if (!Number.isFinite(target)) return;
        const duration = 1100;
        const start = performance.now();
        const tick = (now) => {
          const progress = Math.min((now - start) / duration, 1);
          const eased = 1 - Math.pow(1 - progress, 3);
          element.textContent = String(Math.round(target * eased));
          if (progress < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      };
      const counterObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          animateCounter(entry.target);
          counterObserver.unobserve(entry.target);
        });
      }, { threshold: 0.5 });
      counters.forEach((counter) => {
        counter.textContent = '0';
        counterObserver.observe(counter);
      });
    }

    // Accessible tabs (hero preview and staff roles)
    const setupTabs = (root, tabKey, panelKey) => {
      if (!root) return;
      const tabs = Array.from(root.querySelectorAll('[role="tab"]'));
      const panels = Array.from(root.querySelectorAll('[role="tabpanel"]'));
      if (!tabs.length) return;

      const activate = (name) => {
        tabs.forEach((tab) => {
          const active = tab.dataset[tabKey] === name;
          tab.classList.toggle('is-active', active);
          tab.setAttribute('aria-selected', String(active));
          tab.tabIndex = active ? 0 : -1;
        });
        panels.forEach((panel) => {
          panel.classList.toggle('is-active', panel.dataset[panelKey] === name);
        });
      };

      tabs.forEach((tab) => {
        tab.tabIndex = tab.classList.contains('is-active') ? 0 : -1;
        tab.addEventListener('click', () => activate(tab.dataset[tabKey]));
      });

      const tablist = tabs[0].closest('[role="tablist"]');
      if (!tablist) return;
      tablist.addEventListener('keydown', (event) => {
        if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) return;
        const current = tabs.findIndex((tab) => tab.classList.contains('is-active'));
        if (current < 0) return;
        event.preventDefault();
        let next = current;
        if (event.key === 'ArrowRight') next = (current + 1) % tabs.length;
        else if (event.key === 'ArrowLeft') next = (current - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') next = 0;
        else if (event.key === 'End') next = tabs.length - 1;
        activate(tabs[next].dataset[tabKey]);
        tabs[next].focus();
      });
    };

    setupTabs(landing.querySelector('[data-preview]'), 'previewTab', 'previewPanel');
    setupTabs(landing.querySelector('[data-roles]'), 'roleTab', 'rolePanel');

    // Module category filter
    const filterButtons = Array.from(landing.querySelectorAll('[data-filter]'));
    const moduleCards = Array.from(landing.querySelectorAll('.lp-module-card'));
    const filterStatus = landing.querySelector('[data-filter-status]');
    if (filterButtons.length && moduleCards.length) {
      filterButtons.forEach((button) => {
        button.addEventListener('click', () => {
          const category = button.dataset.filter;
          filterButtons.forEach((other) => {
            const active = other === button;
            other.classList.toggle('is-active', active);
            other.setAttribute('aria-pressed', String(active));
          });
          let shown = 0;
          moduleCards.forEach((card) => {
            const visible = category === 'all' || card.dataset.category === category;
            card.hidden = !visible;
            if (!visible) return;
            shown += 1;
            card.classList.add('is-visible');
            if (!reduceMotion && typeof card.animate === 'function') {
              card.animate(
                [
                  { opacity: 0, transform: 'translateY(10px)' },
                  { opacity: 1, transform: 'none' },
                ],
                { duration: 320, easing: 'cubic-bezier(.22, 1, .36, 1)' }
              );
            }
          });
          if (filterStatus) {
            filterStatus.textContent = `Showing ${shown} ${shown === 1 ? 'module' : 'modules'}.`;
          }
        });
      });
    }

    // FAQ accordion (one answer open at a time)
    const faqItems = Array.from(landing.querySelectorAll('.lp-faq-item'));
    if (faqItems.length) {
      faqItems.forEach((item) => {
        const answer = item.querySelector('.lp-faq-a');
        if (answer) answer.setAttribute('aria-hidden', 'true');
      });
      faqItems.forEach((item) => {
        const button = item.querySelector('.lp-faq-q');
        const answer = item.querySelector('.lp-faq-a');
        if (!button || !answer) return;
        button.addEventListener('click', () => {
          const willOpen = !item.classList.contains('is-open');
          faqItems.forEach((other) => {
            other.classList.remove('is-open');
            const otherButton = other.querySelector('.lp-faq-q');
            const otherAnswer = other.querySelector('.lp-faq-a');
            if (otherButton) otherButton.setAttribute('aria-expanded', 'false');
            if (otherAnswer) otherAnswer.setAttribute('aria-hidden', 'true');
          });
          if (willOpen) {
            item.classList.add('is-open');
            button.setAttribute('aria-expanded', 'true');
            answer.setAttribute('aria-hidden', 'false');
          }
        });
      });
    }

    // Pointer-tracking spotlight on cards (hover-capable devices only)
    const spotlights = Array.from(landing.querySelectorAll('.lp-spotlight'));
    if (spotlights.length && window.matchMedia('(hover: hover)').matches) {
      spotlights.forEach((card) => {
        card.addEventListener('pointermove', (event) => {
          const rect = card.getBoundingClientRect();
          card.style.setProperty('--mx', `${event.clientX - rect.left}px`);
          card.style.setProperty('--my', `${event.clientY - rect.top}px`);
        });
      });
    }

    // Smooth in-page navigation
    landing.querySelectorAll('a[href^="#"]').forEach((link) => {
      link.addEventListener('click', (event) => {
        const targetId = link.getAttribute('href').slice(1);
        const target = targetId ? document.getElementById(targetId) : null;
        if (!target) return;
        event.preventDefault();
        target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
        history.replaceState(null, '', `#${targetId}`);
        target.setAttribute('tabindex', '-1');
        target.focus({ preventScroll: true });
      });
    });

    // Back to top
    const backToTop = landing.querySelector('[data-back-to-top]');
    if (backToTop) {
      const toggleBackToTop = () => {
        backToTop.classList.toggle('is-visible', window.scrollY > 480);
      };
      window.addEventListener('scroll', toggleBackToTop, { passive: true });
      toggleBackToTop();
      backToTop.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
        const heading = landing.querySelector('#lp-title');
        if (heading) heading.focus({ preventScroll: true });
      });
    }
  }

  // Restore UI state when the browser returns from its back/forward cache.
  window.addEventListener('pageshow', () => {
    setLoading(false);
    document.querySelectorAll('button[data-original-text]').forEach((button) => {
      button.disabled = false;
      button.textContent = button.dataset.originalText;
      delete button.dataset.originalText;
    });
  });
});
