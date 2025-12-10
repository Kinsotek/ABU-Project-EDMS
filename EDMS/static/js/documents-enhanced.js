/**
 * Enhanced Document Management JavaScript
 * Provides advanced functionality for document management interface
 */

class DocumentManager {
    constructor() {
        this.selectedDocuments = new Set();
        this.currentView = 'grid';
        this.init();
    }

    init() {
        this.bindEvents();
        this.initializeView();
        this.setupLiveSearch();
        this.setupKeyboardShortcuts();
    }

    bindEvents() {
        // View toggle
        document.getElementById('grid-view-btn')?.addEventListener('click', () => this.toggleView('grid'));
        document.getElementById('list-view-btn')?.addEventListener('click', () => this.toggleView('list'));

        // Selection for grid view
        document.getElementById('select-all')?.addEventListener('change', (e) => this.toggleSelectAll(e.target.checked));
        
        // Selection for list view
        document.getElementById('select-all-list')?.addEventListener('change', (e) => this.toggleSelectAll(e.target.checked));
        
        // Filter form
        document.getElementById('filter-form')?.addEventListener('submit', (e) => this.handleFilterSubmit(e));
        
        // Auto-submit on filter changes
        const filterInputs = document.querySelectorAll('#filter-form select, #filter-form input[type="date"]');
        filterInputs.forEach(input => {
            input.addEventListener('change', () => this.debounce(() => this.submitFilters(), 500));
        });

        // Document selection
        document.addEventListener('change', (e) => {
            if (e.target.classList.contains('document-checkbox')) {
                this.updateSelection();
            }
        });

        // Keyboard navigation
        document.addEventListener('keydown', (e) => this.handleKeyboardNavigation(e));
    }

    initializeView() {
        const urlParams = new URLSearchParams(window.location.search);
        const viewMode = urlParams.get('view') || 'grid';
        this.toggleView(viewMode);
    }

    toggleView(view) {
        this.currentView = view;
        
        const gridView = document.getElementById('grid-view');
        const listView = document.getElementById('list-view');
        const gridBtn = document.getElementById('grid-view-btn');
        const listBtn = document.getElementById('list-view-btn');

        if (view === 'grid') {
            gridView?.classList.remove('hidden');
            listView?.classList.add('hidden');
            gridBtn?.classList.add('bg-gray-100', 'dark:bg-gray-700');
            listBtn?.classList.remove('bg-gray-100', 'dark:bg-gray-700');
        } else {
            gridView?.classList.add('hidden');
            listView?.classList.remove('hidden');
            gridBtn?.classList.remove('bg-gray-100', 'dark:bg-gray-700');
            listBtn?.classList.add('bg-gray-100', 'dark:bg-gray-700');
        }

        // Update URL
        const url = new URL(window.location);
        url.searchParams.set('view', view);
        window.history.replaceState({}, '', url);
    }

    toggleSelectAll(checked) {
        const checkboxes = document.querySelectorAll('.document-checkbox');
        checkboxes.forEach(checkbox => {
            checkbox.checked = checked;
            const documentId = checkbox.dataset.documentId;
            if (checked) {
                this.selectedDocuments.add(documentId);
            } else {
                this.selectedDocuments.delete(documentId);
            }
        });
        this.updateSelectionUI();
    }

    updateSelection() {
        const checkboxes = document.querySelectorAll('.document-checkbox');
        this.selectedDocuments.clear();
        
        checkboxes.forEach(checkbox => {
            if (checkbox.checked) {
                this.selectedDocuments.add(checkbox.dataset.documentId);
            }
        });

        // Update select all checkbox for grid view
        const selectAllCheckbox = document.getElementById('select-all');
        if (selectAllCheckbox) {
            const totalCheckboxes = checkboxes.length;
            const selectedCount = this.selectedDocuments.size;
            
            selectAllCheckbox.checked = selectedCount === totalCheckboxes && totalCheckboxes > 0;
            selectAllCheckbox.indeterminate = selectedCount > 0 && selectedCount < totalCheckboxes;
        }
        
        // Update select all checkbox for list view
        const selectAllListCheckbox = document.getElementById('select-all-list');
        if (selectAllListCheckbox) {
            const totalCheckboxes = checkboxes.length;
            const selectedCount = this.selectedDocuments.size;
            
            selectAllListCheckbox.checked = selectedCount === totalCheckboxes && totalCheckboxes > 0;
            selectAllListCheckbox.indeterminate = selectedCount > 0 && selectedCount < totalCheckboxes;
        }

        this.updateSelectionUI();
    }

