(() => {
  let navigating = false;

  function isInternalPage(url) {
    if (url.origin !== window.location.origin) {
      return false;
    }

    return !(
      url.pathname === '/admin' ||
      url.pathname.startsWith('/admin/') ||
      url.pathname === '/static' ||
      url.pathname.startsWith('/static/') ||
      url.pathname === '/media' ||
      url.pathname.startsWith('/media/')
    );
  }

  function showNavigationError() {
    const container = document.querySelector('.content') || document.body;
    let message = container.querySelector('[data-navigation-error]');

    if (!message) {
      message = document.createElement('div');
      message.className = 'message error';
      message.setAttribute('role', 'alert');
      message.dataset.navigationError = 'true';
      container.prepend(message);
    }

    message.textContent = 'Could not complete the request. Check your connection and try again.';
  }

  function renderPage(html, status) {
    const page = new DOMParser().parseFromString(html, 'text/html');
    const isAppPage = page.querySelector('.main-col') && page.querySelector('main.content');

    if (status >= 400 || !isAppPage) {
      document.documentElement.innerHTML = page.documentElement.innerHTML;
      return;
    }

    document.title = page.title;
    document.body.className = page.body.className;
    document.body.innerHTML = page.body.innerHTML;
  }

  async function navigate(url, options) {
    if (navigating) {
      return;
    }

    const method = options.method || 'GET';
    const currentUrl = new URL(window.location.href);
    navigating = true;
    document.body.classList.add('is-navigating');

    try {
      const response = await fetch(url.href, {
        method,
        body: options.body || null,
        credentials: 'same-origin',
        cache: method === 'GET' ? 'no-store' : 'default',
        headers: {
          Accept: 'text/html',
          'X-Requested-With': 'XMLHttpRequest',
        },
      });
      const html = await response.text();
      const nextUrl = new URL(response.url || url.href, currentUrl);

      if (nextUrl.origin !== currentUrl.origin) {
        window.location.assign(nextUrl.href);
        return;
      }

      if (options.historyMode === 'push') {
        history.replaceState({ scrollY: window.scrollY }, '', currentUrl.href);
        if (nextUrl.href === currentUrl.href) {
          history.replaceState({ scrollY: window.scrollY }, '', nextUrl.href);
        } else {
          history.pushState({ scrollY: 0 }, '', nextUrl.href);
        }
      } else if (options.historyMode === 'none' && nextUrl.href !== currentUrl.href) {
        history.replaceState({ scrollY: options.restoreScroll || 0 }, '', nextUrl.href);
      }

      renderPage(html, response.status);

      if (Number.isInteger(options.restoreScroll)) {
        window.scrollTo(0, options.restoreScroll);
      } else if (nextUrl.hash) {
        const id = decodeURIComponent(nextUrl.hash.slice(1));
        document.getElementById(id)?.scrollIntoView();
      } else if (
        method === 'GET' ||
        nextUrl.pathname !== currentUrl.pathname ||
        nextUrl.search !== currentUrl.search
      ) {
        window.scrollTo(0, 0);
      }
    } catch (error) {
      console.error('In-app navigation failed:', error);
      showNavigationError();
    } finally {
      navigating = false;
      document.body.classList.remove('is-navigating');
    }
  }

  document.addEventListener('click', (event) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }

    const link = event.target instanceof Element ? event.target.closest('a') : null;
    if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) {
      return;
    }

    const url = new URL(link.href, window.location.href);
    if (!isInternalPage(url)) {
      return;
    }

    if (
      url.pathname === window.location.pathname &&
      url.search === window.location.search &&
      url.hash
    ) {
      return;
    }

    event.preventDefault();
    if (!navigating && url.href !== window.location.href) {
      navigate(url, { historyMode: 'push' });
    }
  });

  document.addEventListener('submit', (event) => {
    if (event.defaultPrevented) {
      return;
    }

    const form = event.target;
    if (
      !(form instanceof HTMLFormElement) ||
      (form.target && form.target !== '_self')
    ) {
      return;
    }

    const method = form.method.toUpperCase();
    const url = new URL(form.action || window.location.href, window.location.href);
    if (!['GET', 'POST'].includes(method) || !isInternalPage(url)) {
      return;
    }

    event.preventDefault();
    if (navigating) {
      return;
    }

    const data = new FormData(form);
    if (event.submitter && event.submitter.name) {
      data.append(event.submitter.name, event.submitter.value);
    }

    if (method === 'GET') {
      const query = new URLSearchParams();
      for (const [name, value] of data.entries()) {
        if (typeof value === 'string') {
          query.append(name, value);
        }
      }
      url.search = query.toString();
      navigate(url, { method, historyMode: 'push' });
    } else {
      navigate(url, { method, body: data, historyMode: 'push' });
    }
  });

  window.addEventListener('popstate', (event) => {
    navigate(new URL(window.location.href), {
      historyMode: 'none',
      restoreScroll: event.state && Number.isInteger(event.state.scrollY) ? event.state.scrollY : 0,
    });
  });
})();
