/**
 * Shared JavaScript for GlassCase.org
 * Handles the small-screen menu and scroll reveals.
 */

function toggleMobileMenu() {
    const nav = document.getElementById('siteNav');
    const button = document.querySelector('.menu-button');
    if (!nav || !button) return;
    const open = !nav.classList.contains('is-open');
    nav.classList.toggle('is-open', open);
    button.setAttribute('aria-expanded', String(open));
    button.textContent = open ? 'Close' : 'Menu';
}

function closeMobileMenu() {
    const nav = document.getElementById('siteNav');
    const button = document.querySelector('.menu-button');
    if (!nav || !button || !nav.classList.contains('is-open')) return;
    const hadFocus = nav.contains(document.activeElement);
    nav.classList.remove('is-open');
    button.setAttribute('aria-expanded', 'false');
    button.textContent = 'Menu';
    // Focus would otherwise stay on a link that is now hidden (WCAG 2.4.3)
    if (hadFocus) button.focus();
}

function initScrollReveal() {
    const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reducedMotion) {
        document.querySelectorAll('.gc-reveal').forEach((el) => el.classList.add('is-visible'));
        return;
    }

    const elements = Array.from(document.querySelectorAll('.gc-reveal'));
    if (elements.length === 0) return;

    const observer = new IntersectionObserver(
        (entries, obs) => {
            entries.forEach((entry) => {
                if (!entry.isIntersecting) return;
                entry.target.classList.add('is-visible');
                obs.unobserve(entry.target);
            });
        },
        { threshold: 0.2, rootMargin: '0px 0px -10% 0px' }
    );

    elements.forEach((el) => observer.observe(el));
}

document.addEventListener('DOMContentLoaded', () => {
    initScrollReveal();
    
    // Close menu on escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeMobileMenu();
        }
    });
});
