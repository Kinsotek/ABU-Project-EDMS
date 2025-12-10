/**
 * Enhanced search functionality for the EDMS
 * Provides real-time search, auto-complete, and advanced filtering
 */

class EDMSSearch {
    constructor() {
        this.searchForm = document.getElementById('search-form');
        this.searchQuery = document.getElementById('search-query');
        this.searchSuggestions = document.getElementById('search-suggestions');
        this.sortSelect = document.getElementById('sort');
        this.clearFiltersBtn = document.getElementById('clear-filters');
        this.saveSearchBtn = document.getElementById('save-search');
        this.saveSearchModal = document.getElementById('save-search-modal');
        this.saveSearchForm = document.getElementById('save-search-form');
        this.cancelSaveSearchBtn = document.getElementById('cancel-save-search');
        
        this.searchTimeout = null;
        this.currentSearchParams = new URLSearchParams(window.location.search);
        this.isRealTimeEnabled = false;
        this.realTimeTimeout = null;
        
        this.init();
    }
    
    init() {
        this.bindEvents();
        this.initializeFilters();
        this.loadSearchHistory();
    }
    
    bindEvents() {
        // Auto-complete functionality
        if (this.searchQuery) {
            this.searchQuery.addEventListener('input', (e) => this.handleSearchInput(e));
            this.searchQuery.addEventListener('keydown', (e) => this.handleSearchKeydown(e));
            this.searchQuery.addEventListener('focus', () => this.showRecentSearches());
        }
        
        // Hide suggestions when clicking outside
        document.addEventListener('click', (e) => this.handleDocumentClick(e));
        
        // Sort change handler
        if (this.sortSelect) {
            this.sortSelect.addEventListener('change', (e) => this.handleSortChange(e));
        }
        
        // Clear filters
        if (this.clearFiltersBtn) {
            this.clearFiltersBtn.addEventListener('click', () => this.clearFilters());
        }
        
        // Save search functionality
        if (this.saveSearchBtn) {
            this.saveSearchBtn.addEventListener('click', () => this.showSaveSearchModal());
        }
        
        if (this.cancelSaveSearchBtn) {
            this.cancelSaveSearchBtn.addEventListener('click', () => this.hideSaveSearchModal());
        }
        
        if (this.saveSearchForm) {
            this.saveSearchForm.addEventListener('submit', (e) => this.handleSaveSearch(e));
        }
        
        // Saved search buttons
        this.bindSavedSearchButtons();
        
        // Recent search buttons
        this.bindRecentSearchButtons();
        
        // Remove search history buttons
        this.bindRemoveSearchButtons();
        
        // Filter change handlers for real-time search
        this.bindFilterChangeHandlers();
        
        // Form submission
        if (this.searchForm) {
            this.searchForm.addEventListener('submit', (e) => this.handleFormSubmit(e));
        }
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboardShortcuts(e));
    }
    
    handleSearchInput(e) {
        clearTimeout(this.searchTimeout);
        const query = e.target.value.trim();
        
        if (query.length >= 2) {
            this.searchTimeout = setTimeout(() => {
                this.fetchSearchSuggestions(query);
            }, 300);
        } else if (query.length === 0) {
            this.showRecentSearches();
        } else {
            this.hideSuggestions();
        }
        
        // Real-time search if enabled
        if (this.isRealTimeEnabled) {
            this.handleRealTimeSearch();
        }
    }
    
    handleSearchKeydown(e) {
        const suggestions = this.searchSuggestions.querySelectorAll('.search-suggestion');
        const activeSuggestion = this.searchSuggestions.querySelector('.search-suggestion.active');
        
        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                this.navigateSuggestions(suggestions, activeSuggestion, 'down');
                break;
            case 'ArrowUp':
                e.preventDefault();
                this.navigateSuggestions(suggestions, activeSuggestion, 'up');
                break;
            case 'Enter':
                if (activeSuggestion) {
                    e.preventDefault();
                    activeSuggestion.click();
                }
                break;
            case 'Escape':
                this.hideSuggestions();
                break;
        }
    }
    
    navigateSuggestions(suggestions, activeSuggestion, direction) {
        if (suggestions.length === 0) return;
        
        // Remove current active class
        if (activeSuggestion) {
            activeSuggestion.classList.remove('active');
        }
        
        let nextIndex = 0;
        if (activeSuggestion) {
            const currentIndex = Array.from(suggestions).indexOf(activeSuggestion);
            if (direction === 'down') {
                nextIndex = (currentIndex + 1) % suggestions.length;
            } else {
                nextIndex = currentIndex === 0 ? suggestions.length - 1 : currentIndex - 1;
            }
        }
        
        suggestions[nextIndex].classList.add('active');
        suggestions[nextIndex].scrollIntoView({ block: 'nearest' });
    }
    
    handleDocumentClick(e) {
        if (!this.searchQuery.contains(e.target) && !this.searchSuggestions.contains(e.target)) {
            this.hideSuggestions();
        }
    }
    
    handleSortChange(e) {
        const params = new URLSearchParams(window.location.search);
        params.set('sort', e.target.value);
        window.location.search = params.toString();
    }
    
    handleFormSubmit(e) {
        // Add search to history
        const query = this.searchQuery.value.trim();
        if (query) {
            this.addToSearchHistory(query);
        }
    }
    
    handleKeyboardShortcuts(e) {
        // Ctrl/Cmd + K to focus search
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            if (this.searchQuery) {
                this.searchQuery.focus();
                this.searchQuery.select();
            }
        }
        
        // Escape to clear search
        if (e.key === 'Escape' && document.activeElement === this.searchQuery) {
            this.searchQuery.value = '';
            this.hideSuggestions();
        }
    }
    
    async fetchSearchSuggestions(query) {
        try {
            const response = await fetch(`/documents/search/api/suggestions/?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            this.displaySuggestions(data.suggestions, query);
        } catch (error) {
            console.error('Error fetching suggestions:', error);
            this.hideSuggestions();
        }
    }
    
    displaySuggestions(suggestions, query = '') {
        if (suggestions.length === 0) {
            this.hideSuggestions();
            return;
        }
        
        this.searchSuggestions.innerHTML = '';
        
        suggestions.forEach((suggestion, index) => {
            const div = document.createElement('div');
            div.className = 'search-suggestion';
            if (index === 0) div.classList.add('active');
            
            // Highlight matching text
            const highlightedText = this.highlightMatch(suggestion, query);
            div.innerHTML = highlightedText;
            
            div.addEventListener('click', () => {
                this.searchQuery.value = suggestion;
                this.hideSuggestions();
                this.searchForm.submit();
            });
            
            this.searchSuggestions.appendChild(div);
        });
        
        this.searchSuggestions.classList.remove('hidden');
    }
    
    highlightMatch(text, query) {
        if (!query) return text;
        
        const regex = new RegExp(`(${query})`, 'gi');
        return text.replace(regex, '<strong>$1</strong>');
    }
    
    showRecentSearches() {
        const recentSearches = this.getRecentSearches();
        if (recentSearches.length > 0) {
            this.displaySuggestions(recentSearches);
        }
    }
    
    hideSuggestions() {
        this.searchSuggestions.classList.add('hidden');
    }
    
    clearFilters() {
        // Clear all form inputs except the main search query
        const form = this.searchForm;
        const inputs = form.querySelectorAll('select, input[type="date"], input[name="tags"], input[name="author"]');
        
        inputs.forEach(input => {
            if (input.tagName === 'SELECT') {
                input.selectedIndex = 0;
            } else {
                input.value = '';
            }
        });
        
        // Keep the search query but clear other parameters
        const query = this.searchQuery.value;
        window.location.href = `${window.location.pathname}${query ? `?q=${encodeURIComponent(query)}` : ''}`;
    }
    
    showSaveSearchModal() {
        if (this.hasActiveSearch()) {
            this.saveSearchModal.classList.remove('hidden');
            const nameInput = this.saveSearchModal.querySelector('#search-name');
            if (nameInput) {
                nameInput.focus();
            }
        } else {
            this.showNotification('Please perform a search first before saving.', 'warning');
        }
    }
    
    hideSaveSearchModal() {
        this.saveSearchModal.classList.add('hidden');
        this.saveSearchForm.reset();
    }
    
    async handleSaveSearch(e) {
        e.preventDefault();
        const formData = new FormData(e.target);
        const searchName = formData.get('name').trim();
        
        if (!searchName) {
            this.showNotification('Please enter a name for the search.', 'error');
            return;
        }
        
        try {
            await this.saveCurrentSearch(searchName);
        } catch (error) {
            console.error('Error saving search:', error);
            this.showNotification('Error saving search. Please try again.', 'error');
        }
    }
    
    async saveCurrentSearch(name) {
        const params = new URLSearchParams(window.location.search);
        const searchData = {
            name: name,
            search_params: Object.fromEntries(params.entries())
        };
        
        const response = await fetch('/documents/search/api/save/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            },
            body: JSON.stringify(searchData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            this.hideSaveSearchModal();
            this.showNotification('Search saved successfully!', 'success');
            // Refresh to show the new saved search
            setTimeout(() => location.reload(), 1000);
        } else {
            throw new Error(data.error || 'Unknown error');
        }
    }
    
    bindSavedSearchButtons() {
        document.querySelectorAll('.saved-search-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const searchParams = JSON.parse(btn.dataset.searchParams);
                this.applySearchParams(searchParams);
            });
        });
    }
    
    bindRecentSearchButtons() {
        document.querySelectorAll('.recent-search-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const query = btn.dataset.searchQuery;
                this.searchQuery.value = query;
                this.searchForm.submit();
            });
        });
    }
    
    bindRemoveSearchButtons() {
        document.querySelectorAll('.remove-search-btn').forEach(btn => {
            btn.addEventListener('click', async () => {
                if (confirm('Remove this search from history?')) {
                    try {
                        const searchId = btn.dataset.searchId;
                        await this.removeSearchHistory(searchId);
                        btn.closest('.search-history-item, div').remove();
                        this.showNotification('Search removed from history.', 'success');
                    } catch (error) {
                        console.error('Error removing search:', error);
                        this.showNotification('Error removing search from history.', 'error');
                    }
                }
            });
        });
    }
    
    bindFilterChangeHandlers() {
        const filterInputs = this.searchForm.querySelectorAll('select, input[type="date"]');
        filterInputs.forEach(input => {
            input.addEventListener('change', () => {
                if (this.isRealTimeEnabled) {
                    this.handleRealTimeSearch();
                }
            });
        });
    }
    
    handleRealTimeSearch() {
        clearTimeout(this.realTimeTimeout);
        this.realTimeTimeout = setTimeout(() => {
            if (this.searchQuery.value.trim().length >= 2 || this.hasActiveFilters()) {
                this.performRealTimeSearch();
            }
        }, 500);
    }
    
    async performRealTimeSearch() {
        const formData = new FormData(this.searchForm);
        const params = new URLSearchParams(formData);
        
        try {
            const response = await fetch(`/documents/search/api/search/?${params.toString()}`);
            const data = await response.json();
            this.updateSearchResults(data);
        } catch (error) {
            console.error('Error performing real-time search:', error);
        }
    }
    
    updateSearchResults(data) {
        const resultsContainer = document.getElementById('search-results');
        if (resultsContainer && data.results) {
            // This would require server-side rendering of results HTML
            // For now, we'll just update the URL to trigger a page reload
            const params = new URLSearchParams(window.location.search);
            window.history.pushState({}, '', `${window.location.pathname}?${params.toString()}`);
        }
    }
    
    async removeSearchHistory(searchId) {
        const response = await fetch(`/documents/search/api/history/${searchId}/`, {
            method: 'DELETE',
            headers: {
                'X-CSRFToken': this.getCSRFToken()
            }
        });
        
        if (!response.ok) {
            throw new Error('Failed to remove search from history');
        }
    }
    
    applySearchParams(params) {
        const url = new URL(window.location);
        url.search = new URLSearchParams(params).toString();
        window.location.href = url.toString();
    }
    
    hasActiveSearch() {
        const params = new URLSearchParams(window.location.search);
        return params.has('q') || params.has('category') || params.has('file_type') || 
               params.has('date_from') || params.has('date_to') || params.has('tags') || 
               params.has('author');
    }
    
    hasActiveFilters() {
        const form = this.searchForm;
        const filterInputs = form.querySelectorAll('select:not(#sort), input[type="date"], input[name="tags"], input[name="author"]');
        
        return Array.from(filterInputs).some(input => {
            if (input.tagName === 'SELECT') {
                return input.selectedIndex > 0;
            }
            return input.value.trim() !== '';
        });
    }
    
    initializeFilters() {
        // Set up any initial filter states
        const params = new URLSearchParams(window.location.search);
        
        // Restore filter states from URL
        params.forEach((value, key) => {
            const input = this.searchForm.querySelector(`[name="${key}"]`);
            if (input) {
                input.value = value;
            }
        });
    }
    
    loadSearchHistory() {
        // Load recent searches from localStorage
        const recentSearches = this.getRecentSearches();
        // This could be used to populate a dropdown or suggestions
    }
    
    addToSearchHistory(query) {
        const recentSearches = this.getRecentSearches();
        
        // Remove if already exists
        const index = recentSearches.indexOf(query);
        if (index > -1) {
            recentSearches.splice(index, 1);
        }
        
        // Add to beginning
        recentSearches.unshift(query);
        
        // Keep only last 10
        const limitedSearches = recentSearches.slice(0, 10);
        
        localStorage.setItem('edms_recent_searches', JSON.stringify(limitedSearches));
    }
    
    getRecentSearches() {
        try {
            const searches = localStorage.getItem('edms_recent_searches');
            return searches ? JSON.parse(searches) : [];
        } catch (error) {
            console.error('Error loading recent searches:', error);
            return [];
        }
    }
    
    getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }
    
    showNotification(message, type = 'info') {
        // Create a simple notification system
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg max-w-sm ${this.getNotificationClasses(type)}`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 3 seconds
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }
    
    getNotificationClasses(type) {
        const classes = {
            success: 'bg-green-500 text-white',
            error: 'bg-red-500 text-white',
            warning: 'bg-yellow-500 text-black',
            info: 'bg-blue-500 text-white'
        };
        return classes[type] || classes.info;
    }
    
    // Public methods for external use
    enableRealTimeSearch() {
        this.isRealTimeEnabled = true;
        console.log('Real-time search enabled');
    }
    
    disableRealTimeSearch() {
        this.isRealTimeEnabled = false;
        clearTimeout(this.realTimeTimeout);
        console.log('Real-time search disabled');
    }
    
    focusSearch() {
        if (this.searchQuery) {
            this.searchQuery.focus();
            this.searchQuery.select();
        }
    }
    
    clearSearch() {
        if (this.searchQuery) {
            this.searchQuery.value = '';
            this.hideSuggestions();
        }
    }
}

// Initialize search functionality when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.edmsSearch = new EDMSSearch();
    
    // Expose some methods globally for console debugging
    window.enableRealTimeSearch = () => window.edmsSearch.enableRealTimeSearch();
    window.disableRealTimeSearch = () => window.edmsSearch.disableRealTimeSearch();
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EDMSSearch;
}