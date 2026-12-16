// Tema claro/oscuro y menú móvil.
type Theme = 'light' | 'dark';

function currentTheme(): Theme {
  return document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
}

function paintToggle(btn: HTMLElement, t: Theme): void {
  btn.setAttribute('aria-label', t === 'dark' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro');
  btn.querySelector('.theme-icon-sun')?.classList.toggle('hidden', t !== 'dark');
  btn.querySelector('.theme-icon-moon')?.classList.toggle('hidden', t === 'dark');
}

/** Pinta el tramo recorrido de cada barra (variable --fill de .range). */
export function paintRange(el: HTMLInputElement): void {
  const min = Number(el.min || 0), max = Number(el.max || 100), v = Number(el.value);
  const f = max > min ? ((v - min) / (max - min)) * 100 : 0;
  el.style.setProperty('--fill', `${Math.max(0, Math.min(100, f))}%`);
}

function paintRangesIn(root: ParentNode): void {
  root.querySelectorAll<HTMLInputElement>('input.range').forEach(paintRange);
}

export function initChrome(): void {
  paintRangesIn(document);
  // Cualquier input (también los que el código dispara sobre el formulario) repinta sus barras.
  document.addEventListener('input', (e) => {
    const t = e.target as HTMLElement | null;
    if (!t) return;
    if (t instanceof HTMLInputElement && t.classList.contains('range')) paintRange(t);
    else paintRangesIn(t.closest('form') ?? t);
  }, true);
  window.addEventListener('load', () => paintRangesIn(document));

  const toggle = document.querySelector<HTMLElement>('[data-theme-toggle]');
  if (toggle) {
    paintToggle(toggle, currentTheme());
    toggle.addEventListener('click', () => {
      const next: Theme = currentTheme() === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem('theme', next); } catch { /* sin almacenamiento */ }
      paintToggle(toggle, next);
      window.dispatchEvent(new CustomEvent('themechange', { detail: next }));
    });
  }

  const menuBtn = document.querySelector<HTMLButtonElement>('[data-menu-toggle]');
  const menu = document.getElementById('menu-movil');
  const label = menuBtn?.querySelector('[data-menu-label]');
  if (menuBtn && menu) {
    const set = (open: boolean) => {
      menu.hidden = !open;
      menuBtn.setAttribute('aria-expanded', String(open));
      if (label) label.textContent = open ? 'Cerrar' : 'Menú';
      document.body.style.overflow = open ? 'hidden' : '';
    };
    menuBtn.addEventListener('click', () => set(menu.hasAttribute("hidden")));
    document.addEventListener('keydown', (e) => {
      if (e.key === "Escape" && !menu.hasAttribute("hidden")) { set(false); menuBtn.focus(); }
    });
    window.matchMedia('(min-width: 1280px)').addEventListener('change', (e) => { if (e.matches) set(false); });
  }
}
