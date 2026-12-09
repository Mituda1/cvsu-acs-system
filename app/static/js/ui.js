document.addEventListener('DOMContentLoaded', () => {
    // Drawer
    const menuBtn = document.getElementById('menu-btn');
    const drawer = document.getElementById('sidebar');
    const backdrop = document.getElementById('drawer-backdrop');

    // Guard: if any drawer element is missing, do nothing
    if (!menuBtn || !drawer || !backdrop) return;

    const toggleDrawer = () => {
        drawer.classList.toggle('open');
        backdrop.classList.toggle('open');
    };

    menuBtn.addEventListener('click', toggleDrawer);
    backdrop.addEventListener('click', toggleDrawer);

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && drawer.classList.contains('open')) {
            toggleDrawer();
        }
    });
});