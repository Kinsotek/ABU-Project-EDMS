/**
 * Modal Components for Interactive UI
 * Handles modal dialogs, drag-and-drop, notifications, and auto-save functionality
 */

class ModalComponents {
    constructor() {
        this.activeModals = new Set();
        this.autoSaveTimers = new Map();
        this.dragState = {
            isDragging: false,
            draggedElement: null,
            draggedData: null
        };
        this.init();
    }
    
    init() {
        this.createModalContainer();
        this.bindEvents();
        this.initializeDragAndDrop();
        this.initializeAutoSave();
    }
    
    createModalContainer() {
        if (!document.getElementById('modal-container')) {
            const container = document.createElement('div');
            container.id = 'modal-container';
            container.className = 'fixed inset-0 z-50 hidden';
            document.body.appendChild(container);
        }
    }
    
    bindEvents() {
        // Close modal on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeTopModal();
            }
        });
        
        // Close modal on backdrop click
        document.addEventListener('click', (e) => {
            if (e.target.matches('.modal-backdrop')) {
                this.closeModal(e.target.closest('.modal-wrapper').id);
            }
        });
    }
    
    // Modal Dialog System
    createModal(id, title, content, options = {}) {
        const modal = document.createElement('div');
        modal.id = id;
        modal.className = 'modal-wrapper fixed inset-0 z-50 overflow-y-auto';
        modal.innerHTML = `
            <div class="modal-backdrop flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0 bg-gray-500 bg-opacity-75 transition-opacity">
                <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>
                <div class="modal-content inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full animate-bounce-in">
                    <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
                        <div class="sm:flex sm:items-start">
                            ${options.icon ? `
                                <div class="mx-auto flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-full ${options.iconBg || 'bg-blue-100'} sm:mx-0 sm:h-10 sm:w-10">
                                    ${options.icon}
                                </div>
                            ` : ''}
                            <div class="mt-3 text-center sm:mt-0 ${options.icon ? 'sm:ml-4' : ''} sm:text-left w-full">
                                <h3 class="text-lg leading-6 font-medium text-gray-900" id="${id}-title">
                                    ${title}
                                </h3>
                                <div class="mt-2" id="${id}-content">
                                    ${content}
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse" id="${id}-actions">
                        ${options.actions || `
                            <button type="button" class="btn-secondary" onclick="modalComponents.closeModal('${id}')">
                                Close
                            </button>
                        `}
                    </div>
                </div>
            </div>
        `;
        
        document.getElementById('modal-container').appendChild(modal);
        this.activeModals.add(id);
        this.showModal(id);
        
        return modal;
    }
    
    showModal(id) {
        const modal = document.getElementById(id);
        if (modal) {
            modal.classList.remove('hidden');
            document.body.classList.add('overflow-hidden');
            
            // Focus first input or button
            setTimeout(() => {
                const firstFocusable = modal.querySelector('input, textarea, select, button');
                if (firstFocusable) {
                    firstFocusable.focus();
                }
            }, 100);
        }
    }
    
    closeModal(id) {
        const modal = document.getElementById(id);
        if (modal) {
            modal.classList.add('hidden');
            this.activeModals.delete(id);
            
            if (this.activeModals.size === 0) {
                document.body.classList.remove('overflow-hidden');
            }
            
            // Remove modal after animation
            setTimeout(() => {
                if (modal.parentNode) {
                    modal.remove();
                }
            }, 300);
        }
    }
    
    closeTopModal() {
        if (this.activeModals.size > 0) {
            const topModal = Array.from(this.activeModals).pop();
            this.closeModal(topModal);
        }
    }
    
    // Confirmation Dialog
    showConfirmDialog(title, message, onConfirm, onCancel = null) {
        const id = 'confirm-dialog-' + Date.now();
        const actions = `
            <button type="button" class="btn-danger mr-3" onclick="modalComponents.handleConfirm('${id}', true)">
                Confirm
            </button>
            <button type="button" class="btn-secondary" onclick="modalComponents.handleConfirm('${id}', false)">
                Cancel
            </button>
        `;
        
        const modal = this.createModal(id, title, `<p class="text-sm text-gray-500">${message}</p>`, {
            actions: actions,
            icon: `<svg class="h-6 w-6 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
            </svg>`,
            iconBg: 'bg-red-100'
        });
        
        modal.dataset.onConfirm = onConfirm.toString();
        if (onCancel) {
            modal.dataset.onCancel = onCancel.toString();
        }
        
        return id;
    }
    
    handleConfirm(id, confirmed) {
        const modal = document.getElementById(id);
        if (modal) {
            if (confirmed && modal.dataset.onConfirm) {
                const onConfirm = new Function('return ' + modal.dataset.onConfirm)();
                onConfirm();
            } else if (!confirmed && modal.dataset.onCancel) {
                const onCancel = new Function('return ' + modal.dataset.onCancel)();
                onCancel();
            }
            this.closeModal(id);
        }
    }
    
    // Document Operations Modal
    showDocumentOperationsModal(documentId, documentTitle) {
        const id = 'document-ops-' + documentId;
        const content = `
            <div class="space-y-4">
                <p class="text-sm text-gray-600">Choose an operation for "${documentTitle}":</p>
                <div class="grid grid-cols-1 gap-3">
                    <button type="button" class="btn-secondary justify-start" onclick="modalComponents.handleDocumentOperation('${documentId}', 'move')">
                        <svg class="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4"></path>
                        </svg>
                        Move to Category
                    </button>
                    <button type="button" class="btn-secondary justify-start" onclick="modalComponents.handleDocumentOperation('${documentId}', 'copy')">
                        <svg class="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"></path>
                        </svg>
                        Create Copy
                    </button>
                    <button type="button" class="btn-secondary justify-start" onclick="modalComponents.handleDocumentOperation('${documentId}', 'permissions')">
                        <svg class="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"></path>
                        </svg>
                        Manage Permissions
                    </button>
                    <button type="button" class="btn-danger justify-start" onclick="modalComponents.handleDocumentOperation('${documentId}', 'delete')">
                        <svg class="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                        </svg>
                        Delete Document
                    </button>
                </div>
            </div>
        `;
        
        this.createModal(id, 'Document Operations', content, {
            icon: `<svg class="h-6 w-6 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>`,
            iconBg: 'bg-blue-100'
        });
    }
    
    async handleDocumentOperation(documentId, operation) {
        this.closeModal('document-ops-' + documentId);
        
        switch (operation) {
            case 'move':
                this.showMoveDocumentModal(documentId);
                break;
            case 'copy':
                this.showCopyDocumentModal(documentId);
                break;
            case 'permissions':
                this.showPermissionsModal(documentId);
                break;
            case 'delete':
                this.showConfirmDialog(
                    'Delete Document',
                    'Are you sure you want to delete this document? This action cannot be undone.',
                    () => window.ajaxOps.deleteDocument(documentId)
                );
                break;
        }
    }
    
    // Move Document Modal
    async showMoveDocumentModal(documentId) {
        const id = 'move-document-' + documentId;
        
        // Fetch categories
        try {
            const response = await fetch('/documents/api/v1/categories/');
            const categories = await response.json();
            
            const categoryOptions = categories.results.map(cat => 
                `<option value="${cat.id}">${cat.name}</option>`
            ).join('');
            
            const content = `
                <form id="move-form-${documentId}" class="space-y-4">
                    <div>
                        <label for="category-select-${documentId}" class="block text-sm font-medium text-gray-700">
                            Select Category
                        </label>
                        <select id="category-select-${documentId}" name="category" class="form-select mt-1" required>
                            <option value="">Choose a category...</option>
                            ${categoryOptions}
                        </select>
                    </div>
                </form>
            `;
            
            const actions = `
                <button type="button" class="btn-primary mr-3" onclick="modalComponents.submitMoveDocument('${documentId}')">
                    Move Document
                </button>
                <button type="button" class="btn-secondary" onclick="modalComponents.closeModal('${id}')">
                    Cancel
                </button>
            `;
            
            this.createModal(id, 'Move Document', content, { actions });
            
        } catch (error) {
            console.error('Error loading categories:', error);
            window.ajaxOps.showNotification('Failed to load categories', 'error');
        }
    }
    
    async submitMoveDocument(documentId) {
        const categorySelect = document.getElementById(`category-select-${documentId}`);
        const categoryId = categorySelect.value;
        
        if (!categoryId) {
            window.ajaxOps.showNotification('Please select a category', 'warning');
            return;
        }
        
        this.closeModal('move-document-' + documentId);
        await window.ajaxOps.moveDocument(documentId, categoryId);
    }
    
    // Copy Document Modal
    showCopyDocumentModal(documentId) {
        const id = 'copy-document-' + documentId;
        const content = `
            <form id="copy-form-${documentId}" class="space-y-4">
                <div>
                    <label for="copy-title-${documentId}" class="block text-sm font-medium text-gray-700">
                        New Document Title
                    </label>
                    <input type="text" id="copy-title-${documentId}" name="title" class="form-input mt-1" 
                           placeholder="Enter title for the copy..." required>
                </div>
            </form>
        `;
        
        const actions = `
            <button type="button" class="btn-primary mr-3" onclick="modalComponents.submitCopyDocument('${documentId}')">
                Create Copy
            </button>
            <button type="button" class="btn-secondary" onclick="modalComponents.closeModal('${id}')">
                Cancel
            </button>
        `;
        
        this.createModal(id, 'Copy Document', content, { actions });
    }
    
    async submitCopyDocument(documentId) {
        const titleInput = document.getElementById(`copy-title-${documentId}`);
        const title = titleInput.value.trim();
        
        if (!title) {
            window.ajaxOps.showNotification('Please enter a title for the copy', 'warning');
            return;
        }
        
        this.closeModal('copy-document-' + documentId);
        await window.ajaxOps.copyDocument(documentId, title);
    }
    
    // Permissions Modal
    async showPermissionsModal(documentId) {
        const id = 'permissions-' + documentId;
        const content = `
            <div class="space-y-4">
                <div class="text-sm text-gray-600">
                    Manage document permissions for users and groups.
                </div>
                <div id="permissions-list-${documentId}" class="space-y-2">
                    <div class="text-center py-4">
                        <div class="animate-spin inline-block w-6 h-6 border-[3px] border-current border-t-transparent text-blue-600 rounded-full"></div>
                        <p class="mt-2 text-sm text-gray-500">Loading permissions...</p>
                    </div>
                </div>
                <div class="border-t pt-4">
                    <h4 class="text-sm font-medium text-gray-900 mb-2">Grant New Permission</h4>
                    <form id="grant-permission-form-${documentId}" class="grid grid-cols-3 gap-2">
                        <select name="user" class="form-select text-sm" required>
                            <option value="">Select User...</option>
                        </select>
                        <select name="permission" class="form-select text-sm" required>
                            <option value="VIEW">View</option>
                            <option value="EDIT">Edit</option>
                            <option value="DELETE">Delete</option>
                            <option value="ADMIN">Admin</option>
                        </select>
                        <button type="submit" class="btn-primary btn-sm">Grant</button>
                    </form>
                </div>
            </div>
        `;
        
        this.createModal(id, 'Manage Permissions', content);
        
        // Load permissions and users
        this.loadDocumentPermissions(documentId);
        this.loadUsersForPermissions(documentId);
    }
    
    async loadDocumentPermissions(documentId) {
        // This would load existing permissions from the API
        // For now, show a placeholder
        const container = document.getElementById(`permissions-list-${documentId}`);
        if (container) {
            container.innerHTML = `
                <div class="text-sm text-gray-500 text-center py-4">
                    Permission management will be implemented with the backend API.
                </div>
            `;
        }
    }
    
    async loadUsersForPermissions(documentId) {
        // This would load users from the API
        // For now, show a placeholder
        const userSelect = document.querySelector(`#grant-permission-form-${documentId} select[name="user"]`);
        if (userSelect) {
            userSelect.innerHTML = `
                <option value="">Select User...</option>
                <option value="1">Demo User 1</option>
                <option value="2">Demo User 2</option>
            `;
        }
    }
    
    // Drag and Drop System
    initializeDragAndDrop() {
        // Make document cards draggable
        document.addEventListener('mousedown', (e) => {
            const documentCard = e.target.closest('[data-document-id]');
            if (documentCard && !e.target.matches('input, button, a, select, textarea')) {
                this.initiateDrag(documentCard, e);
            }
        });
        
        // Handle drag over category areas
        document.addEventListener('dragover', (e) => {
            const dropTarget = e.target.closest('[data-drop-category]');
            if (dropTarget) {
                e.preventDefault();
                dropTarget.classList.add('drag-over');
            }
        });
        
        // Handle drag leave
        document.addEventListener('dragleave', (e) => {
            const dropTarget = e.target.closest('[data-drop-category]');
            if (dropTarget) {
                dropTarget.classList.remove('drag-over');
            }
        });
        
        // Handle drop
        document.addEventListener('drop', (e) => {
            const dropTarget = e.target.closest('[data-drop-category]');
            if (dropTarget && this.dragState.isDragging) {
                e.preventDefault();
                this.handleDocumentDrop(dropTarget, e);
            }
        });
    }
    
    initiateDrag(element, event) {
        this.dragState.isDragging = true;
        this.dragState.draggedElement = element;
        this.dragState.draggedData = {
            documentId: element.dataset.documentId,
            documentTitle: element.querySelector('.document-title')?.textContent || 'Document'
        };
        
        element.style.opacity = '0.5';
        element.classList.add('dragging');
        
        // Create drag ghost
        const ghost = element.cloneNode(true);
        ghost.style.position = 'absolute';
        ghost.style.top = '-1000px';
        ghost.style.pointerEvents = 'none';
        document.body.appendChild(ghost);
        
        // Clean up on mouse up
        const cleanup = () => {
            this.dragState.isDragging = false;
            element.style.opacity = '';
            element.classList.remove('dragging');
            document.querySelectorAll('.drag-over').forEach(el => el.classList.remove('drag-over'));
            if (ghost.parentNode) {
                ghost.remove();
            }
            document.removeEventListener('mouseup', cleanup);
        };
        
        document.addEventListener('mouseup', cleanup);
    }
    
    async handleDocumentDrop(dropTarget, event) {
        const categoryId = dropTarget.dataset.dropCategory;
        const documentId = this.dragState.draggedData.documentId;
        
        if (categoryId && documentId) {
            dropTarget.classList.remove('drag-over');
            await window.ajaxOps.moveDocument(documentId, categoryId);
        }
    }
    
    // Auto-save Functionality
    initializeAutoSave() {
        // Find all auto-save forms
        document.querySelectorAll('[data-auto-save]').forEach(form => {
            this.setupAutoSave(form);
        });
        
        // Setup auto-save for dynamically added forms
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                mutation.addedNodes.forEach((node) => {
                    if (node.nodeType === 1) { // Element node
                        const autoSaveForms = node.querySelectorAll ? node.querySelectorAll('[data-auto-save]') : [];
                        autoSaveForms.forEach(form => this.setupAutoSave(form));
                    }
                });
            });
        });
        
        observer.observe(document.body, { childList: true, subtree: true });
    }
    
    setupAutoSave(form) {
        const formId = form.id || 'form-' + Date.now();
        const saveInterval = parseInt(form.dataset.autoSave) || 5000; // Default 5 seconds
        
        if (!form.id) {
            form.id = formId;
        }
        
        // Listen for input changes
        form.addEventListener('input', (e) => {
            this.scheduleAutoSave(formId, saveInterval);
        });
        
        form.addEventListener('change', (e) => {
            this.scheduleAutoSave(formId, saveInterval);
        });
    }
    
    scheduleAutoSave(formId, interval) {
        // Clear existing timer
        if (this.autoSaveTimers.has(formId)) {
            clearTimeout(this.autoSaveTimers.get(formId));
        }
        
        // Schedule new save
        const timer = setTimeout(() => {
            this.performAutoSave(formId);
        }, interval);
        
        this.autoSaveTimers.set(formId, timer);
        
        // Show auto-save indicator
        this.showAutoSaveIndicator(formId, 'pending');
    }
    
    async performAutoSave(formId) {
        const form = document.getElementById(formId);
        if (!form) return;
        
        try {
            this.showAutoSaveIndicator(formId, 'saving');
            
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            // Get save URL from form data attribute
            const saveUrl = form.dataset.autoSaveUrl;
            if (!saveUrl) {
                console.warn('No auto-save URL specified for form:', formId);
                return;
            }
            
            const response = await fetch(saveUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': window.ajaxOps.getCSRFToken()
                },
                body: JSON.stringify(data)
            });
            
            if (response.ok) {
                this.showAutoSaveIndicator(formId, 'saved');
            } else {
                throw new Error('Auto-save failed');
            }
            
        } catch (error) {
            console.error('Auto-save error:', error);
            this.showAutoSaveIndicator(formId, 'error');
        }
    }
    
    showAutoSaveIndicator(formId, status) {
        let indicator = document.getElementById(`autosave-${formId}`);
        
        if (!indicator) {
            indicator = document.createElement('div');
            indicator.id = `autosave-${formId}`;
            indicator.className = 'auto-save-indicator text-xs text-gray-500 mt-1';
            
            const form = document.getElementById(formId);
            if (form) {
                form.appendChild(indicator);
            }
        }
        
        const messages = {
            pending: '⏳ Changes pending...',
            saving: '💾 Saving...',
            saved: '✅ Saved',
            error: '❌ Save failed'
        };
        
        const colors = {
            pending: 'text-yellow-600',
            saving: 'text-blue-600',
            saved: 'text-green-600',
            error: 'text-red-600'
        };
        
        indicator.textContent = messages[status] || '';
        indicator.className = `auto-save-indicator text-xs mt-1 ${colors[status] || 'text-gray-500'}`;
        
        // Hide saved/error messages after 3 seconds
        if (status === 'saved' || status === 'error') {
            setTimeout(() => {
                indicator.textContent = '';
            }, 3000);
        }
    }
    
    // Real-time Notifications System
    createNotificationSystem() {
        // This would integrate with WebSocket or Server-Sent Events
        // For now, simulate with periodic checks
        setInterval(() => {
            this.checkForNotifications();
        }, 30000); // Check every 30 seconds
    }
    
    async checkForNotifications() {
        try {
            // This would call an API endpoint for notifications
            // For now, just a placeholder
            console.log('Checking for notifications...');
        } catch (error) {
            console.error('Error checking notifications:', error);
        }
    }
    
    showSystemNotification(title, message, type = 'info') {
        // Create system notification
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(title, {
                body: message,
                icon: '/static/images/favicon.ico'
            });
        }
        
        // Also show in-app notification
        window.ajaxOps.showNotification(`${title}: ${message}`, type);
    }
    
    // Request notification permission
    async requestNotificationPermission() {
        if ('Notification' in window && Notification.permission === 'default') {
            const permission = await Notification.requestPermission();
            return permission === 'granted';
        }
        return Notification.permission === 'granted';
    }
}

// Initialize modal components when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.modalComponents = new ModalComponents();
});

// Export for use in other scripts
window.ModalComponents = ModalComponents;