    updateSelectionUI() {
        const bulkActions = document.getElementById('bulk-actions');
        const bulkActionsList = document.getElementById('bulk-actions-list');
        const selectedCount = document.getElementById('selected-count');
        const selectedCountList = document.getElementById('selected-count-list');
        
        if (this.selectedDocuments.size > 0) {
            if (this.currentView === 'grid') {
                bulkActions?.classList.remove('hidden');
                bulkActionsList?.classList.add('hidden');
            } else {
                bulkActions?.classList.add('hidden');
                bulkActionsList?.classList.remove('hidden');
            }
            
            if (selectedCount) {
                selectedCount.textContent = `${this.selectedDocuments.size} selected`;
            }
            if (selectedCountList) {
                selectedCountList.textContent = `${this.selectedDocuments.size} selected`;
            }
        } else {
            bulkActions?.classList.add('hidden');
            bulkActionsList?.classList.add('hidden');
        }
    }

    clearSelection() {
        this.selectedDocuments.clear();
        const checkboxes = document.querySelectorAll('.document-checkbox');
        checkboxes.forEach(checkbox => checkbox.checked = false);
        document.getElementById('select-all').checked = false;
        document.getElementById('select-all-list').checked = false;
        this.updateSelectionUI();
    }

    setupLiveSearch() {
        const searchInput = document.getElementById('search');
        if (!searchInput) return;

        let searchTimeout;
        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                if (e.target.value.length >= 2 || e.target.value.length === 0) {
                    this.performLiveSearch(e.target.value);
                }
            }, 300);
        });
    }

    async performLiveSearch(query) {
        if (!query.trim()) return;

        // Show loading indicator
        this.showSearchLoading();

        try {
            const response = await fetch(`/documents/ajax/live-search/?q=${encodeURIComponent(query)}&limit=5`);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                this.showSearchSuggestions(data.results);
            } else {
                this.hideSearchSuggestions();
                console.warn('Search returned no results:', data.message);
            }
        } catch (error) {
            console.error('Live search error:', error);
            this.hideSearchSuggestions();
            // Optionally show error message to user
            if (error.name !== 'AbortError') {
                this.showNotification('Search temporarily unavailable', 'warning');
            }
        }
    }

    showSearchLoading() {
        const searchInput = document.getElementById('search');
        if (!searchInput) return;
        
        // Add loading indicator to search input
        searchInput.classList.add('loading');
        
        // Remove existing suggestions
        this.hideSearchSuggestions();
    }

    hideSearchSuggestions() {
        const existingSuggestions = document.getElementById('search-suggestions');
        if (existingSuggestions) {
            existingSuggestions.remove();
        }
        
        const searchInput = document.getElementById('search');
        if (searchInput) {
            searchInput.classList.remove('loading');
        }
    }

    showSearchSuggestions(results) {
        // Remove existing suggestions and loading state
        this.hideSearchSuggestions();

        if (results.length === 0) {
            this.showNoResultsMessage();
            return;
        }

        const searchInput = document.getElementById('search');
        if (!searchInput) return;
        
        const suggestions = document.createElement('div');
        suggestions.id = 'search-suggestions';
        suggestions.className = 'absolute z-50 w-full bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-600 rounded-md shadow-lg mt-1 max-h-64 overflow-y-auto';

        results.forEach((result, index) => {
            const item = document.createElement('div');
            item.className = 'px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer border-b border-gray-100 dark:border-gray-600 last:border-b-0 transition-colors';
            item.setAttribute('role', 'option');
            item.setAttribute('tabindex', '-1');
            item.dataset.index = index;
            
            item.innerHTML = `
                <div class="flex items-center space-x-3">
                    <div class="flex-shrink-0">
                        <div class="w-8 h-8 rounded-lg flex items-center justify-center ${this.getFileTypeColor(result.file_type)}">
                            ${this.getFileTypeIcon(result.file_type)}
                        </div>
                    </div>
                    <div class="flex-1 min-w-0">
                        <p class="text-sm font-medium text-gray-900 dark:text-white truncate">${this.escapeHtml(result.title)}</p>
                        <p class="text-xs text-gray-500 dark:text-gray-400">${result.category || 'No category'} • ${result.file_size}</p>
                    </div>
                    <div class="flex-shrink-0">
                        <svg class="w-4 h-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                        </svg>
                    </div>
                </div>
            `;
            
            item.addEventListener('click', () => {
                window.location.href = result.url;
            });
            
            // Keyboard navigation
            item.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    window.location.href = result.url;
                }
            });
            
            suggestions.appendChild(item);
        });

        // Position suggestions
        const searchContainer = searchInput.parentElement;
        searchContainer.style.position = 'relative';
        searchContainer.appendChild(suggestions);

        // Add keyboard navigation
        this.setupSuggestionNavigation(suggestions);

        // Hide suggestions when clicking outside
        document.addEventListener('click', (e) => {
            if (!searchContainer.contains(e.target)) {
                suggestions.remove();
            }
        }, { once: true });
    }

    showNoResultsMessage() {
        const searchInput = document.getElementById('search');
        if (!searchInput) return;
        
        const suggestions = document.createElement('div');
        suggestions.id = 'search-suggestions';
        suggestions.className = 'absolute z-50 w-full bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-600 rounded-md shadow-lg mt-1';
        
        suggestions.innerHTML = `
            <div class="px-4 py-3 text-center text-gray-500 dark:text-gray-400">
                <svg class="w-6 h-6 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                <p class="text-sm">No documents found</p>
            </div>
        `;
        
        const searchContainer = searchInput.parentElement;
        searchContainer.appendChild(suggestions);
        
        // Auto-hide after 3 seconds
        setTimeout(() => {
            if (suggestions.parentElement) {
                suggestions.remove();
            }
        }, 3000);
    }

    setupSuggestionNavigation(suggestions) {
        const items = suggestions.querySelectorAll('[role="option"]');
        let selectedIndex = -1;
        
        const searchInput = document.getElementById('search');
        if (!searchInput) return;
        
        const handleKeyDown = (e) => {
            switch (e.key) {
                case 'ArrowDown':
                    e.preventDefault();
                    selectedIndex = Math.min(selectedIndex + 1, items.length - 1);
                    this.highlightSuggestion(items, selectedIndex);
                    break;
                case 'ArrowUp':
                    e.preventDefault();
                    selectedIndex = Math.max(selectedIndex - 1, -1);
                    this.highlightSuggestion(items, selectedIndex);
                    break;
                case 'Enter':
                    e.preventDefault();
                    if (selectedIndex >= 0 && items[selectedIndex]) {
                        items[selectedIndex].click();
                    }
                    break;
                case 'Escape':
                    suggestions.remove();
                    searchInput.blur();
                    break;
            }
        };
        
        searchInput.addEventListener('keydown', handleKeyDown);
        
        // Clean up event listener when suggestions are removed
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.type === 'childList' && !document.contains(suggestions)) {
                    searchInput.removeEventListener('keydown', handleKeyDown);
                    observer.disconnect();
                }
            });
        });
        
        observer.observe(document.body, { childList: true, subtree: true });
    }

    highlightSuggestion(items, selectedIndex) {
        items.forEach((item, index) => {
            if (index === selectedIndex) {
                item.classList.add('bg-gray-50', 'dark:bg-gray-700');
                item.setAttribute('aria-selected', 'true');
            } else {
                item.classList.remove('bg-gray-50', 'dark:bg-gray-700');
                item.setAttribute('aria-selected', 'false');
            }
        });
    }

    getFileTypeColor(fileType) {
        const colors = {
            'pdf': 'bg-red-100 text-red-600',
            'doc': 'bg-blue-100 text-blue-600',
            'docx': 'bg-blue-100 text-blue-600',
            'xls': 'bg-green-100 text-green-600',
            'xlsx': 'bg-green-100 text-green-600',
            'ppt': 'bg-orange-100 text-orange-600',
            'pptx': 'bg-orange-100 text-orange-600',
            'txt': 'bg-gray-100 text-gray-600',
            'image': 'bg-purple-100 text-purple-600'
        };
        return colors[fileType] || 'bg-gray-100 text-gray-600';
    }

    getFileTypeIcon(fileType) {
        const icons = {
            'pdf': '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z"/></svg>',
            'doc': '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z"/></svg>',
            'image': '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z"/></svg>'
        };
        return icons[fileType] || '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z"/></svg>';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + A to select all
            if ((e.ctrlKey || e.metaKey) && e.key === 'a' && !e.target.matches('input, textarea')) {
                e.preventDefault();
                this.toggleSelectAll(true);
            }
            
            // Escape to clear selection
            if (e.key === 'Escape') {
                this.clearSelection();
            }
            
            // Ctrl/Cmd + F to focus search
            if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
                e.preventDefault();
                document.getElementById('search')?.focus();
            }
        });
    }

    handleKeyboardNavigation(e) {
        const focusableElements = document.querySelectorAll('.document-card, .folder-item');
        const currentIndex = Array.from(focusableElements).indexOf(document.activeElement);
        
        if (currentIndex === -1) return;

        let nextIndex;
        switch (e.key) {
            case 'ArrowRight':
                nextIndex = Math.min(currentIndex + 1, focusableElements.length - 1);
                break;
            case 'ArrowLeft':
                nextIndex = Math.max(currentIndex - 1, 0);
                break;
            case 'ArrowDown':
                const itemsPerRow = this.currentView === 'grid' ? 4 : 1;
                nextIndex = Math.min(currentIndex + itemsPerRow, focusableElements.length - 1);
                break;
            case 'ArrowUp':
                const itemsPerRowUp = this.currentView === 'grid' ? 4 : 1;
                nextIndex = Math.max(currentIndex - itemsPerRowUp, 0);
                break;
            case 'Enter':
            case ' ':
                e.preventDefault();
                focusableElements[currentIndex].click();
                return;
            default:
                return;
        }

        if (nextIndex !== undefined) {
            e.preventDefault();
            focusableElements[nextIndex].focus();
        }
    }

    handleFilterSubmit(e) {
        e.preventDefault();
        this.submitFilters();
    }

    submitFilters() {
        const form = document.getElementById('filter-form');
        if (form) {
            form.submit();
        }
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // Document Actions
    async toggleBookmark(documentId) {
        try {
            const response = await fetch(`/documents/api/v1/bookmark/${documentId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
            });

            const data = await response.json();
            
            if (data.bookmarked) {
                this.showNotification('Document bookmarked', 'success');
            } else {
                this.showNotification('Bookmark removed', 'info');
            }

            // Update bookmark button
            const bookmarkBtn = document.getElementById('bookmark-btn');
            if (bookmarkBtn) {
                const icon = bookmarkBtn.querySelector('svg');
                if (data.bookmarked) {
                    bookmarkBtn.classList.add('bookmarked');
                    bookmarkBtn.innerHTML = bookmarkBtn.innerHTML.replace('Bookmark', 'Bookmarked');
                    icon.setAttribute('fill', 'currentColor');
                } else {
                    bookmarkBtn.classList.remove('bookmarked');
                    bookmarkBtn.innerHTML = bookmarkBtn.innerHTML.replace('Bookmarked', 'Bookmark');
                    icon.setAttribute('fill', 'none');
                }
            }
        } catch (error) {
            console.error('Bookmark error:', error);
            this.showNotification('Failed to update bookmark', 'error');
        }
    }

    async createShareLink(documentId, options = {}) {
        try {
            const response = await fetch(`/documents/api/v1/share/${documentId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(options),
            });

            const data = await response.json();
            
            if (response.ok) {
                this.showShareLinkModal(data.share_url);
            } else {
                this.showNotification(data.error || 'Failed to create share link', 'error');
            }
        } catch (error) {
            console.error('Share link error:', error);
            this.showNotification('Failed to create share link', 'error');
        }
    }

    async moveDocument(documentId, folderId) {
        try {
            const response = await fetch(`/documents/ajax/move/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ document_id: documentId, folder_id: folderId }),
            });

            const data = await response.json();
            
            if (response.ok) {
                this.showNotification(data.message, 'success');
                // Optionally refresh the page or update the UI
                setTimeout(() => window.location.reload(), 1000);
            } else {
                this.showNotification(data.error || 'Failed to move document', 'error');
            }
        } catch (error) {
            console.error('Move document error:', error);
            this.showNotification('Failed to move document', 'error');
        }
    }

    async deleteDocument(documentId) {
        if (!confirm('Are you sure you want to delete this document? This action cannot be undone.')) {
            return;
        }

        try {
            const response = await fetch(`/api/documents/${documentId}/`, {
                method: 'DELETE',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                },
            });

            if (response.ok) {
                this.showNotification('Document deleted successfully', 'success');
                // Remove from UI or redirect
                setTimeout(() => {
                    window.location.href = '/documents/';
                }, 1000);
            } else {
                const data = await response.json();
                this.showNotification(data.error || 'Failed to delete document', 'error');
            }
        } catch (error) {
            console.error('Delete document error:', error);
            this.showNotification('Failed to delete document', 'error');
        }
    }

    // Utility Methods
    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
               document.querySelector('meta[name=csrf-token]')?.getAttribute('content') || '';
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 z-50 p-4 rounded-md shadow-lg max-w-sm ${
            type === 'success' ? 'bg-green-100 text-green-800 border border-green-200' :
            type === 'error' ? 'bg-red-100 text-red-800 border border-red-200' :
            type === 'warning' ? 'bg-yellow-100 text-yellow-800 border border-yellow-200' :
            'bg-blue-100 text-blue-800 border border-blue-200'
        }`;
        
        notification.innerHTML = `
            <div class="flex items-center">
                <div class="flex-1">
                    <p class="text-sm font-medium">${message}</p>
                </div>
                <button type="button" class="ml-3 text-current hover:opacity-75" onclick="this.parentElement.parentElement.remove()">
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                </button>
            </div>
        `;

        document.body.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }

    showShareLinkModal(shareUrl) {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50';
        modal.innerHTML = `
            <div class="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-md bg-white">
                <div class="mt-3">
                    <h3 class="text-lg font-medium text-gray-900 mb-4">Share Link Created</h3>
                    <div class="mb-4">
                        <label class="block text-sm font-medium text-gray-700 mb-2">Share URL:</label>
                        <div class="flex">
                            <input type="text" value="${shareUrl}" class="form-input flex-1" readonly>
                            <button type="button" class="ml-2 btn-secondary btn-sm" onclick="navigator.clipboard.writeText('${shareUrl}'); this.textContent='Copied!'">
                                Copy
                            </button>
                        </div>
                    </div>
                    <div class="flex justify-end">
                        <button type="button" class="btn-secondary" onclick="this.closest('.fixed').remove()">Close</button>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        // Close on outside click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.remove();
            }
        });
    }
}

// Global Functions (for inline event handlers)
let documentManager;
let currentDocumentId = null;

function toggleView(view) {
    documentManager.toggleView(view);
}

function toggleSelectAll() {
    const selectAllCheckbox = document.getElementById('select-all');
    const selectAllListCheckbox = document.getElementById('select-all-list');
    
    // Check which checkbox triggered the event
    let checked = false;
    if (selectAllCheckbox && selectAllCheckbox.checked !== undefined) {
        checked = selectAllCheckbox.checked;
    } else if (selectAllListCheckbox && selectAllListCheckbox.checked !== undefined) {
        checked = selectAllListCheckbox.checked;
    }
    
    documentManager.toggleSelectAll(checked);
}

function updateSelection() {
    documentManager.updateSelection();
}

function clearSelection() {
    documentManager.clearSelection();
}

function showBulkActionsModal() {
    // Implementation for bulk actions modal
    console.log('Show bulk actions modal');
}

function navigateToFolder(folderId) {
    const url = new URL(window.location);
    url.searchParams.set('folder', folderId);
    window.location.href = url.toString();
}

function handleDocumentClick(event, documentId) {
    // Handle document card click
    if (event.ctrlKey || event.metaKey) {
        // Multi-select with Ctrl/Cmd
        event.preventDefault();
        const checkbox = document.querySelector(`[data-document-id="${documentId}"]`);
        if (checkbox) {
            checkbox.checked = !checkbox.checked;
            updateSelection();
        }
    } else if (event.shiftKey) {
        // Range select with Shift
        event.preventDefault();
        handleRangeSelection(documentId);
    } else {
        // Navigate to document (unless clicking on interactive elements)
        const target = event.target;
        if (!target.closest('a, button, input, .more-actions-btn')) {
            // Add loading state to the card
            const card = event.currentTarget;
            card.classList.add('loading');
            
            // Navigate to document
            window.location.href = `/documents/${documentId}/`;
        }
    }
}

function handleRangeSelection(documentId) {
    const allCards = document.querySelectorAll('.document-card');
    const allIds = Array.from(allCards).map(card => card.dataset.documentId);
    
    // Find the last selected document
    const selectedIds = Array.from(documentManager.selectedDocuments);
    if (selectedIds.length === 0) {
        // No previous selection, just select this one
        const checkbox = document.querySelector(`[data-document-id="${documentId}"]`);
        if (checkbox) {
            checkbox.checked = true;
            documentManager.updateSelection();
        }
        return;
    }
    
    const lastSelectedId = selectedIds[selectedIds.length - 1];
    const startIndex = allIds.indexOf(lastSelectedId);
    const endIndex = allIds.indexOf(documentId.toString());
    
    if (startIndex !== -1 && endIndex !== -1) {
        const rangeStart = Math.min(startIndex, endIndex);
        const rangeEnd = Math.max(startIndex, endIndex);
        
        // Select all documents in range
        for (let i = rangeStart; i <= rangeEnd; i++) {
            const checkbox = document.querySelector(`[data-document-id="${allIds[i]}"]`);
            if (checkbox) {
                checkbox.checked = true;
            }
        }
        
        documentManager.updateSelection();
    }
}

// Add keyboard navigation for document grid
function setupDocumentGridNavigation() {
    const grid = document.getElementById('documents-grid');
    if (!grid) return;
    
    let focusedIndex = -1;
    const cards = () => Array.from(grid.querySelectorAll('.document-card'));
    
    const updateFocus = (newIndex) => {
        const allCards = cards();
        if (newIndex < 0 || newIndex >= allCards.length) return;
        
        // Remove focus from previous card
        if (focusedIndex >= 0 && allCards[focusedIndex]) {
            allCards[focusedIndex].classList.remove('ring-2', 'ring-blue-500');
        }
        
        // Add focus to new card
        focusedIndex = newIndex;
        const newCard = allCards[focusedIndex];
        if (newCard) {
            newCard.classList.add('ring-2', 'ring-blue-500');
            // Ensure the card is visible in the viewport
            newCard.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
        }
    };
    
    const getColumnsCount = () => {
        // Calculate columns based on the actual grid layout
        if (window.innerWidth >= 1536) return 6; // 2xl
        if (window.innerWidth >= 1280) return 5; // xl
        if (window.innerWidth >= 1024) return 4; // lg
        if (window.innerWidth >= 768) return 3; // md
        if (window.innerWidth >= 640) return 2; // sm
        return 1; // default
    };
    
    // Handle keyboard events for grid navigation
    document.addEventListener('keydown', (e) => {
        // Only handle events when the grid or a card has focus
        if (!document.activeElement.closest('#documents-grid')) return;
        
        const allCards = cards();
        if (allCards.length === 0) return;
        
        const columns = getColumnsCount();
        
        // Initialize focus if needed
        if (focusedIndex === -1) {
            focusedIndex = 0;
            updateFocus(0);
            return;
        }
        
        let newIndex = focusedIndex;
        
        switch (e.key) {
            case 'ArrowRight':
                e.preventDefault();
                newIndex = Math.min(focusedIndex + 1, allCards.length - 1);
                break;
            case 'ArrowLeft':
                e.preventDefault();
                newIndex = Math.max(focusedIndex - 1, 0);
                break;
            case 'ArrowDown':
                e.preventDefault();
                newIndex = Math.min(focusedIndex + columns, allCards.length - 1);
                break;
            case 'ArrowUp':
                e.preventDefault();
                newIndex = Math.max(focusedIndex - columns, 0);
                break;
            case 'Enter':
            case ' ':
                e.preventDefault();
                if (focusedIndex >= 0 && allCards[focusedIndex]) {
                    // Simulate click on the focused card
                    allCards[focusedIndex].click();
                }
                break;
            case 'Home':
                e.preventDefault();
                newIndex = 0;
                break;
            case 'End':
                e.preventDefault();
                newIndex = allCards.length - 1;
                break;
        }
        
        if (newIndex !== focusedIndex) {
            updateFocus(newIndex);
        }
    });
    
    // Remove focus styling when grid loses focus
    grid.addEventListener('focusout', (e) => {
        // Check if the focus is moving outside the grid
        if (!grid.contains(e.relatedTarget)) {
            const allCards = cards();
            if (focusedIndex >= 0 && focusedIndex < allCards.length) {
                allCards[focusedIndex].classList.remove('ring-2', 'ring-blue-500');
            }
            focusedIndex = -1;
        }
    });
}

function showDocumentActions(documentId, event) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    
    currentDocumentId = documentId;
    const menu = document.getElementById('document-actions-menu');
    
    if (!menu) {
        console.error('Document actions menu not found');
        return;
    }
    
    // Hide any existing menus first
    document.querySelectorAll('.document-actions-menu').forEach(m => m.classList.add('hidden'));
    
    // Reset menu position styles
    menu.style.position = 'fixed';
    menu.style.left = '';
    menu.style.top = '';
    menu.style.right = '';
    menu.style.bottom = '';
    menu.style.transform = '';
    
    // Position menu near the clicked element or at cursor position
    let x, y;
    
    if (event) {
        // Use click position
        x = event.clientX;
        y = event.clientY;
        
        // Adjust position if menu would go off screen
        const menuWidth = menu.offsetWidth || 200;
        const menuHeight = menu.offsetHeight || 350;
        
        if (x + menuWidth > window.innerWidth) {
            x = Math.max(10, window.innerWidth - menuWidth - 10);
        }
        
        if (y + menuHeight > window.innerHeight) {
            y = Math.max(10, y - menuHeight - 10);
        }
    } else {
        // Center the menu if no event
        x = (window.innerWidth - menu.offsetWidth) / 2;
        y = (window.innerHeight - menu.offsetHeight) / 2;
    }
    
    // Set menu position
    menu.style.left = x + 'px';
    menu.style.top = y + 'px';
    
    // Show menu with animation
    menu.classList.remove('hidden');
    
    // Focus the menu for accessibility
    setTimeout(() => {
        menu.focus();
    }, 10);
    
    // Close menu when clicking outside or pressing escape
    const closeMenu = (e) => {
        // Don't close if clicking inside the menu
        if (e.type === 'click' && (menu.contains(e.target) || e.target.closest('[onclick*="showDocumentActions"]'))) {
            return;
        }
        
        // Don't close for other key presses except Escape
        if (e.type === 'keydown' && e.key !== 'Escape') {
            return;
        }
        
        menu.classList.add('hidden');
        document.removeEventListener('click', closeMenu);
        document.removeEventListener('keydown', closeMenu);
    };
    
    // Add event listeners with slight delay to prevent immediate closing
    setTimeout(() => {
        document.addEventListener('click', closeMenu);
        document.addEventListener('keydown', closeMenu);
    }, 10);
}

function toggleAdvancedFilters() {
    const advancedFilters = document.getElementById('advanced-filters');
    const toggleText = document.getElementById('advanced-toggle-text');
    const toggleIcon = document.getElementById('advanced-toggle-icon');
    
    if (advancedFilters.classList.contains('hidden')) {
        advancedFilters.classList.remove('hidden');
        toggleText.textContent = 'Hide Advanced Filters';
        toggleIcon.style.transform = 'rotate(180deg)';
    } else {
        advancedFilters.classList.add('hidden');
        toggleText.textContent = 'Show Advanced Filters';
        toggleIcon.style.transform = 'rotate(0deg)';
    }
}

function toggleBookmark(documentId) {
    documentManager.toggleBookmark(documentId);
}

function showShareModal(documentId) {
    documentManager.createShareLink(documentId);
}

function trackDownload(documentId) {
    // Track download analytics
    fetch(`/documents/api/v1/track-download/${documentId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': documentManager.getCSRFToken(),
        },
    }).catch(error => console.error('Download tracking error:', error));
}

// Add the delete document function for grid cards
function deleteDocumentCard(documentId, event) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    
    // Get document title for confirmation
    const documentCard = document.querySelector(`[data-document-id="${documentId}"]`).closest('.document-card');
    let documentTitle = 'this document';
    
    if (documentCard) {
        const documentTitleElement = documentCard.querySelector('h3 a') || documentCard.querySelector('h3');
        if (documentTitleElement) {
            documentTitle = documentTitleElement.textContent.trim() || 'this document';
        }
    }
    
    // Show custom delete confirmation dialog
    showDeleteConfirmationDialog(documentId, documentTitle);
}

