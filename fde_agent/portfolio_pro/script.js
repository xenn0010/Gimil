document.addEventListener('DOMContentLoaded', function() {
    const tagline = document.querySelector('.tagline');
    tagline.style.opacity = 0;
    tagline.style.transition = 'opacity 2s';
    setTimeout(function() {
        tagline.style.opacity = 1;
    }, 1000);
});