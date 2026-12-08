document.addEventListener('submit', async (event) => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement) || !form.matches('[data-like-form]') || !window.fetch) {
    return;
  }

  event.preventDefault();

  const button = form.querySelector('button[type="submit"]');
  const count = form.querySelector('[data-like-count]');
  const errorMessage = form.querySelector('[data-like-error]');
  if (!button || !count || button.disabled) {
    return;
  }

  button.disabled = true;
  if (errorMessage) {
    errorMessage.hidden = true;
    errorMessage.textContent = '';
  }

  try {
    const response = await fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: {
        'Accept': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
      credentials: 'same-origin',
    });
    if (!response.ok) {
      throw new Error(`Like request failed with status ${response.status}`);
    }

    const result = await response.json();
    if (typeof result.liked !== 'boolean' || !Number.isInteger(result.like_count)) {
      throw new Error('Like response was invalid');
    }

    button.classList.toggle('liked', result.liked);
    button.setAttribute('aria-pressed', String(result.liked));
    button.setAttribute(
      'aria-label',
      `${result.liked ? 'Unlike' : 'Like'} ${button.dataset.likeTitle}`,
    );
    count.textContent = result.like_count;
  } catch (error) {
    console.error('Could not update like:', error);
    if (errorMessage) {
      errorMessage.textContent = 'Could not update like. Please try again.';
      errorMessage.hidden = false;
    }
  } finally {
    button.disabled = false;
  }
});