// Show custom delete confirmation dialog
function showDeleteConfirmationDialog(documentId, documentTitle) {
    const modal = document.getElementById('delete-confirmation-modal');
    const documentTitleElement = document.getElementById('document-title-to-delete');
    const confirmBtn = document.getElementById('confirm-delete-btn');
    const cancelBtn = document.getElementById('cancel-delete-btn');
    
    if (!modal || !documentTitleElement || !confirmBtn || !cancelBtn) {
        // Fallback to browser confirm if modal elements are not found
        if (confirm(`Are you sure you want to delete "${documentTitle}"? This action cannot be undone.`)) {
            performDelete(documentId);
        }
        return;
    }
    
    // Set document title in modal
    documentTitleElement.textContent = documentTitle;
    
    // Show modal
    modal.classList.remove('hidden');
    
    // Set up event listeners
    const confirmDelete = () => {
        modal.classList.add('hidden');
        performDelete(documentId);
        cleanupEventListeners();
    };
    
    const cancelDelete = () => {
        modal.classList.add('hidden');
        cleanupEventListeners();
    };
    
    const cleanupEventListeners = () => {
        confirmBtn.removeEventListener('click', confirmDelete);
        cancelBtn.removeEventListener('click', cancelDelete);
        document.removeEventListener('keydown', handleEscKey);
    };
    
    const handleEscKey = (e) => {
        if (e.key === 'Escape') {
            cancelDelete();
        }
    };
    
    // Add event listeners
    confirmBtn.addEventListener('click', confirmDelete);
    cancelBtn.addEventListener('click', cancelDelete);
    document.addEventListener('keydown', handleEscKey);
    
    // Close modal when clicking outside
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            cancelDelete();
        }
    }, { once: true });
}

