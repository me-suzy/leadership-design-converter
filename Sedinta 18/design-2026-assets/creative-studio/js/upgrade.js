jQuery(function ($) {
    const $window = $(window);
    const $header = $('header');
    const $bottomNav = $('.bottom-nav');
    const $sideMenu = $('.side-menu');
    const $closeSideMenu = $('#close_side_menu');

    $('.scroll').on('click', function (event) {
        const anchor = this.hash && document.getElementById(this.hash.slice(1));
        if (!anchor) return;
        event.preventDefault();
        $('html,body').animate({scrollTop: $(anchor).offset().top - 40}, 1100);
    });

    const updateHeader = () => {
        const top = $window.scrollTop();
        $header.toggleClass('header-appear', $bottomNav.length ? top > $bottomNav.offset().top : top >= 80);
    };
    $window.on('scroll', updateHeader);
    updateHeader();

    $('.sidemenu_toggle').on('click', function () {
        $('.pushwrap').toggleClass('active');
        $sideMenu.addClass('side-menu-active');
        $closeSideMenu.fadeIn(700);
    });
    $('.side-nav .navbar-nav .nav-link, #close_side_menu, #btn_sideNavClose').on('click', function () {
        $sideMenu.removeClass('side-menu-active');
        $closeSideMenu.fadeOut(200);
        $('.pushwrap').removeClass('active');
    });
    if (typeof $.sidebarMenu === 'function') $.sidebarMenu($('.sidebar-menu'));
    if ($window.width() > 767 && typeof WOW === 'function') new WOW().init();
});

document.querySelectorAll('[data-upgrade-form]').forEach(container => {
    const openLink = container.querySelector('.upgrade-form-link');
    let requested = false;
    function loadForm() {
        if (requested) return;
        requested = true;
        const script = document.createElement('script');
        script.src = container.dataset.formScript;
        script.async = true;
        script.addEventListener('load', () => {
            const manager = window.EmbedManager;
            if (!manager || typeof manager.embed !== 'function') return;
            try {
                manager.embed({key: openLink.href, width: '132%'});
            } catch (error) {
                console.warn('Formsite:', error);
            }
        }, {once: true});
        container.appendChild(script);
    }
    if (!('IntersectionObserver' in window)) return;
    const observer = new IntersectionObserver(entries => {
        if (entries.some(entry => entry.isIntersecting)) {
            observer.disconnect();
            loadForm();
        }
    }, {rootMargin: '350px 0px'});
    observer.observe(container);
});
