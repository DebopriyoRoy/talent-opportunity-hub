// Main JavaScript for Talent Opportunity Hub

document.addEventListener('DOMContentLoaded', function() {
    // Smooth scrolling for anchor links
    const anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Add scroll effect to navbar
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        window.addEventListener('scroll', function() {
            if (window.scrollY > 50) {
                navbar.classList.add('scrolled');
            } else {
                navbar.classList.remove('scrolled');
            }
        });
    }

    // Animate statistics on scroll
    const observerOptions = {
        threshold: 0.5,
        rootMargin: '0px 0px -50px 0px'
    };

    const statisticsObserver = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const statNumbers = entry.target.querySelectorAll('.stat-number');
                statNumbers.forEach(stat => {
                    animateNumber(stat);
                });
            }
        });
    }, observerOptions);

    const statsSection = document.querySelector('.stats-section');
    if (statsSection) {
        statisticsObserver.observe(statsSection);
    }

    // Animate feature cards on scroll
    const featureObserver = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.animationDelay = `${Array.from(entry.target.parentNode.children).indexOf(entry.target) * 0.1}s`;
                entry.target.classList.add('animate-in');
            }
        });
    }, observerOptions);

    const featureCards = document.querySelectorAll('.feature-card, .user-type-card, .step-item');
    featureCards.forEach(card => {
        featureObserver.observe(card);
    });

    // Handle user type pre-selection from URL
    const urlParams = new URLSearchParams(window.location.search);
    const userType = urlParams.get('user_type');
    
    if (userType) {
        // Scroll to relevant section
        const targetSection = userType === 'student' ? '.student-card' : '.employer-card';
        const targetElement = document.querySelector(targetSection);
        if (targetElement) {
            setTimeout(() => {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'center'
                });
                targetElement.classList.add('highlight');
                setTimeout(() => {
                    targetElement.classList.remove('highlight');
                }, 3000);
            }, 500);
        }
    }

    // Add loading states to buttons
    const ctaButtons = document.querySelectorAll('.btn');
    ctaButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            // Only add loading state for links that go to registration
            if (this.href && this.href.includes('/accounts/register/')) {
                this.classList.add('loading');
                const originalText = this.innerHTML;
                this.innerHTML = '<span class="spinner"></span> Loading...';
                
                // Remove loading state after a delay (in case of issues)
                setTimeout(() => {
                    this.classList.remove('loading');
                    this.innerHTML = originalText;
                }, 5000);
            }
        });
    });
});

// Utility function to animate numbers
function animateNumber(element) {
    const target = parseInt(element.textContent.replace(/[^\d]/g, ''));
    const increment = target / 50;
    let current = 0;
    
    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            current = target;
            clearInterval(timer);
        }
        
        // Format number with original suffix
        const suffix = element.textContent.replace(/[\d,]/g, '');
        element.textContent = Math.floor(current) + suffix;
    }, 40);
}

// Add CSS for animations and loading states
const additionalCSS = `
.navbar.scrolled {
    box-shadow: 0 2px 20px rgba(0,0,0,0.1);
    backdrop-filter: blur(10px);
    background: rgba(255,255,255,0.95) !important;
}

.animate-in {
    animation: slideInUp 0.6s ease-out forwards;
}

@keyframes slideInUp {
    from {
        opacity: 0;
        transform: translateY(30px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.highlight {
    animation: highlight 3s ease-out;
}

@keyframes highlight {
    0% { box-shadow: 0 0 0 4px rgba(0,123,191,0.3); }
    50% { box-shadow: 0 0 0 8px rgba(0,123,191,0.2); }
    100% { box-shadow: 0 0 0 4px transparent; }
}

.btn.loading {
    opacity: 0.7;
    pointer-events: none;
}

.btn .spinner {
    display: inline-block;
    width: 16px;
    height: 16px;
    border: 2px solid rgba(255,255,255,0.3);
    border-radius: 50%;
    border-top-color: white;
    animation: spin 1s linear infinite;
    margin-right: 8px;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

/* Additional responsive improvements */
@media (max-width: 768px) {
    .hero-stats .d-flex {
        justify-content: center;
    }
    
    .hero-stats > div {
        margin: 0.5rem;
    }
}
`;

// Inject additional CSS
const style = document.createElement('style');
style.textContent = additionalCSS;
document.head.appendChild(style);

// Handle registration form pre-filling based on user type
if (window.location.pathname.includes('/accounts/register/')) {
    const urlParams = new URLSearchParams(window.location.search);
    const userType = urlParams.get('user_type');
    
    if (userType) {
        // Wait for form to load
        setTimeout(() => {
            const userTypeSelect = document.getElementById('user_type');
            if (userTypeSelect) {
                userTypeSelect.value = userType;
                userTypeSelect.dispatchEvent(new Event('change'));
            }
        }, 100);
    }
}