// Document List JavaScript
let currentView = 'grid';
let selectedDocuments = new Set();
let draggedDocument = null;

document.addEventListener('DOMContentLoaded', function() {
    initializeDocumentList();
});

function initializeDocumentList() {
    // Load saved view preference
    const savedView = localStorage.getItem('documentView') || 'grid';
    toggleView(savedView);
    
    // Initialize category form
    const categoryForm = document.getElementById('category-form');
    if (categoryForm) {
        categoryForm.addEventListener('submit', handleCategorySubmit);
    }
    
    // Initialize selection mode
    updateSelectionMode();
}

// View toggle functionality
function toggleView(view) {
    const gridView = document.getElementById('grid-view');
    const listView = document.getElementById('list-view');
    const gridBtn = document.getElementById('grid-view-btn');
    const listBtn = document.getElementById('list-view-btn');
    
    if (view === 'grid') {
        gridView.classList.remove('hidden');
        listView.classList.add('hidden');
        gridBtn.classList.add('bg-gray-100');
        listBtn.classList.remove('bg-gray-100');
        currentView = 'grid';
    } else {
        gridView.classList.add('hidden');
        listView.classList.remove('hidden');
        listBtn.classList.add('bg-gray-100');
        gridBtn.classList.remove('bg-gray-100');
        currentView = 'list';
    }
    
    // Save preference
    localStorage.setItem('documentView', view);
    
    // Update selection display
    updateSelectionMode();
}

// Document selection functionality
function handleDocumentClick(event, documentId) {
    if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
        toggleDocumentSelection(documentId);
    } else if (selectedDocuments.size > 0) {
        // If we have selections, clear them unless clicking on a selected item
        if (!selectedDocuments.has(documentId)) {
            clearSelection();
        }
    }
}

function toggleDocumentSelection(documentId) {
    const checkbox = document.querySelector(`input[data-document-id="${documentId}"]`);
    if (checkbox) {
        checkbox.checked = !checkbox.checked;
        updateSelection();
    }
}

function updateSelection() {
    selectedDocuments.clear();
    
    // Collect all checked documents
    document.querySelectorAll('.document-checkbox:checked').forEach(checkbox => {
        selectedDocuments.add(parseInt(checkbox.dataset.documentId));
    });
    
    // Update UI
    updateSelectionMode();
    updateBulkActions();
}

function updateSelectionMode() {
    const hasSelections = selectedDocuments.size > 0;
    
    // Show/hide checkboxes in grid view
    if (currentView === 'grid') {
        document.querySelectorAll('[id^="checkbox-"]').forEach(checkbox => {
            if (hasSelections) {
                checkbox.classList.remove('hidden');
            } else {
                checkbox.classList.add('hidden');
            }
        });
    }
    
    // Update document cards appearance
    document.querySelectorAll('.document-card').forEach(card => {
        const documentId = parseInt(card.dataset.documentId);
        if (selectedDocuments.has(documentId)) {
            card.classList.add('ring-2', 'ring-primary-500', 'bg-primary-50');
        } else {
            card.classList.remove('ring-2', 'ring-primary-500', 'bg-primary-50');
        }
    });
}

function updateBulkActions() {
    const bulkActions = document.getElementById('bulk-actions');
    const selectedCount = document.getElementById('selected-count');
    
    if (selectedDocuments.size > 0) {
        bulkActions.classList.remove('hidden');
        selectedCount.textContent = `${selectedDocuments.size} selected`;
    } else {
        bulkActions.classList.add('hidden');
    }
}

function toggleSelectAll() {
    const selectAllCheckbox = document.getElementById('select-all');
    const documentCheckboxes = document.querySelectorAll('.document-checkbox');
    
    documentCheckboxes.forEach(checkbox => {
        checkbox.checked = selectAllCheckbox.checked;
    });
    
    updateSelection();
}

function clearSelection() {
    selectedDocuments.clear();
    
    // Uncheck all checkboxes
    document.querySelectorAll('.document-checkbox').forEach(checkbox => {
        checkbox.checked = false;
    });
    
    const selectAllCheckbox = document.getElementById('select-all');
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = false;
    }
    
    updateSelectionMode();
    updateBulkActions();
}

// Bulk actions
function showBulkActionsModal() {
    if (selectedDocuments.size === 0) {
        showAlert('Please select documents first.', 'warning');
        return;
    }
    
    const modal = document.getElementById('bulk-actions-modal');
    modal.classList.remove('hidden');
}

function closeBulkActionsModal() {
    const modal = document.getElementById('bulk-actions-modal');
    modal.classList.add('hidden');
}

async function bulkMoveToCategory() {
    const categoryId = prompt('Enter category ID to move documents to:');
    if (!categoryId) return;
    
    await performBulkAction('move_category', { category_id: parseInt(categoryId) });
}

async function bulkAddTags() {
    const tags = prompt('Enter tags to add (comma-separated):');
    if (!tags) return;
    
    const tagList = tags.split(',').map(tag => tag.trim()).filter(tag => tag);
    await performBulkAction('add_tags', { tags: tagList });
}

async function bulkDelete() {
    if (!confirm(`Are you sure you want to delete ${selectedDocuments.size} documents? This action cannot be undone.`)) {
        return;
    }
    
    await performBulkAction('delete');
}

