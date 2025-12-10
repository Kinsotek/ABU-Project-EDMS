/**
 * AJAX Operations for Real-time Document Management
 * Handles asynchronous file upload, document operations, live search, and permission management
 */

class AjaxOperations {
    constructor() {
        this.uploadQueue = new Map();
        this.searchTimeout = null;
        this.notificationContainer = null;
        this.init();
    }
    
    init() {
        this.createNotificationContainer();
        this.bindEvents();
        this.initializeLiveSearch();
    }
    
    createNotificationContainer() {
        // Create notification container if it doesn't exist
        this.notificationContainer = document.getElementById('notification-container');
        if (!this.notificationContainer) {
            this.notificationContainer = document.createElement('div');
            this.notificationContainer.id = 'notification-container';
            this.notificationContainer.className = 'fixed top-4 right-4 z-50 space-y-2';
            document.body.appendChild(this.notificationContainer);
        }
    }
    
    bindEvents() {
        // Bind AJAX upload events
        document.addEventListener('dragover', (e) => this.handleDragOver(e));
        document.addEventListener('drop', (e) => this.handleDrop(e));
        
        // Bind live search events
        const searchInputs = document.querySelectorAll('[data-live-search]');
        searchInputs.forEach(input => {
            input.addEventListener('input', (e) => this.handleLiveSearch(e));
        });
        
        // Bind permission management events
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-ajax-permission]')) {
                this.handlePermissionUpdate(e);
            }
        });
    }
    
    initializeLiveSearch() {
        const searchInput = document.getElementById('live-search-input');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => this.handleLiveSearch(e));
            searchInput.addEventListener('focus', () => this.showSearchResults());
            searchInput.addEventListener('blur', () => {
                // Delay hiding to allow clicking on results
                setTimeout(() => this.hideSearchResults(), 150);
            });
        }
    }
    
    // Asynchronous File Upload with Progress Tracking
    async uploadFileWithProgress(file, metadata = {}) {
        const uploadId = this.generateUploadId();
        const formData = new FormData();
        
        formData.append('file', file);
        Object.entries(metadata).forEach(([key, value]) => {
            formData.append(key, value);
        });
        
        try {
            // Create progress notification
            const progressNotification = this.createProgressNotification(uploadId, file.name);
            
            // Start upload
            const xhr = new XMLHttpRequest();
            
            // Track upload progress
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const percentComplete = (e.loaded / e.total) * 100;
                    this.updateProgressNotification(uploadId, percentComplete);
                }
            });
            
            // Handle upload completion
            xhr.addEventListener('load', () => {
                if (xhr.status === 200 || xhr.status === 201) {
                    const response = JSON.parse(xhr.responseText);
                    this.completeProgressNotification(uploadId, 'success', 'Upload completed successfully!');
                    this.onUploadSuccess(response);
                } else {
                    const error = JSON.parse(xhr.responseText);
                    this.completeProgressNotification(uploadId, 'error', error.error || 'Upload failed');
                }
            });
            
            // Handle upload error
            xhr.addEventListener('error', () => {
                this.completeProgressNotification(uploadId, 'error', 'Upload failed due to network error');
            });
            
            // Send request
            xhr.open('POST', '/documents/ajax/upload/');
            xhr.setRequestHeader('X-CSRFToken', this.getCSRFToken());
            xhr.send(formData);
            
            return uploadId;
            
        } catch (error) {
            console.error('Upload error:', error);
            this.showNotification('Upload failed: ' + error.message, 'error');
            return null;
        }
    }
    
    // Real-time Document Operations
    async moveDocument(documentId, categoryId) {
        try {
            this.showNotification('Moving document...', 'info');
            
            const response = await fetch('/documents/ajax/move/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({
                    document_id: documentId,
                    category_id: categoryId
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification(result.message, 'success');
                this.onDocumentMoved(result.document);
                return result;
            } else {
                throw new Error(result.error);
            }
            
        } catch (error) {
            console.error('Move error:', error);
            this.showNotification('Failed to move document: ' + error.message, 'error');
            return null;
        }
    }
    
    async copyDocument(documentId, newTitle = null) {
        try {
            this.showNotification('Copying document...', 'info');
            
            const response = await fetch('/documents/ajax/copy/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({
                    document_id: documentId,
                    title: newTitle
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification(result.message, 'success');
                this.onDocumentCopied(result.document);
                return result;
            } else {
                throw new Error(result.error);
            }
            
        } catch (error) {
            console.error('Copy error:', error);
            this.showNotification('Failed to copy document: ' + error.message, 'error');
            return null;
        }
    }
    
    async deleteDocument(documentId) {
        try {
            this.showNotification('Deleting document...', 'info');
            
            const response = await fetch(`/documents/ajax/delete/${documentId}/`, {
                method: 'DELETE',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification(result.message, 'success');
                this.onDocumentDeleted(documentId);
                return result;
            } else {
                throw new Error(result.error);
            }
            
        } catch (error) {
            console.error('Delete error:', error);
            this.showNotification('Failed to delete document: ' + error.message, 'error');
            return null;
        }
    }
    
    // Live Search with Instant Results
    async handleLiveSearch(event) {
        const query = event.target.value.trim();
        
        // Clear previous timeout
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }
        
        // Hide results if query is too short
        if (query.length < 2) {
            this.hideSearchResults();
            return;
        }
        
        // Debounce search
        this.searchTimeout = setTimeout(async () => {
            try {
                const response = await fetch(`/documents/ajax/live-search/?q=${encodeURIComponent(query)}&limit=10`);
                const result = await response.json();
                
                if (result.success) {
                    this.displaySearchResults(result.results, query);
                } else {
                    this.hideSearchResults();
                }
                
            } catch (error) {
                console.error('Live search error:', error);
                this.hideSearchResults();
            }
        }, 300);
    }
    
    displaySearchResults(results, query) {
        let resultsContainer = document.getElementById('live-search-results');
        
        if (!resultsContainer) {
            resultsContainer = document.createElement('div');
            resultsContainer.id = 'live-search-results';
            resultsContainer.className = 'absolute z-10 w-full bg-white border border-gray-200 rounded-lg shadow-lg mt-1 max-h-60 overflow-y-auto';
            
            const searchInput = document.getElementById('live-search-input');
            if (searchInput) {
                searchInput.parentNode.appendChild(resultsContainer);
            }
        }
        
        if (results.length === 0) {
            resultsContainer.innerHTML = `
                <div class="p-4 text-center text-gray-500">
                    No documents found for "${query}"
                </div>
            `;
        } else {
            resultsContainer.innerHTML = results.map(doc => `
                <div class="p-3 hover:bg-gray-50 cursor-pointer border-b border-gray-100 last:border-b-0" 
                     onclick="window.location.href='${doc.url}'">
                    <div class="flex items-center justify-between">
                        <div class="flex-1">
                            <h4 class="text-sm font-medium text-gray-900">${this.highlightText(doc.title, query)}</h4>
                            ${doc.description ? `<p class="text-xs text-gray-600 mt-1">${this.highlightText(doc.description, query)}</p>` : ''}
                            <div class="flex items-center space-x-2 mt-1">
                                ${doc.category ? `<span class="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">${doc.category}</span>` : ''}
                                <span class="text-xs text-gray-500">${doc.file_type.toUpperCase()}</span>
                                <span class="text-xs text-gray-500">${doc.file_size}</span>
                            </div>
                        </div>
                    </div>
                </div>
            `).join('');
        }
        
        resultsContainer.style.display = 'block';
    }
    
    hideSearchResults() {
        const resultsContainer = document.getElementById('live-search-results');
        if (resultsContainer) {
            resultsContainer.style.display = 'none';
        }
    }
    
    showSearchResults() {
        const resultsContainer = document.getElementById('live-search-results');
        if (resultsContainer && resultsContainer.innerHTML.trim()) {
            resultsContainer.style.display = 'block';
        }
    }
    
    highlightText(text, query) {
        if (!query) return text;
        const regex = new RegExp(`(${query})`, 'gi');
        return text.replace(regex, '<mark class="bg-yellow-200">$1</mark>');
    }
    
    // Dynamic Permission Management
    async updatePermission(documentId, userId, permissionType, action) {
        try {
            this.showNotification(`${action === 'grant' ? 'Granting' : 'Revoking'} permission...`, 'info');
            
            const response = await fetch('/documents/ajax/permissions/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({
                    document_id: documentId,
                    user_id: userId,
                    permission_type: permissionType,
                    action: action
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification(result.message, 'success');
                this.onPermissionUpdated(result.permission);
                return result;
            } else {
                throw new Error(result.error);
            }
            
        } catch (error) {
            console.error('Permission update error:', error);
            this.showNotification('Failed to update permission: ' + error.message, 'error');
            return null;
        }
    }
    
    handlePermissionUpdate(event) {
        event.preventDefault();
        
        const button = event.target;
        const documentId = button.dataset.documentId;
        const userId = button.dataset.userId;
        const permissionType = button.dataset.permissionType;
        const action = button.dataset.action;
        
        if (documentId && userId && permissionType && action) {
            this.updatePermission(documentId, userId, permissionType, action);
        }
    }
    
    // Drag and Drop Operations
    handleDragOver(event) {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'copy';
    }
    
    handleDrop(event) {
        event.preventDefault();
        
        const files = event.dataTransfer.files;
        if (files.length > 0) {
            // Check if we're dropping on a category or upload area
            const dropTarget = event.target.closest('[data-drop-category]');
            if (dropTarget) {
                const categoryId = dropTarget.dataset.dropCategory;
                this.handleFilesUpload(files, { category: categoryId });
            } else {
                this.handleFilesUpload(files);
            }
        }
    }
    
    async handleFilesUpload(files, metadata = {}) {
        for (const file of files) {
            await this.uploadFileWithProgress(file, metadata);
        }
    }
    
    // Progress Notification System
    createProgressNotification(uploadId, fileName) {
        const notification = document.createElement('div');
        notification.id = `upload-${uploadId}`;
        notification.className = 'bg-white border border-gray-200 rounded-lg shadow-lg p-4 max-w-sm';
        notification.innerHTML = `
            <div class="flex items-center justify-between mb-2">
                <h4 class="text-sm font-medium text-gray-900">Uploading</h4>
                <button onclick="ajaxOps.cancelUpload('${uploadId}')" class="text-gray-400 hover:text-gray-600">
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                </button>
            </div>
            <p class="text-sm text-gray-600 mb-2">${fileName}</p>
            <div class="w-full bg-gray-200 rounded-full h-2">
                <div class="bg-blue-600 h-2 rounded-full transition-all duration-300" style="width: 0%"></div>
            </div>
            <p class="text-xs text-gray-500 mt-1">0%</p>
        `;
        
        this.notificationContainer.appendChild(notification);
        return notification;
    }
    
    updateProgressNotification(uploadId, progress) {
        const notification = document.getElementById(`upload-${uploadId}`);
        if (notification) {
            const progressBar = notification.querySelector('.bg-blue-600');
            const progressText = notification.querySelector('.text-xs');
            
            if (progressBar && progressText) {
                progressBar.style.width = `${progress}%`;
                progressText.textContent = `${Math.round(progress)}%`;
            }
        }
    }
    
    completeProgressNotification(uploadId, status, message) {
        const notification = document.getElementById(`upload-${uploadId}`);
        if (notification) {
            const statusColors = {
                success: 'bg-green-600',
                error: 'bg-red-600',
                warning: 'bg-yellow-600'
            };
            
            const progressBar = notification.querySelector('.bg-blue-600');
            if (progressBar) {
                progressBar.className = `h-2 rounded-full transition-all duration-300 ${statusColors[status] || 'bg-gray-600'}`;
                progressBar.style.width = '100%';
            }
            
            const progressText = notification.querySelector('.text-xs');
            if (progressText) {
                progressText.textContent = message;
            }
            
            // Auto-remove after 3 seconds
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.remove();
                }
            }, 3000);
        }
    }
    
    // General Notification System
    showNotification(message, type = 'info', duration = 5000) {
        const notification = document.createElement('div');
        notification.className = `notification-toast animate-slide-in-right ${this.getNotificationClasses(type)}`;
        notification.innerHTML = `
            <div class="flex items-center justify-between p-4 rounded-lg shadow-lg">
                <div class="flex items-center">
                    ${this.getNotificationIcon(type)}
                    <span class="ml-3 text-sm font-medium">${message}</span>
                </div>
                <button onclick="this.parentElement.parentElement.remove()" class="ml-4 text-current opacity-70 hover:opacity-100">
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                </button>
            </div>
        `;
        
        this.notificationContainer.appendChild(notification);
        
        // Auto-remove
        if (duration > 0) {
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.classList.add('animate-slide-out-right');
                    setTimeout(() => notification.remove(), 300);
                }
            }, duration);
        }
        
        return notification;
    }
    
    getNotificationClasses(type) {
        const classes = {
            success: 'bg-green-100 text-green-800 border border-green-200',
            error: 'bg-red-100 text-red-800 border border-red-200',
            warning: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
            info: 'bg-blue-100 text-blue-800 border border-blue-200'
        };
        return classes[type] || classes.info;
    }
    
    getNotificationIcon(type) {
        const icons = {
            success: '<svg class="w-5 h-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>',
            error: '<svg class="w-5 h-5 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>',
            warning: '<svg class="w-5 h-5 text-yellow-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"></path></svg>',
            info: '<svg class="w-5 h-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>'
        };
        return icons[type] || icons.info;
    }
    
    // Event Callbacks
    onUploadSuccess(response) {
        // Trigger custom event for upload success
        document.dispatchEvent(new CustomEvent('documentUploaded', { detail: response }));
        
        // Refresh document list if on documents page
        if (window.location.pathname.includes('/documents/')) {
            setTimeout(() => window.location.reload(), 2000);
        }
    }
    
    onDocumentMoved(document) {
        // Trigger custom event for document move
        document.dispatchEvent(new CustomEvent('documentMoved', { detail: document }));
        
        // Update UI elements
        const documentCard = document.querySelector(`[data-document-id="${document.id}"]`);
        if (documentCard) {
            const categoryElement = documentCard.querySelector('.document-category');
            if (categoryElement) {
                categoryElement.textContent = document.category;
            }
        }
    }
    
    onDocumentCopied(document) {
        // Trigger custom event for document copy
        document.dispatchEvent(new CustomEvent('documentCopied', { detail: document }));
    }
    
    onDocumentDeleted(documentId) {
        // Trigger custom event for document deletion
        document.dispatchEvent(new CustomEvent('documentDeleted', { detail: { id: documentId } }));
        
        // Remove document from UI
        const documentCard = document.querySelector(`[data-document-id="${documentId}"]`);
        if (documentCard) {
            documentCard.style.opacity = '0.5';
            setTimeout(() => documentCard.remove(), 300);
        }
    }
    
    onPermissionUpdated(permission) {
        // Trigger custom event for permission update
        document.dispatchEvent(new CustomEvent('permissionUpdated', { detail: permission }));
    }
    
    // Utility Methods
    generateUploadId() {
        return 'upload_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
               document.querySelector('meta[name=csrf-token]')?.getAttribute('content') || '';
    }
    
    cancelUpload(uploadId) {
        // In a real implementation, you would cancel the XMLHttpRequest
        const notification = document.getElementById(`upload-${uploadId}`);
        if (notification) {
            notification.remove();
        }
        this.showNotification('Upload cancelled', 'warning');
    }
}

// Initialize AJAX operations when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.ajaxOps = new AjaxOperations();
});

// Export for use in other scripts
window.AjaxOperations = AjaxOperations;