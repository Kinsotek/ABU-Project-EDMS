/**
 * Advanced Search Interface JavaScript
 * Handles search functionality, filters, suggestions, and saved searches
 */

class AdvancedSearch {
    constructor() {
        this.currentQuery = '';
        this.currentFilters = {};
        this.currentPage = 1;
        this.currentSort = { by: 'relevance', order: 'desc' };
        this.currentView = 'list';
        this.searchTimeout = null;
        this.suggestionTimeout = null;
        this.selectedSuggestion = -1;
        
        this.init();
    }
    
    init() {
        this.bindEvents();
        this.loadSavedSearches();
        this.loadSearchHistory();
        this.initializeFromURL();
    }
    
    bindEvents() {
        // Search input and suggestions
        const searchInput = document.getElementById('search-query');
        searchInput.addEventListener('input', (e) => this.handleSearchInput(e));
        searchInput.addEventListener('keydown', (e) => this.handleSearchKeydown(e));
        searchInput.addEventListener('blur', () => this.hideSuggestions());
        
        // Search button
        document.getElementById('search-btn').addEventListener('click', () => this.performSearch());
        
        // Advanced toggle
        document.getElementById('advanced-toggle').addEventListener('click', () => this.toggleAdvancedOptions());
        
        // View toggles
        document.getElementById('grid-view-btn').addEventListener('click', () => this.setView('grid'));
        document.getElementById('list-view-btn').addEventListener('click', () => this.setView('list'));
        
        // Sort controls
        document.getElementById('sort-by').addEventListener('change', (e) => this.setSortBy(e.target.value));
        document.getElementById('sort-order').addEventListener('change', (e) => this.setSortOrder(e.target.value));
        
        // Date range inputs
        document.getElementById('date-from').addEventListener('change', () => this.updateDateFilter());
        document.getElementById('date-to').addEventListener('change', () => this.updateDateFilter());
        
        // Size range inputs
        document.getElementById('min-size').addEventListener('change', () => this.updateSizeFilter());
        document.getElementById('max-size').addEventListener('change', () => this.updateSizeFilter());
        
        // Date range quick filters
        document.querySelectorAll('[data-date-range]').forEach(item => {
            item.addEventListener('click', (e) => this.selectDateRange(e.target.dataset.dateRange));
        });
        
        // Size range quick filters
        document.querySelectorAll('[data-size-range]').forEach(item => {
            item.addEventListener('click', (e) => this.selectSizeRange(e.target.dataset.sizeRange));
        });
        
        // Save search form
        document.getElementById('save-search-form').addEventListener('submit', (e) => this.saveSearch(e));
        
        // Clear filters
        document.getElementById('clear-filters-btn').addEventListener('click', () => this.clearAllFilters());
        
        // Enter key in search input
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.performSearch();
            }
        });
    }
    
    handleSearchInput(e) {
        const query = e.target.value.trim();
        
        // Clear previous timeouts
        if (this.suggestionTimeout) {
            clearTimeout(this.suggestionTimeout);
        }
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }
        
        // Show suggestions after a short delay
        if (query.length >= 2) {
            this.suggestionTimeout = setTimeout(() => {
                this.fetchSuggestions(query);
            }, 300);
            
            // Auto-search after longer delay (real-time search)
            this.searchTimeout = setTimeout(() => {
                if (query !== this.currentQuery) {
                    this.performSearch();
                }
            }, 1000);
        } else {
            this.hideSuggestions();
            
            // Clear results if query is empty
            if (query.length === 0 && this.currentQuery) {
                this.currentQuery = '';
                this.currentPage = 1;
                this.performSearch();
            }
        }
    }
    
    handleSearchKeydown(e) {
        const suggestions = document.querySelectorAll('.search-suggestion');
        
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            this.selectedSuggestion = Math.min(this.selectedSuggestion + 1, suggestions.length - 1);
            this.updateSuggestionSelection();
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            this.selectedSuggestion = Math.max(this.selectedSuggestion - 1, -1);
            this.updateSuggestionSelection();
        } else if (e.key === 'Enter' && this.selectedSuggestion >= 0) {
            e.preventDefault();
            this.selectSuggestion(suggestions[this.selectedSuggestion]);
        } else if (e.key === 'Escape') {
            this.hideSuggestions();
        }
    }
    
    async fetchSuggestions(query) {
        try {
            // Show loading indicator in suggestions
            const container = document.getElementById('search-suggestions');
            container.innerHTML = `
                <div class="px-4 py-3 text-center">
                    <div class="inline-flex items-center">
                        <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                        </svg>
                        <span class="text-sm text-gray-600 dark:text-gray-400">Loading suggestions...</span>
                    </div>
                </div>
            `;
            container.classList.remove('hidden');
            
            const response = await fetch(`/search/suggest/?q=${encodeURIComponent(query)}&types=documents,categories,tags,users`, {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Accept': 'application/json',
                },
                cache: 'no-cache'
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            this.displaySuggestions(data.suggestions);
        } catch (error) {
            console.error('Error fetching suggestions:', error);
            const container = document.getElementById('search-suggestions');
            container.innerHTML = `
                <div class="px-4 py-3 text-center">
                    <span class="text-sm text-red-600 dark:text-red-400">Failed to load suggestions</span>
                </div>
            `;
        }
    }
    
    displaySuggestions(suggestions) {
        const container = document.getElementById('search-suggestions');
        container.innerHTML = '';
        
        let hasResults = false;
        
        // Display different types of suggestions
        ['documents', 'categories', 'tags', 'users'].forEach(type => {
            if (suggestions[type] && suggestions[type].length > 0) {
                hasResults = true;
                
                // Add type header
                const header = document.createElement('div');
                header.className = 'px-4 py-2 text-xs font-semibold text-gray-500 uppercase bg-gray-50 border-b border-gray-100';
                header.textContent = type;
                container.appendChild(header);
                
                // Add suggestions
                suggestions[type].forEach(item => {
                    const div = document.createElement('div');
                    div.className = 'search-suggestion';
                    div.dataset.type = type;
                    div.dataset.value = this.getSuggestionValue(item, type);
                    
                    div.innerHTML = this.formatSuggestion(item, type);
                    div.addEventListener('click', () => this.selectSuggestion(div));
                    
                    container.appendChild(div);
                });
            }
        });
        
        if (hasResults) {
            container.classList.remove('hidden');
            this.selectedSuggestion = -1;
        } else {
            this.hideSuggestions();
        }
    }
    
    getSuggestionValue(item, type) {
        switch (type) {
            case 'documents':
                return item.title;
            case 'categories':
                return item.name;
            case 'tags':
                return item.name;
            case 'users':
                return item.username;
            default:
                return '';
        }
    }
    
    formatSuggestion(item, type) {
        switch (type) {
            case 'documents':
                return `
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                        </svg>
                        <div>
                            <div class="text-sm font-medium text-gray-900">${item.title}</div>
                            <div class="text-xs text-gray-500">${item.file_type.toUpperCase()} • ${item.category}</div>
                        </div>
                    </div>
                `;
            case 'categories':
                return `
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
                        </svg>
                        <div>
                            <div class="text-sm font-medium text-gray-900">${item.name}</div>
                            <div class="text-xs text-gray-500">${item.document_count} documents</div>
                        </div>
                    </div>
                `;
            case 'tags':
                return `
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.99 1.99 0 013 12V7a4 4 0 014-4z"></path>
                        </svg>
                        <div>
                            <div class="text-sm font-medium text-gray-900">#${item.name}</div>
                            <div class="text-xs text-gray-500">${item.document_count} documents</div>
                        </div>
                    </div>
                `;
            case 'users':
                return `
                    <div class="flex items-center">
                        <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                        </svg>
                        <div>
                            <div class="text-sm font-medium text-gray-900">${item.username}</div>
                            <div class="text-xs text-gray-500">${item.document_count} documents</div>
                        </div>
                    </div>
                `;
            default:
                return '';
        }
    }
    
    updateSuggestionSelection() {
        const suggestions = document.querySelectorAll('.search-suggestion');
        suggestions.forEach((item, index) => {
            if (index === this.selectedSuggestion) {
                item.classList.add('selected');
            } else {
                item.classList.remove('selected');
            }
        });
    }
    
    selectSuggestion(suggestionElement) {
        const value = suggestionElement.dataset.value;
        const type = suggestionElement.dataset.type;
        
        if (type === 'documents') {
            document.getElementById('search-query').value = value;
            this.performSearch();
        } else {
            // For other types, add as filter
            this.addFilterFromSuggestion(type, value);
        }
        
        this.hideSuggestions();
    }
    
    addFilterFromSuggestion(type, value) {
        switch (type) {
            case 'categories':
                this.toggleFacetItem('categories', value);
                break;
            case 'tags':
                this.toggleFacetItem('tags', value);
                break;
            case 'users':
                this.toggleFacetItem('uploaders', value);
                break;
        }
        this.performSearch();
    }
    
    hideSuggestions() {
        setTimeout(() => {
            document.getElementById('search-suggestions').classList.add('hidden');
            this.selectedSuggestion = -1;
        }, 150);
    }
    
    toggleAdvancedOptions() {
        const options = document.getElementById('advanced-options');
        options.classList.toggle('hidden');
    }
    
    setView(view) {
        this.currentView = view;
        
        // Update button states
        const gridBtn = document.getElementById('grid-view-btn');
        const listBtn = document.getElementById('list-view-btn');
        
        // Reset both buttons
        gridBtn.className = 'p-2 text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 hover:bg-white dark:hover:bg-gray-600 rounded-lg transition-all';
        listBtn.className = 'p-2 text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 hover:bg-white dark:hover:bg-gray-600 rounded-lg transition-all';
        
        // Set active button
        if (view === 'grid') {
            gridBtn.className = 'p-2 text-blue-600 dark:text-blue-400 bg-white dark:bg-gray-600 rounded-lg shadow-sm';
        } else {
            listBtn.className = 'p-2 text-blue-600 dark:text-blue-400 bg-white dark:bg-gray-600 rounded-lg shadow-sm';
        }
        
        // Re-render results with new view
        this.renderResults();
    }
    
    setSortBy(sortBy) {
        this.currentSort.by = sortBy;
        this.performSearch();
    }
    
    setSortOrder(sortOrder) {
        this.currentSort.order = sortOrder;
        this.performSearch();
    }
    
    updateDateFilter() {
        const dateFrom = document.getElementById('date-from').value;
        const dateTo = document.getElementById('date-to').value;
        
        if (dateFrom || dateTo) {
            this.currentFilters.date_from = dateFrom;
            this.currentFilters.date_to = dateTo;
        } else {
            delete this.currentFilters.date_from;
            delete this.currentFilters.date_to;
        }
        
        // Clear quick date selections
        document.querySelectorAll('[data-date-range]').forEach(item => {
            item.classList.remove('selected');
        });
        
        this.performSearch();
    }
    
    updateSizeFilter() {
        const minSize = document.getElementById('min-size').value;
        const maxSize = document.getElementById('max-size').value;
        
        if (minSize || maxSize) {
            if (minSize) this.currentFilters.min_size = parseFloat(minSize) * 1024 * 1024; // Convert MB to bytes
            if (maxSize) this.currentFilters.max_size = parseFloat(maxSize) * 1024 * 1024;
        } else {
            delete this.currentFilters.min_size;
            delete this.currentFilters.max_size;
        }
        
        // Clear quick size selections
        document.querySelectorAll('[data-size-range]').forEach(item => {
            item.classList.remove('selected');
        });
        
        this.performSearch();
    }
    
    selectDateRange(range) {
        // Clear manual date inputs
        document.getElementById('date-from').value = '';
        document.getElementById('date-to').value = '';
        
        // Update filter
        if (!this.currentFilters.date_ranges) {
            this.currentFilters.date_ranges = [];
        }
        
        const index = this.currentFilters.date_ranges.indexOf(range);
        if (index > -1) {
            this.currentFilters.date_ranges.splice(index, 1);
        } else {
            this.currentFilters.date_ranges = [range]; // Only allow one date range
        }
        
        if (this.currentFilters.date_ranges.length === 0) {
            delete this.currentFilters.date_ranges;
        }
        
        // Update UI
        document.querySelectorAll('[data-date-range]').forEach(item => {
            item.classList.toggle('selected', item.dataset.dateRange === range && this.currentFilters.date_ranges);
        });
        
        this.performSearch();
    }
    
    selectSizeRange(range) {
        // Clear manual size inputs
        document.getElementById('min-size').value = '';
        document.getElementById('max-size').value = '';
        
        // Update filter
        if (!this.currentFilters.file_sizes) {
            this.currentFilters.file_sizes = [];
        }
        
        const index = this.currentFilters.file_sizes.indexOf(range);
        if (index > -1) {
            this.currentFilters.file_sizes.splice(index, 1);
        } else {
            this.currentFilters.file_sizes = [range]; // Only allow one size range
        }
        
        if (this.currentFilters.file_sizes.length === 0) {
            delete this.currentFilters.file_sizes;
        }
        
        // Update UI
        document.querySelectorAll('[data-size-range]').forEach(item => {
            item.classList.toggle('selected', item.dataset.sizeRange === range && this.currentFilters.file_sizes);
        });
        
        this.performSearch();
    }
    
    async performSearch(page = 1) {
        this.currentPage = page;
        this.currentQuery = document.getElementById('search-query').value.trim();
        
        // Show loading with smooth transition
        this.showLoading();
        
        // Clear previous timeout if exists
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }
        
        // Build search parameters
        const params = new URLSearchParams({
            q: this.currentQuery,
            page: this.currentPage,
            page_size: 20,
            sort_by: this.currentSort.by,
            sort_order: this.currentSort.order,
        });
        
        // Add filters
        Object.entries(this.currentFilters).forEach(([key, value]) => {
            if (Array.isArray(value)) {
                value.forEach(v => params.append(key, v));
            } else {
                params.append(key, value);
            }
        });
        
        // Add timestamp to prevent caching
        params.append('_t', Date.now());
        
        try {
            const startTime = performance.now();
            const response = await fetch(`/search/faceted/?${params}`, {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Accept': 'application/json',
                },
                cache: 'no-cache'
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const data = await response.json();
            const endTime = performance.now();
            const responseTime = Math.round(endTime - startTime);
            
            if (data.error) {
                this.showError(data.error);
            } else {
                // Add response time to data
                data.responseTime = responseTime;
                
                // Display results with animation
                this.displayResults(data);
                this.updateFacets(data.facets || data.aggregations);
                this.updatePagination(data);
                this.addToSearchHistory();
                
                // Show success message for complex searches
                if (Object.keys(this.currentFilters).length > 2) {
                    this.showMessage(`Found ${data.total} documents in ${responseTime}ms`, 'success');
                }
            }
        } catch (error) {
            console.error('Search error:', error);
            this.showError(`Search failed: ${error.message}`);
        } finally {
            this.hideLoading();
        }
        
        // Update URL without page reload
        this.updateURL();
    }
    
    showLoading() {
        const loadingEl = document.getElementById('search-loading');
        const resultsEl = document.getElementById('search-results');
        const noResultsEl = document.getElementById('no-results');
        
        // Add smooth transition
        resultsEl.style.opacity = '0.5';
        resultsEl.style.pointerEvents = 'none';
        
        loadingEl.classList.remove('hidden');
        noResultsEl.classList.add('hidden');
        
        // Add loading animation to search button
        const searchBtn = document.getElementById('search-btn');
        const originalHTML = searchBtn.innerHTML;
        searchBtn.innerHTML = `
            <svg class="animate-spin w-5 h-5 mr-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Searching...
        `;
        searchBtn.disabled = true;
        
        // Store original HTML for restoration
        searchBtn.dataset.originalHtml = originalHTML;
    }
    
    hideLoading() {
        const loadingEl = document.getElementById('search-loading');
        const resultsEl = document.getElementById('search-results');
        const searchBtn = document.getElementById('search-btn');
        
        loadingEl.classList.add('hidden');
        
        // Restore search button
        if (searchBtn.dataset.originalHtml) {
            searchBtn.innerHTML = searchBtn.dataset.originalHtml;
            searchBtn.disabled = false;
        }
        
        // Restore results opacity with smooth transition
        setTimeout(() => {
            resultsEl.style.opacity = '1';
            resultsEl.style.pointerEvents = 'auto';
        }, 100);
    }
    
    showError(message) {
        const container = document.getElementById('search-results');
        container.innerHTML = `
            <div class="bg-red-50 dark:bg-red-900 border border-red-200 dark:border-red-700 rounded-2xl p-6 animate-fade-in">
                <div class="flex items-start">
                    <div class="flex-shrink-0">
                        <div class="w-10 h-10 bg-red-100 dark:bg-red-800 rounded-xl flex items-center justify-center">
                            <svg class="w-5 h-5 text-red-600 dark:text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                            </svg>
                        </div>
                    </div>
                    <div class="ml-4">
                        <h3 class="text-sm font-medium text-red-800 dark:text-red-200">Search Error</h3>
                        <div class="mt-1 text-sm text-red-700 dark:text-red-300">${message}</div>
                        <div class="mt-3">
                            <button onclick="advancedSearch.performSearch()" class="inline-flex items-center px-3 py-2 border border-transparent text-sm leading-4 font-medium rounded-lg text-red-700 dark:text-red-200 bg-red-100 dark:bg-red-800 hover:bg-red-200 dark:hover:bg-red-700 transition-colors">
                                <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
                                </svg>
                                Try Again
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        container.classList.remove('hidden');
    }
    
    displayResults(data) {
        const container = document.getElementById('search-results');
        
        if (data.results.length === 0) {
            container.classList.add('hidden');
            document.getElementById('no-results').classList.remove('hidden');
            return;
        }
        
        container.classList.remove('hidden');
        document.getElementById('no-results').classList.add('hidden');
        
        // Update results count with animation
        const countElement = document.getElementById('results-count');
        const timeElement = document.getElementById('search-time');
        
        // Animate count update
        this.animateNumber(countElement, parseInt(countElement.textContent.replace(/,/g, '') || '0'), data.total);
        
        // Update search time
        const responseTime = data.responseTime || data.took || 0;
        timeElement.textContent = responseTime ? `(${responseTime}ms)` : '';
        
        // Add success indicator for fast searches
        if (responseTime < 100) {
            timeElement.innerHTML = `<span class="text-green-600 dark:text-green-400">(${responseTime}ms ⚡)</span>`;
        }
        
        // Render results with staggered animation
        this.renderResults(data.results);
        
        // Show active filters
        this.updateActiveFilters();
        
        // Scroll to results on mobile
        if (window.innerWidth < 768 && this.currentPage === 1) {
            setTimeout(() => {
                container.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }, 300);
        }
    }
    
    animateNumber(element, start, end) {
        const duration = 500;
        const startTime = performance.now();
        
        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            const current = Math.floor(start + (end - start) * progress);
            element.textContent = current.toLocaleString();
            
            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };
        
        requestAnimationFrame(animate);
    }
    
    renderResults(results = null) {
        if (!results && this.lastResults) {
            results = this.lastResults;
        }
        
        if (!results) return;
        
        this.lastResults = results;
        const container = document.getElementById('search-results');
        
        if (this.currentView === 'grid') {
            container.innerHTML = `
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    ${results.map((doc, index) => this.renderGridItem(doc, index)).join('')}
                </div>
            `;
        } else {
            container.innerHTML = results.map((doc, index) => this.renderListItem(doc, index)).join('');
        }
        
        // Add staggered animation to results
        setTimeout(() => {
            const resultItems = container.querySelectorAll('.search-result-item');
            resultItems.forEach((item, index) => {
                item.style.animationDelay = `${index * 0.05}s`;
                item.classList.add('animate-slide-up');
            });
        }, 50);
    }
    
    renderGridItem(doc, index = 0) {
        const highlights = doc.highlights ? this.formatHighlights(doc.highlights) : '';
        
        return `
            <div class="search-result-item group bg-white dark:bg-gray-800 overflow-hidden shadow-lg rounded-2xl border border-gray-100 dark:border-gray-700 hover:shadow-xl transition-all duration-300 hover:-translate-y-1">
                <div class="px-6 py-6">
                    <div class="flex items-center justify-between mb-4">
                        <div class="flex-shrink-0">
                            ${this.getFileIcon(doc.file_type)}
                        </div>
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">${doc.file_type.toUpperCase()}</span>
                    </div>
                    
                    <div class="mb-4">
                        <h3 class="text-lg font-bold text-gray-900 dark:text-white mb-2 line-clamp-2">
                            <a href="/documents/${doc.id}/" class="hover:text-blue-600 dark:hover:text-blue-400 transition-colors">${doc.title}</a>
                        </h3>
                        <p class="text-sm text-gray-500 dark:text-gray-400 mb-2">${doc.category_name}</p>
                        
                        ${doc.description ? `<p class="text-sm text-gray-600 dark:text-gray-300 mb-3 line-clamp-3">${doc.description}</p>` : ''}
                        ${highlights ? `<div class="text-sm text-gray-600 dark:text-gray-300 mb-3 bg-yellow-50 dark:bg-yellow-900 p-2 rounded-lg">${highlights}</div>` : ''}
                    </div>
                    
                    <div class="flex items-center justify-between text-xs text-gray-500 dark:text-gray-400 mb-4">
                        <span class="flex items-center">
                            <svg class="w-3 h-3 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4"></path>
                            </svg>
                            ${this.formatFileSize(doc.file_size)}
                        </span>
                        <span class="flex items-center">
                            <svg class="w-3 h-3 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                            </svg>
                            ${this.formatDate(doc.created_at)}
                        </span>
                    </div>
                    
                    ${doc.tags.length > 0 ? `
                        <div class="mb-4 flex flex-wrap gap-1">
                            ${doc.tags.slice(0, 2).map(tag => `<span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">#${tag.name}</span>`).join('')}
                            ${doc.tags.length > 2 ? `<span class="text-xs text-gray-500 dark:text-gray-400">+${doc.tags.length - 2} more</span>` : ''}
                        </div>
                    ` : ''}
                    
                    <div class="flex space-x-2">
                        <a href="/documents/${doc.id}/" class="flex-1 inline-flex items-center justify-center px-3 py-2 text-sm font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-800 transition-colors">
                            <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path>
                            </svg>
                            View
                        </a>
                        <a href="/documents/${doc.id}/download/" class="p-2 text-gray-600 dark:text-gray-400 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
                            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                            </svg>
                        </a>
                    </div>
                </div>
            </div>
        `;
    }
    
    renderListItem(doc, index = 0) {
        const highlights = doc.highlights ? this.formatHighlights(doc.highlights) : '';
        
        return `
            <div class="search-result-item group bg-white dark:bg-gray-800 overflow-hidden shadow-lg rounded-2xl border border-gray-100 dark:border-gray-700 hover:shadow-xl transition-all duration-300 hover:-translate-y-1">
                <div class="px-6 py-6">
                    <div class="flex items-start justify-between">
                        <div class="flex-1">
                            <div class="flex items-center space-x-3 mb-3">
                                <div class="flex-shrink-0">
                                    ${this.getFileIcon(doc.file_type)}
                                </div>
                                <div class="flex-1 min-w-0">
                                    <h3 class="text-lg font-bold text-gray-900 dark:text-white truncate">
                                        <a href="/documents/${doc.id}/" class="hover:text-blue-600 dark:hover:text-blue-400 transition-colors">${doc.title}</a>
                                    </h3>
                                    <div class="flex items-center space-x-2 mt-1">
                                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">${doc.file_type.toUpperCase()}</span>
                                        ${doc.score ? `<span class="text-xs text-gray-400 dark:text-gray-500">Score: ${doc.score.toFixed(2)}</span>` : ''}
                                    </div>
                                </div>
                            </div>
                            
                            ${doc.description ? `<p class="text-gray-600 dark:text-gray-300 mb-3 line-clamp-2">${doc.description}</p>` : ''}
                            ${highlights ? `<div class="text-gray-600 dark:text-gray-300 mb-3 text-sm bg-yellow-50 dark:bg-yellow-900 p-2 rounded-lg">${highlights}</div>` : ''}
                            
                            <div class="flex items-center space-x-4 text-sm text-gray-500 dark:text-gray-400 mb-3">
                                <span class="flex items-center">
                                    <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path>
                                    </svg>
                                    ${doc.category_name}
                                </span>
                                <span class="flex items-center">
                                    <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                                    </svg>
                                    ${doc.uploaded_by_username}
                                </span>
                                <span class="flex items-center">
                                    <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                                    </svg>
                                    ${this.formatDate(doc.created_at)}
                                </span>
                                <span>${this.formatFileSize(doc.file_size)}</span>
                            </div>
                            
                            ${doc.tags.length > 0 ? `
                                <div class="flex flex-wrap gap-2">
                                    ${doc.tags.map(tag => `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">#${tag.name}</span>`).join('')}
                                </div>
                            ` : ''}
                        </div>
                        
                        <div class="ml-6 flex-shrink-0 flex flex-col space-y-2">
                            <a href="/documents/${doc.id}/" class="inline-flex items-center px-4 py-2 text-sm font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-800 transition-colors">
                                <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path>
                                </svg>
                                View
                            </a>
                            <a href="/documents/${doc.id}/download/" class="inline-flex items-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
                                <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                                </svg>
                                Download
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    formatHighlights(highlights) {
        const fragments = [];
        
        Object.entries(highlights).forEach(([field, values]) => {
            if (Array.isArray(values)) {
                values.forEach(value => {
                    fragments.push(`...${value}...`);
                });
            }
        });
        
        return fragments.slice(0, 2).join(' ');
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }
    
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString();
    }
    
    getFileIcon(fileType) {
        const iconClasses = {
            'pdf': 'from-red-100 to-pink-100 dark:from-red-900 dark:to-pink-900 text-red-600 dark:text-red-400',
            'doc': 'from-blue-100 to-indigo-100 dark:from-blue-900 dark:to-indigo-900 text-blue-600 dark:text-blue-400',
            'docx': 'from-blue-100 to-indigo-100 dark:from-blue-900 dark:to-indigo-900 text-blue-600 dark:text-blue-400',
            'xls': 'from-green-100 to-emerald-100 dark:from-green-900 dark:to-emerald-900 text-green-600 dark:text-green-400',
            'xlsx': 'from-green-100 to-emerald-100 dark:from-green-900 dark:to-emerald-900 text-green-600 dark:text-green-400',
            'ppt': 'from-orange-100 to-red-100 dark:from-orange-900 dark:to-red-900 text-orange-600 dark:text-orange-400',
            'pptx': 'from-orange-100 to-red-100 dark:from-orange-900 dark:to-red-900 text-orange-600 dark:text-orange-400',
            'txt': 'from-gray-100 to-gray-200 dark:from-gray-700 dark:to-gray-600 text-gray-600 dark:text-gray-400',
            'jpg': 'from-purple-100 to-pink-100 dark:from-purple-900 dark:to-pink-900 text-purple-600 dark:text-purple-400',
            'jpeg': 'from-purple-100 to-pink-100 dark:from-purple-900 dark:to-pink-900 text-purple-600 dark:text-purple-400',
            'png': 'from-purple-100 to-pink-100 dark:from-purple-900 dark:to-pink-900 text-purple-600 dark:text-purple-400',
            'gif': 'from-purple-100 to-pink-100 dark:from-purple-900 dark:to-pink-900 text-purple-600 dark:text-purple-400'
        };
        
        const classes = iconClasses[fileType.toLowerCase()] || iconClasses['txt'];
        
        return `
            <div class="h-12 w-12 rounded-xl bg-gradient-to-r ${classes} flex items-center justify-center group-hover:scale-110 transition-transform duration-200">
                <svg class="h-6 w-6" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clip-rule="evenodd" />
                </svg>
            </div>
        `;
    }
    
    updateFacets(facets) {
        // Update file types facet
        this.updateFacetSection('file-types-facet', facets.file_types || [], 'file_types');
        
        // Update categories facet
        this.updateFacetSection('categories-facet', facets.categories || [], 'categories');
        
        // Update tags facet
        this.updateFacetSection('tags-facet', facets.tags || [], 'tags');
        
        // Update uploaders facet
        this.updateFacetSection('uploaders-facet', facets.uploaders || [], 'uploaders');
    }
    
    updateFacetSection(containerId, items, filterKey) {
        const container = document.getElementById(containerId);
        
        if (items.length === 0) {
            container.innerHTML = `
                <div class="text-center py-6">
                    <div class="w-12 h-12 mx-auto bg-gradient-to-r from-gray-100 to-gray-200 dark:from-gray-700 dark:to-gray-600 rounded-xl flex items-center justify-center mb-3">
                        <svg class="w-6 h-6 text-gray-400 dark:text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"></path>
                        </svg>
                    </div>
                    <p class="text-sm text-gray-500 dark:text-gray-400">No options available</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = items.map(item => {
            const isSelected = this.currentFilters[filterKey] && this.currentFilters[filterKey].includes(item.key);
            
            return `
                <div class="group flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700 rounded-xl hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors cursor-pointer ${isSelected ? 'bg-blue-50 dark:bg-blue-900 border-l-4 border-blue-500' : ''}" data-facet="${filterKey}" data-value="${item.key}">
                    <span class="text-sm font-medium text-gray-700 dark:text-gray-300 ${isSelected ? 'text-blue-700 dark:text-blue-300' : 'group-hover:text-gray-900 dark:group-hover:text-white'}">${item.key}</span>
                    <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${isSelected ? 'bg-blue-100 text-blue-800 dark:bg-blue-800 dark:text-blue-200' : 'bg-gray-200 text-gray-600 dark:bg-gray-600 dark:text-gray-300'}">${item.count}</span>
                </div>
            `;
        }).join('');
        
        // Bind click events
        container.querySelectorAll('[data-facet]').forEach(item => {
            item.addEventListener('click', () => {
                const facet = item.dataset.facet;
                const value = item.dataset.value;
                this.toggleFacetItem(facet, value);
            });
        });
    }
    
    toggleFacetItem(facet, value) {
        if (!this.currentFilters[facet]) {
            this.currentFilters[facet] = [];
        }
        
        const index = this.currentFilters[facet].indexOf(value);
        if (index > -1) {
            this.currentFilters[facet].splice(index, 1);
            if (this.currentFilters[facet].length === 0) {
                delete this.currentFilters[facet];
            }
        } else {
            this.currentFilters[facet].push(value);
        }
        
        this.performSearch();
    }
    
    updateActiveFilters() {
        const container = document.getElementById('active-filters');
        const filtersContainer = document.getElementById('active-filters-container');
        const filters = [];
        
        Object.entries(this.currentFilters).forEach(([key, value]) => {
            if (Array.isArray(value)) {
                value.forEach(v => {
                    filters.push({ key, value: v, display: this.getFilterDisplayName(key, v) });
                });
            } else if (key === 'date_from' || key === 'date_to') {
                filters.push({ key, value, display: `${key.replace('_', ' ')}: ${value}` });
            } else if (key === 'min_size' || key === 'max_size') {
                const mb = (value / (1024 * 1024)).toFixed(1);
                filters.push({ key, value, display: `${key.replace('_', ' ')}: ${mb}MB` });
            }
        });
        
        if (filters.length > 0) {
            filtersContainer.innerHTML = filters.map(filter => `
                <span class="inline-flex items-center px-4 py-2 rounded-xl text-sm font-medium bg-gradient-to-r from-blue-100 to-indigo-100 dark:from-blue-900 dark:to-indigo-900 text-blue-800 dark:text-blue-200 border border-blue-200 dark:border-blue-700">
                    ${filter.display}
                    <button type="button" class="ml-2 text-blue-600 dark:text-blue-300 hover:text-blue-800 dark:hover:text-blue-100 transition-colors" onclick="advancedSearch.removeFilter('${filter.key}', '${filter.value}')">
                        <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                        </svg>
                    </button>
                </span>
            `).join('');
            container.classList.remove('hidden');
        } else {
            container.classList.add('hidden');
        }
    }
    
    getFilterDisplayName(key, value) {
        const displayNames = {
            file_types: `Type: ${value.toUpperCase()}`,
            categories: `Category: ${value}`,
            tags: `Tag: #${value}`,
            uploaders: `Uploader: ${value}`,
            date_ranges: `Date: ${value.replace('_', ' ')}`,
            file_sizes: `Size: ${value.replace('_', ' ')}`
        };
        
        return displayNames[key] || `${key}: ${value}`;
    }
    
    removeFilter(key, value) {
        if (Array.isArray(this.currentFilters[key])) {
            const index = this.currentFilters[key].indexOf(value);
            if (index > -1) {
                this.currentFilters[key].splice(index, 1);
                if (this.currentFilters[key].length === 0) {
                    delete this.currentFilters[key];
                }
            }
        } else {
            delete this.currentFilters[key];
        }
        
        this.performSearch();
    }
    
    clearAllFilters() {
        this.currentFilters = {};
        
        // Clear form inputs
        document.getElementById('date-from').value = '';
        document.getElementById('date-to').value = '';
        document.getElementById('min-size').value = '';
        document.getElementById('max-size').value = '';
        
        // Clear selections
        document.querySelectorAll('.facet-item.selected').forEach(item => {
            item.classList.remove('selected');
        });
        
        document.querySelectorAll('[data-date-range].selected').forEach(item => {
            item.classList.remove('selected');
        });
        
        document.querySelectorAll('[data-size-range].selected').forEach(item => {
            item.classList.remove('selected');
        });
        
        this.performSearch();
    }
    
    updatePagination(data) {
        const container = document.getElementById('pagination');
        
        if (data.total_pages <= 1) {
            container.classList.add('hidden');
            return;
        }
        
        container.classList.remove('hidden');
        
        // Update pagination info
        const start = (data.page - 1) * data.page_size + 1;
        const end = Math.min(data.page * data.page_size, data.total);
        
        document.getElementById('page-start').textContent = start;
        document.getElementById('page-end').textContent = end;
        document.getElementById('total-results').textContent = data.total.toLocaleString();
        
        // Generate pagination links
        const linksContainer = document.getElementById('pagination-links');
        const links = [];
        
        // Previous button
        if (data.page > 1) {
            links.push(`
                <button onclick="advancedSearch.performSearch(${data.page - 1})" class="relative inline-flex items-center px-3 py-2 rounded-l-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-sm font-medium text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                    <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>
                    </svg>
                </button>
            `);
        }
        
        // Page numbers
        const startPage = Math.max(1, data.page - 2);
        const endPage = Math.min(data.total_pages, data.page + 2);
        
        for (let i = startPage; i <= endPage; i++) {
            const isActive = i === data.page;
            links.push(`
                <button onclick="advancedSearch.performSearch(${i})" class="relative inline-flex items-center px-4 py-2 border text-sm font-medium transition-colors ${
                    isActive 
                        ? 'z-10 bg-gradient-to-r from-blue-600 to-indigo-600 border-blue-600 text-white shadow-lg' 
                        : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700'
                }">
                    ${i}
                </button>
            `);
        }
        
        // Next button
        if (data.page < data.total_pages) {
            links.push(`
                <button onclick="advancedSearch.performSearch(${data.page + 1})" class="relative inline-flex items-center px-3 py-2 rounded-r-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-sm font-medium text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                    <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
                    </svg>
                </button>
            `);
        }
        
        linksContainer.innerHTML = links.join('');
    }
    
    async saveSearch(e) {
        e.preventDefault();
        
        const formData = new FormData(e.target);
        const searchData = {
            name: formData.get('name'),
            description: formData.get('description'),
            query: this.currentQuery,
            filters: this.currentFilters,
            sort: this.currentSort
        };
        
        try {
            const response = await fetch('/search/saved/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify(searchData)
            });
            
            if (response.ok) {
                this.hideSaveSearchModal();
                this.loadSavedSearches();
                this.showMessage('Search saved successfully!', 'success');
            } else {
                this.showMessage('Failed to save search. Please try again.', 'error');
            }
        } catch (error) {
            console.error('Error saving search:', error);
            this.showMessage('Failed to save search. Please try again.', 'error');
        }
    }
    
    async loadSavedSearches() {
        try {
            const response = await fetch('/search/saved/');
            const data = await response.json();
            
            this.savedSearches = data.searches || [];
            this.updateSavedSearchesList();
        } catch (error) {
            console.error('Error loading saved searches:', error);
        }
    }
    
    updateSavedSearchesList() {
        const container = document.getElementById('saved-searches-list');
        
        if (this.savedSearches.length === 0) {
            container.innerHTML = `
                <div class="text-center py-8">
                    <div class="w-16 h-16 mx-auto bg-gradient-to-r from-blue-100 to-indigo-100 dark:from-blue-900 dark:to-indigo-900 rounded-2xl flex items-center justify-center mb-4">
                        <svg class="w-8 h-8 text-blue-600 dark:text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"></path>
                        </svg>
                    </div>
                    <p class="text-sm text-gray-500 dark:text-gray-400">No saved searches yet</p>
                    <p class="text-xs text-gray-400 dark:text-gray-500 mt-1">Save searches to access them quickly later</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = this.savedSearches.map(search => `
            <div class="group bg-gray-50 dark:bg-gray-700 rounded-xl p-4 hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors">
                <div class="flex items-start justify-between">
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center mb-2">
                            <div class="p-1 bg-gradient-to-r from-blue-100 to-indigo-100 dark:from-blue-900 dark:to-indigo-900 rounded-lg mr-2">
                                <svg class="w-4 h-4 text-blue-600 dark:text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"></path>
                                </svg>
                            </div>
                            <h4 class="text-sm font-bold text-gray-900 dark:text-white truncate">${search.name}</h4>
                        </div>
                        ${search.description ? `<p class="text-xs text-gray-600 dark:text-gray-300 mb-2">${search.description}</p>` : ''}
                        <p class="text-xs text-gray-500 dark:text-gray-400">Query: "${search.query || 'All documents'}"</p>
                    </div>
                    <div class="flex space-x-2 ml-3">
                        <button onclick="advancedSearch.loadSavedSearch(${search.id})" class="px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-800 transition-colors">Load</button>
                        <button onclick="advancedSearch.deleteSavedSearch(${search.id})" class="px-3 py-1 text-xs font-medium text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900 rounded-lg hover:bg-red-100 dark:hover:bg-red-800 transition-colors">Delete</button>
                    </div>
                </div>
            </div>
        `).join('');
    }
    
    async loadSavedSearch(searchId) {
        const search = this.savedSearches.find(s => s.id === searchId);
        if (!search) return;
        
        // Load search parameters
        document.getElementById('search-query').value = search.query || '';
        this.currentFilters = search.filters || {};
        this.currentSort = search.sort || { by: 'relevance', order: 'desc' };
        
        // Update UI
        document.getElementById('sort-by').value = this.currentSort.by;
        document.getElementById('sort-order').value = this.currentSort.order;
        
        // Perform search
        this.performSearch();
        
        // Hide modal
        this.hideSearchHistory();
    }
    
    async deleteSavedSearch(searchId) {
        if (!confirm('Are you sure you want to delete this saved search?')) return;
        
        try {
            const response = await fetch(`/search/saved/${searchId}/`, {
                method: 'DELETE',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });
            
            if (response.ok) {
                this.loadSavedSearches();
                this.showMessage('Saved search deleted successfully!', 'success');
            } else {
                this.showMessage('Failed to delete saved search.', 'error');
            }
        } catch (error) {
            console.error('Error deleting saved search:', error);
            this.showMessage('Failed to delete saved search.', 'error');
        }
    }
    
    loadSearchHistory() {
        const history = JSON.parse(localStorage.getItem('searchHistory') || '[]');
        this.searchHistory = history.slice(0, 10); // Keep only last 10 searches
        this.updateSearchHistoryList();
    }
    
    addToSearchHistory() {
        if (!this.currentQuery.trim()) return;
        
        const searchItem = {
            query: this.currentQuery,
            filters: { ...this.currentFilters },
            timestamp: new Date().toISOString(),
            results_count: document.getElementById('results-count').textContent
        };
        
        // Remove duplicate if exists
        this.searchHistory = this.searchHistory.filter(item => 
            item.query !== searchItem.query || JSON.stringify(item.filters) !== JSON.stringify(searchItem.filters)
        );
        
        // Add to beginning
        this.searchHistory.unshift(searchItem);
        
        // Keep only last 10
        this.searchHistory = this.searchHistory.slice(0, 10);
        
        // Save to localStorage
        localStorage.setItem('searchHistory', JSON.stringify(this.searchHistory));
        
        this.updateSearchHistoryList();
    }
    
    updateSearchHistoryList() {
        const container = document.getElementById('recent-searches-list');
        
        if (this.searchHistory.length === 0) {
            container.innerHTML = `
                <div class="text-center py-8">
                    <div class="w-16 h-16 mx-auto bg-gradient-to-r from-green-100 to-emerald-100 dark:from-green-900 dark:to-emerald-900 rounded-2xl flex items-center justify-center mb-4">
                        <svg class="w-8 h-8 text-green-600 dark:text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                        </svg>
                    </div>
                    <p class="text-sm text-gray-500 dark:text-gray-400">No recent searches</p>
                    <p class="text-xs text-gray-400 dark:text-gray-500 mt-1">Your search history will appear here</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = this.searchHistory.map((search, index) => `
            <div class="group bg-gray-50 dark:bg-gray-700 rounded-xl p-4 hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors">
                <div class="flex items-start justify-between">
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center mb-2">
                            <div class="p-1 bg-gradient-to-r from-green-100 to-emerald-100 dark:from-green-900 dark:to-emerald-900 rounded-lg mr-2">
                                <svg class="w-4 h-4 text-green-600 dark:text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
                                </svg>
                            </div>
                            <h4 class="text-sm font-bold text-gray-900 dark:text-white truncate">"${search.query}"</h4>
                        </div>
                        <p class="text-xs text-gray-500 dark:text-gray-400 mb-1">${search.results_count} results • ${this.formatDate(search.timestamp)}</p>
                        ${Object.keys(search.filters).length > 0 ? `<p class="text-xs text-gray-600 dark:text-gray-300">Filters: ${Object.keys(search.filters).join(', ')}</p>` : ''}
                    </div>
                    <div class="flex space-x-2 ml-3">
                        <button onclick="advancedSearch.loadSearchFromHistory(${index})" class="px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-800 transition-colors">Load</button>
                        <button onclick="advancedSearch.removeFromHistory(${index})" class="px-3 py-1 text-xs font-medium text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900 rounded-lg hover:bg-red-100 dark:hover:bg-red-800 transition-colors">Remove</button>
                    </div>
                </div>
            </div>
        `).join('');
    }
    
    loadSearchFromHistory(index) {
        const search = this.searchHistory[index];
        if (!search) return;
        
        // Load search parameters
        document.getElementById('search-query').value = search.query;
        this.currentFilters = search.filters || {};
        
        // Perform search
        this.performSearch();
        
        // Hide modal
        this.hideSearchHistory();
    }
    
    removeFromHistory(index) {
        this.searchHistory.splice(index, 1);
        localStorage.setItem('searchHistory', JSON.stringify(this.searchHistory));
        this.updateSearchHistoryList();
    }
    
    initializeFromURL() {
        const params = new URLSearchParams(window.location.search);
        
        if (params.has('q')) {
            document.getElementById('search-query').value = params.get('q');
            this.performSearch();
        }
    }
    
    updateURL() {
        const params = new URLSearchParams();
        
        if (this.currentQuery) {
            params.set('q', this.currentQuery);
        }
        
        Object.entries(this.currentFilters).forEach(([key, value]) => {
            if (Array.isArray(value)) {
                value.forEach(v => params.append(key, v));
            } else {
                params.set(key, value);
            }
        });
        
        if (this.currentPage > 1) {
            params.set('page', this.currentPage);
        }
        
        if (this.currentSort.by !== 'relevance') {
            params.set('sort_by', this.currentSort.by);
        }
        
        if (this.currentSort.order !== 'desc') {
            params.set('sort_order', this.currentSort.order);
        }
        
        const newURL = `${window.location.pathname}${params.toString() ? '?' + params.toString() : ''}`;
        window.history.replaceState({}, '', newURL);
    }
    
    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
               document.querySelector('meta[name=csrf-token]')?.getAttribute('content') || '';
    }
    
    showMessage(message, type = 'info') {
        // Create and show a toast message
        const toast = document.createElement('div');
        const icons = {
            success: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
                      </svg>`,
            error: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                     <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                   </svg>`,
            info: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                  </svg>`
        };
        
        toast.className = `toast-notification fixed top-4 right-4 z-50 flex items-center p-4 rounded-xl shadow-lg max-w-sm ${
            type === 'success' ? 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200 border border-green-200 dark:border-green-700' :
            type === 'error' ? 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200 border border-red-200 dark:border-red-700' :
            'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 border border-blue-200 dark:border-blue-700'
        }`;
        
        toast.innerHTML = `
            <div class="flex-shrink-0 mr-3">
                ${icons[type]}
            </div>
            <div class="flex-1 text-sm font-medium">
                ${message}
            </div>
            <button onclick="this.parentElement.remove()" class="flex-shrink-0 ml-3 text-current opacity-70 hover:opacity-100 transition-opacity">
                <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                </svg>
            </button>
        `;
        
        document.body.appendChild(toast);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, 5000);
    }
}

// Modal functions
function showSaveSearchModal() {
    document.getElementById('save-search-modal').classList.remove('hidden');
}

function hideSaveSearchModal() {
    document.getElementById('save-search-modal').classList.add('hidden');
    document.getElementById('save-search-form').reset();
}

function showSearchHistory() {
    document.getElementById('search-history-modal').classList.remove('hidden');
}

function hideSearchHistory() {
    document.getElementById('search-history-modal').classList.add('hidden');
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.advancedSearch = new AdvancedSearch();
});