async function performBulkAction(operation, data = {}) {
    try {
        EDMS.showLoading('Processing...');
        
        const requestData = {
            document_ids: Array.from(selectedDocuments),
            operation: operation,
            ...data
        };
        
        const response = await fetch('/documents/api/v1/documents/bulk_operations/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(requestData)
        });
        
        if (response.ok) {
            const result = await response.json();
            showAlert(result.message, 'success');
            
            // Reload page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Bulk operation failed');
        }
        
    } catch (error) {
        console.error('Bulk operation error:', error);
        showAlert(error.message || 'An error occurred during the bulk operation.', 'error');
    } finally {
        EDMS.hideLoading();
        closeBulkActionsModal();
    }
}

// Drag and drop functionality
function handleDragStart(event) {
    const documentId = event.target.closest('[data-document-id]').dataset.documentId;
    draggedDocument = parseInt(documentId);
    
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', documentId);
    
    // Add visual feedback
    event.target.style.opacity = '0.5';
}

function handleDragOver(event) {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
}

function handleGridDrop(event) {
    event.preventDefault();
    
    // Reset opacity
    document.querySelectorAll('.document-card').forEach(card => {
        card.style.opacity = '1';
    });
    
    // For now, just show a message
    showAlert('Drag and drop to organize documents (feature coming soon)', 'info');
}

async function handleCategoryDrop(event, categoryId) {
    event.preventDefault();
    event.stopPropagation();
    
    if (!draggedDocument) return;
    
    try {
        EDMS.showLoading('Moving document...');
        
        const response = await fetch(`/documents/api/v1/documents/${draggedDocument}/`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ category: categoryId })
        });
        
        if (response.ok) {
            showAlert('Document moved successfully!', 'success');
            
            // Reload page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to move document');
        }
        
    } catch (error) {
        console.error('Move error:', error);
        showAlert(error.message || 'An error occurred while moving the document.', 'error');
    } finally {
        EDMS.hideLoading();
        draggedDocument = null;
        
        // Reset opacity
        document.querySelectorAll('.document-card, .document-row').forEach(element => {
            element.style.opacity = '1';
        });
    }
}

// Category management
function toggleCategorySidebar() {
    const sidebar = document.getElementById('category-sidebar');
    const isHidden = sidebar.classList.contains('hidden');
    
    if (isHidden) {
        sidebar.classList.remove('hidden');
        setTimeout(() => {
            sidebar.classList.remove('translate-x-full');
        }, 10);
    } else {
        sidebar.classList.add('translate-x-full');
        setTimeout(() => {
            sidebar.classList.add('hidden');
        }, 300);
    }
}

function closeCategorySidebar() {
    const sidebar = document.getElementById('category-sidebar');
    sidebar.classList.add('translate-x-full');
    setTimeout(() => {
        sidebar.classList.add('hidden');
    }, 300);
}

function showAddCategoryForm() {
    const form = document.getElementById('add-category-form');
    form.classList.remove('hidden');
}

function hideAddCategoryForm() {
    const form = document.getElementById('add-category-form');
    form.classList.add('hidden');
    
    // Reset form
    document.getElementById('category-form').reset();
}

async function handleCategorySubmit(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const data = {
        name: formData.get('name'),
        description: formData.get('description'),
        parent: formData.get('parent') || null
    };
    
    try {
        EDMS.showLoading('Creating category...');
        
        const response = await fetch('/documents/api/v1/categories/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            const result = await response.json();
            showAlert('Category created successfully!', 'success');
            
            // Reload page to show new category
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to create category');
        }
        
    } catch (error) {
        console.error('Category creation error:', error);
        showAlert(error.message || 'An error occurred while creating the category.', 'error');
    } finally {
        EDMS.hideLoading();
        hideAddCategoryForm();
    }
}

// Utility functions
function getCsrfToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]').value;
}

// Live Search Toggle
function toggleLiveSearch() {
    const regularSearch = document.getElementById('search');
    const liveSearch = document.getElementById('live-search-input');
    const toggleButton = document.getElementById('toggle-live-search');
    
    if (liveSearch.classList.contains('hidden')) {
        // Enable live search
        regularSearch.classList.add('hidden');
        liveSearch.classList.remove('hidden');
        liveSearch.focus();
        toggleButton.textContent = 'Disable Live Search';
    } else {
        // Disable live search
        regularSearch.classList.remove('hidden');
        liveSearch.classList.add('hidden');
        toggleButton.textContent = 'Enable Live Search';
        
        // Hide search results
        const resultsContainer = document.getElementById('live-search-results');
        if (resultsContainer) {
            resultsContainer.style.display = 'none';
        }
    }
}

function showAlert(message, type = 'info') {
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} animate-fade-in fixed top-4 right-4 z-50 max-w-sm`;
    alertDiv.innerHTML = `
        <div class="flex items-center justify-between p-4 rounded-lg shadow-lg ${getAlertClasses(type)}">
            <span class="text-sm font-medium">${message}</span>
            <button type="button" onclick="this.parentElement.parentElement.remove()" class="ml-4">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
                </svg>
            </button>
        </div>
    `;
    
    // Insert into body
    document.body.appendChild(alertDiv);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

function getAlertClasses(type) {
    const classes = {
        success: 'bg-green-100 text-green-800 border border-green-200',
        error: 'bg-red-100 text-red-800 border border-red-200',
        warning: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
        info: 'bg-blue-100 text-blue-800 border border-blue-200'
    };
    return classes[type] || classes.info;
}