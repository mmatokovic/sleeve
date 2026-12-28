const syncPressedState = function () {
  const dark = document.documentElement.classList.contains('dark');
  document.querySelectorAll('[data-theme-toggle]').forEach(function (toggle) {
    toggle.setAttribute('aria-pressed', String(dark));
  });
};

export const init = function () {
  syncPressedState();
  document.addEventListener('turbo:load', syncPressedState);

  document.addEventListener('click', function (event) {
    if (!event.target.closest('[data-theme-toggle]')) {
      return;
    }
    const dark = document.documentElement.classList.toggle('dark');
    syncPressedState();
    try {
      localStorage.setItem('theme', dark ? 'dark' : 'light');
    } catch (e) {
      return;
    }
  });
};
