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
        
        // Clear previous timeout
        if (this.suggestionTimeout) {
            clearTimeout(this.suggestionTimeout);
        }
        
        // Show suggestions after a short delay
        if (query.length >= 2) {
            this.suggestionTimeout = setTimeout(() => {
                this.fetchSuggestions(query);
            }, 300);
        } else {
            this.hideSuggestions();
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
            const response = await fetch(`/search/suggest/?q=${encodeURIComponent(query)}&types=documents,categories,tags,users`);
            const data = await response.json();
            
            this.displaySuggestions(data.suggestions);
        } catch (error) {
            console.error('Error fetching suggestions:', error);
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
        document.getElementById('grid-view-btn').classList.toggle('text-blue-600', view === 'grid');
        document.getElementById('grid-view-btn').classList.toggle('border-blue-300', view === 'grid');
        document.getElementById('grid-view-btn').classList.toggle('bg-blue-50', view === 'grid');
        
        document.getElementById('list-view-btn').classList.toggle('text-blue-600', view === 'list');
        document.getElementById('list-view-btn').classList.toggle('border-blue-300', view === 'list');
        document.getElementById('list-view-btn').classList.toggle('bg-blue-50', view === 'list');
        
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
        
        // Show loading
        this.showLoading();
        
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
        
        try {
            const response = await fetch(`/search/faceted/?${params}`);
            const data = await response.json();
            
            if (data.error) {
                this.showError(data.error);
            } else {
                this.displayResults(data);
                this.updateFacets(data.facets);
                this.updatePagination(data);
                this.addToSearchHistory();
            }
        } catch (error) {
            console.error('Search error:', error);
            this.showError('Search service unavailable. Please try again.');
        } finally {
            this.hideLoading();
        }
        
        // Update URL
        this.updateURL();
    }
    
    showLoading() {
        document.getElementById('search-loading').classList.remove('hidden');
        document.getElementById('search-results').classList.add('hidden');
        document.getElementById('no-results').classList.add('hidden');
    }
    
    hideLoading() {
        document.getElementById('search-loading').classList.add('hidden');
    }
    
    showError(message) {
        const container = document.getElementById('search-results');
        container.innerHTML = `
            <div class="bg-red-50 border border-red-200 rounded-lg p-4">
                <div class="flex">
                    <svg class="w-5 h-5 text-red-400 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                    </svg>
                    <div class="text-sm text-red-700">${message}</div>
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
        
        // Update results count
        document.getElementById('results-count').textContent = data.total.toLocaleString();
        document.getElementById('search-time').textContent = data.took ? `(${data.took}ms)` : '';
        
        // Render results
        this.renderResults(data.results);
        
        // Show active filters
        this.updateActiveFilters();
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
                    ${results.map(doc => this.renderGridItem(doc)).join('')}
                </div>
            `;
        } else {
            container.innerHTML = results.map(doc => this.renderListItem(doc)).join('');
        }
    }
    
    renderGridItem(doc) {
        const highlights = doc.highlights ? this.formatHighlights(doc.highlights) : '';
        
        return `
            <div class="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                <div class="flex items-start justify-between mb-2">
                    <div class="flex-1">
                        <h3 class="text-sm font-medium text-gray-900 truncate">
                            <a href="/documents/${doc.id}/" class="hover:text-blue-600">${doc.title}</a>
                        </h3>
                        <p class="text-xs text-gray-500 mt-1">${doc.category_name}</p>
                    </div>
                    <span class="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">${doc.file_type.toUpperCase()}</span>
                </div>
                
                ${doc.description ? `<p class="text-sm text-gray-600 mb-2 line-clamp-2">${doc.description}</p>` : ''}
                ${highlights ? `<div class="text-sm text-gray-600 mb-2">${highlights}</div>` : ''}
                
                <div class="flex items-center justify-between text-xs text-gray-500">
                    <span>${this.formatFileSize(doc.file_size)}</span>
                    <span>${this.formatDate(doc.created_at)}</span>
                </div>
                
                ${doc.tags.length > 0 ? `
                    <div class="mt-2 flex flex-wrap gap-1">
                        ${doc.tags.slice(0, 3).map(tag => `<span class="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">#${tag.name}</span>`).join('')}
                        ${doc.tags.length > 3 ? `<span class="text-xs text-gray-500">+${doc.tags.length - 3} more</span>` : ''}
                    </div>
                ` : ''}
            </div>
        `;
    }
    
    renderListItem(doc) {
        const highlights = doc.highlights ? this.formatHighlights(doc.highlights) : '';
        
        return `
            <div class="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-sm transition-shadow">
                <div class="flex items-start justify-between">
                    <div class="flex-1">
                        <div class="flex items-center space-x-3 mb-2">
                            <h3 class="text-lg font-medium text-gray-900">
                                <a href="/documents/${doc.id}/" class="hover:text-blue-600">${doc.title}</a>
                            </h3>
                            <span class="text-sm text-gray-400 bg-gray-100 px-2 py-1 rounded">${doc.file_type.toUpperCase()}</span>
                            ${doc.score ? `<span class="text-xs text-gray-400">Score: ${doc.score.toFixed(2)}</span>` : ''}
                        </div>
                        
                        ${doc.description ? `<p class="text-gray-600 mb-2">${doc.description}</p>` : ''}
                        ${highlights ? `<div class="text-gray-600 mb-2">${highlights}</div>` : ''}
                        
                        <div class="flex items-center space-x-4 text-sm text-gray-500">
                            <span class="flex items-center">
                                <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
                                </svg>
                                ${doc.category_name}
                            </span>
                            <span class="flex items-center">
                                <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                                </svg>
                                ${doc.uploaded_by_username}
                            </span>
                            <span>${this.formatFileSize(doc.file_size)}</span>
                            <span>${this.formatDate(doc.created_at)}</span>
                        </div>
                        
                        ${doc.tags.length > 0 ? `
                            <div class="mt-3 flex flex-wrap gap-2">
                                ${doc.tags.map(tag => `<span class="text-sm bg-blue-100 text-blue-800 px-2 py-1 rounded">#${tag.name}</span>`).join('')}
                            </div>
                        ` : ''}
                    </div>
                    
                    <div class="ml-4 flex-shrink-0">
                        <a href="/documents/${doc.id}/download/" class="btn-outline btn-sm">
                            <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                            </svg>
                            Download
                        </a>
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
            container.innerHTML = '<p class="text-sm text-gray-500">No options available</p>';
            return;
        }
        
        container.innerHTML = items.map(item => {
            const isSelected = this.currentFilters[filterKey] && this.currentFilters[filterKey].includes(item.key);
            
            return `
                <div class="facet-item ${isSelected ? 'selected' : ''}" data-facet="${filterKey}" data-value="${item.key}">
                    <span class="text-sm">${item.key}</span>
                    <span class="text-xs text-gray-500">${item.count}</span>
                </div>
            `;
        }).join('');
        
        // Bind click events
        container.querySelectorAll('.facet-item').forEach(item => {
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
            container.innerHTML = filters.map(filter => `
                <span class="inline-flex items-center px-3 py-1 rounded-full text-sm bg-blue-100 text-blue-800">
                    ${filter.display}
                    <button type="button" class="ml-2 text-blue-600 hover:text-blue-800" onclick="advancedSearch.removeFilter('${filter.key}', '${filter.value}')">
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
                <button onclick="advancedSearch.performSearch(${data.page - 1})" class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50">
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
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
                <button onclick="advancedSearch.performSearch(${i})" class="relative inline-flex items-center px-4 py-2 border text-sm font-medium ${
                    isActive 
                        ? 'z-10 bg-blue-50 border-blue-500 text-blue-600' 
                        : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'
                }">
                    ${i}
                </button>
            `);
        }
        
        // Next button
        if (data.page < data.total_pages) {
            links.push(`
                <button onclick="advancedSearch.performSearch(${data.page + 1})" class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50">
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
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
            container.innerHTML = '<p class="text-sm text-gray-500">No saved searches</p>';
            return;
        }
        
        container.innerHTML = this.savedSearches.map(search => `
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div class="flex-1">
                    <h4 class="text-sm font-medium text-gray-900">${search.name}</h4>
                    ${search.description ? `<p class="text-xs text-gray-600">${search.description}</p>` : ''}
                    <p class="text-xs text-gray-500 mt-1">Query: "${search.query || 'All documents'}"</p>
                </div>
                <div class="flex space-x-2">
                    <button onclick="advancedSearch.loadSavedSearch(${search.id})" class="text-blue-600 hover:text-blue-800 text-sm">Load</button>
                    <button onclick="advancedSearch.deleteSavedSearch(${search.id})" class="text-red-600 hover:text-red-800 text-sm">Delete</button>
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
            container.innerHTML = '<p class="text-sm text-gray-500">No recent searches</p>';
            return;
        }
        
        container.innerHTML = this.searchHistory.map((search, index) => `
            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div class="flex-1">
                    <h4 class="text-sm font-medium text-gray-900">"${search.query}"</h4>
                    <p class="text-xs text-gray-500">${search.results_count} results • ${this.formatDate(search.timestamp)}</p>
                    ${Object.keys(search.filters).length > 0 ? `<p class="text-xs text-gray-600">Filters: ${Object.keys(search.filters).join(', ')}</p>` : ''}
                </div>
                <div class="flex space-x-2">
                    <button onclick="advancedSearch.loadSearchFromHistory(${index})" class="text-blue-600 hover:text-blue-800 text-sm">Load</button>
                    <button onclick="advancedSearch.removeFromHistory(${index})" class="text-red-600 hover:text-red-800 text-sm">Remove</button>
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
        toast.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg ${
            type === 'success' ? 'bg-green-100 text-green-800 border border-green-200' :
            type === 'error' ? 'bg-red-100 text-red-800 border border-red-200' :
            'bg-blue-100 text-blue-800 border border-blue-200'
        }`;
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.remove();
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