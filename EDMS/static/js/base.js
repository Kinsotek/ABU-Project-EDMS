// Base JavaScript for EDMS
document.addEventListener('DOMContentLoaded', function() {
    // Initialize CSRF token for AJAX requests
    const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
    
    // Set up AJAX defaults
    if (window.fetch) {
        const originalFetch = window.fetch;
        window.fetch = function(url, options = {}) {
            if (!options.headers) {
                options.headers = {};
            }
            if (options.method && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(options.method.toUpperCase())) {
                options.headers['X-CSRFToken'] = csrfToken;
            }
            return originalFetch(url, options);
        };
    }
    
    // Auto-hide messages after 5 seconds
    const messages = document.querySelectorAll('.alert');
    messages.forEach(message => {
        setTimeout(() => {
            message.style.opacity = '0';
            setTimeout(() => {
                message.remove();
            }, 300);
        }, 5000);
    });
    
    // Initialize tooltips and other interactive elements
    initializeInteractiveElements();
    
    // Initialize theme
    initializeTheme();
});

// Toggle mobile sidebar
function toggleMobileSidebar() {
    const sidebar = document.getElementById('mobile-sidebar');
    if (sidebar) {
        sidebar.style.display = sidebar.style.display === 'none' ? 'flex' : 'none';
    }
}

// Toggle user menu dropdown
function toggleUserMenu() {
    const menu = document.getElementById('user-menu');
    if (menu) {
        menu.classList.toggle('hidden');
    }
}

// Toggle quick actions dropdown
function toggleQuickActions() {
    const menu = document.getElementById('quick-actions-menu');
    if (menu) {
        menu.classList.toggle('hidden');
    }
}

// Toggle theme between light and dark
function toggleTheme() {
    const html = document.documentElement;
    const isDark = html.classList.contains('dark');
    
    if (isDark) {
        html.classList.remove('dark');
        localStorage.theme = 'light';
        updateThemeIcon(false);
    } else {
        html.classList.add('dark');
        localStorage.theme = 'dark';
        updateThemeIcon(true);
    }
}

// Update theme icon based on current theme
function updateThemeIcon(isDark) {
    const themeIcon = document.getElementById('theme-icon');
    if (themeIcon) {
        if (isDark) {
            themeIcon.innerHTML = `
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
            `;
        } else {
            themeIcon.innerHTML = `
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
            `;
        }
    }
}

// Initialize theme based on system preference or saved preference
function initializeTheme() {
    const html = document.documentElement;
    
    // Check if user has a saved theme preference
    const savedTheme = localStorage.theme;
    
    if (savedTheme === 'dark') {
        html.classList.add('dark');
        updateThemeIcon(true);
    } else if (savedTheme === 'light') {
        html.classList.remove('dark');
        updateThemeIcon(false);
    } else {
        // Check system preference
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            html.classList.add('dark');
            updateThemeIcon(true);
        } else {
            html.classList.remove('dark');
            updateThemeIcon(false);
        }
    }
}

// Close dropdowns when clicking outside
document.addEventListener('click', function(event) {
    const userMenu = document.getElementById('user-menu');
    const userMenuButton = document.getElementById('user-menu-button');
    const quickActionsMenu = document.getElementById('quick-actions-menu');
    const quickActionsButton = document.getElementById('quick-actions-button');
    
    // Close user menu if clicked outside
    if (userMenu && !userMenu.contains(event.target) && !userMenuButton.contains(event.target)) {
        userMenu.classList.add('hidden');
    }
    
    // Close quick actions menu if clicked outside
    if (quickActionsMenu && !quickActionsMenu.contains(event.target) && !quickActionsButton.contains(event.target)) {
        quickActionsMenu.classList.add('hidden');
    }
});

// Loading overlay functions
function showLoading(message = 'Processing...') {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        const messageElement = overlay.querySelector('h3');
        if (messageElement) {
            messageElement.textContent = message;
        }
        overlay.classList.remove('hidden');
    }
}

function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.classList.add('hidden');
    }
}

// Form validation helpers
function validateForm(form) {
    const requiredFields = form.querySelectorAll('[required]');
    let isValid = true;
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            showFieldError(field, 'This field is required');
            isValid = false;
        } else {
            clearFieldError(field);
        }
    });
    
    return isValid;
}

function showFieldError(field, message) {
    clearFieldError(field);
    field.classList.add('border-red-300', 'focus:border-red-500', 'focus:ring-red-500');
    
    const errorElement = document.createElement('p');
    errorElement.className = 'mt-2 text-sm text-red-600 field-error';
    errorElement.textContent = message;
    field.parentNode.appendChild(errorElement);
}

function clearFieldError(field) {
    field.classList.remove('border-red-300', 'focus:border-red-500', 'focus:ring-red-500');
    const existingError = field.parentNode.querySelector('.field-error');
    if (existingError) {
        existingError.remove();
    }
}

// Initialize interactive elements
function initializeInteractiveElements() {
    // Add click handlers for buttons with data attributes
    document.querySelectorAll('[data-action]').forEach(button => {
        button.addEventListener('click', function(e) {
            const action = this.getAttribute('data-action');
            const target = this.getAttribute('data-target');
            
            switch(action) {
                case 'toggle':
                    toggleElement(target);
                    break;
                case 'confirm':
                    if (confirm(this.getAttribute('data-message') || 'Are you sure?')) {
                        return true;
                    }
                    e.preventDefault();
                    break;
            }
        });
    });
}

function toggleElement(selector) {
    const element = document.querySelector(selector);
    if (element) {
        element.classList.toggle('hidden');
    }
}

// Utility functions
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

// Export functions for use in other scripts
window.EDMS = {
    toggleMobileSidebar,
    toggleUserMenu,
    toggleQuickActions,
    toggleTheme,
    showLoading,
    hideLoading,
    validateForm,
    showFieldError,
    clearFieldError,
    formatFileSize,
    formatDate
};