// Perform the actual delete operation
function performDelete(documentId) {
    fetch(`/documents/ajax/delete/${documentId}/`, {
        method: 'DELETE',
        headers: {
            'X-CSRFToken': documentManager.getCSRFToken(),
        },
    })
    .then(response => {
        if (response.ok) {
            documentManager.showNotification('Document deleted successfully', 'success');
            // Remove the document card from the UI with animation
            const documentCard = document.querySelector(`[data-document-id="${documentId}"]`).closest('.document-card');
            if (documentCard) {
                documentCard.style.transition = 'all 0.3s ease';
                documentCard.style.transform = 'scale(0)';
                documentCard.style.opacity = '0';
                setTimeout(() => {
                    documentCard.remove();
                    // Update document count if displayed
                    const countElements = document.querySelectorAll('[data-document-count]');
                    countElements.forEach(el => {
                        const currentCount = parseInt(el.textContent) || 0;
                        el.textContent = Math.max(0, currentCount - 1);
                    });
                    
                    // Update stats if displayed
                    const totalDocumentsElement = document.querySelector('#total-documents-count');
                    if (totalDocumentsElement) {
                        const currentCount = parseInt(totalDocumentsElement.textContent) || 0;
                        totalDocumentsElement.textContent = Math.max(0, currentCount - 1);
                    }
                    
                    // Update filtered results count
                    const filteredCountElement = document.querySelector('.filtered-results-count');
                    if (filteredCountElement) {
                        const currentCount = parseInt(filteredCountElement.textContent) || 0;
                        filteredCountElement.textContent = Math.max(0, currentCount - 1);
                    }
                }, 300);
            }
        } else {
            return response.json().then(data => {
                throw new Error(data.error || 'Failed to delete document');
            });
        }
    })
    .catch(error => {
        console.error('Delete document error:', error);
        documentManager.showNotification(error.message || 'Failed to delete document', 'error');
    });
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    documentManager = new DocumentManager();
    setupDocumentGridNavigation();
    
    // Add loading states for better UX
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = `
                    <svg class="animate-spin -ml-1 mr-3 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Loading...
                `;
            }
        });
    });
});