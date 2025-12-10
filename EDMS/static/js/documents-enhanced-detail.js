/**
 * Enhanced Document Detail JavaScript
 * Provides functionality for document detail view with collaboration features
 */

class DocumentDetailManager {
    constructor() {
        this.documentId = this.getDocumentIdFromUrl();
        this.init();
    }

    init() {
        this.bindEvents();
        this.setupCommentForm();
        this.setupAutoSave();
        this.loadNotifications();
    }

    getDocumentIdFromUrl() {
        const pathParts = window.location.pathname.split('/');
        return pathParts[pathParts.length - 2]; // Assuming URL is /documents/{id}/
    }

    bindEvents() {
        // Comment form submission
        const commentForm = document.getElementById('comment-form');
        if (commentForm) {
            commentForm.addEventListener('submit', (e) => this.handleCommentSubmit(e));
        }

        // Auto-expand textarea
        const commentTextarea = document.getElementById('comment-content');
        if (commentTextarea) {
            commentTextarea.addEventListener('input', this.autoExpandTextarea);
        }

        // Mention detection
        if (commentTextarea) {
            commentTextarea.addEventListener('input', (e) => this.handleMentionInput(e));
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboardShortcuts(e));
    }

    setupCommentForm() {
        const commentTextarea = document.getElementById('comment-content');
        if (commentTextarea) {
            // Add placeholder with mention hint
            commentTextarea.placeholder = 'Add a comment... Use @username to mention someone';
            
            // Setup mention autocomplete
            this.setupMentionAutocomplete(commentTextarea);
        }
    }

    setupAutoSave() {
        const editForm = document.getElementById('document-edit-form');
        if (editForm) {
            const inputs = editForm.querySelectorAll('input, textarea, select');
            inputs.forEach(input => {
                input.addEventListener('input', () => {
                    this.debounce(() => this.autoSaveDocument(), 2000);
                });
            });
        }
    }

    async handleCommentSubmit(e) {
        e.preventDefault();
        
        const form = e.target;
        const content = form.content.value.trim();
        const parentId = form.dataset.parentId || null;
        
        if (!content) {
            this.showNotification('Please enter a comment', 'warning');
            return;
        }

        try {
            const response = await fetch(`/api/v1/comments/${this.documentId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    content: content,
                    parent_id: parentId
                }),
            });

            const data = await response.json();

            if (response.ok) {
                this.showNotification('Comment added successfully', 'success');
                form.reset();
                
                // Add comment to the UI
                this.addCommentToUI(data);
                
                // Update comment count
                this.updateCommentCount();
            } else {
                this.showNotification(data.error || 'Failed to add comment', 'error');
            }
        } catch (error) {
            console.error('Comment submission error:', error);
            this.showNotification('Failed to add comment', 'error');
        }
    }

    addCommentToUI(commentData) {
        const commentsList = document.getElementById('comments-list');
        if (!commentsList) return;

        const commentHtml = this.generateCommentHTML(commentData);
        
        if (commentData.parent) {
            // Add as reply
            const parentComment = document.querySelector(`[data-comment-id="${commentData.parent}"]`);
            if (parentComment) {
                let repliesContainer = parentComment.querySelector('.replies-container');
                if (!repliesContainer) {
                    repliesContainer = document.createElement('div');
                    repliesContainer.className = 'replies-container mt-4 space-y-4';
                    parentComment.appendChild(repliesContainer);
                }
                repliesContainer.insertAdjacentHTML('beforeend', commentHtml);
            }
        } else {
            // Add as top-level comment
            commentsList.insertAdjacentHTML('afterbegin', commentHtml);
        }
    }

    generateCommentHTML(comment) {
        const timeAgo = this.timeAgo(new Date(comment.created_at));
        const mentions = comment.mentions.map(user => `<span class="mention">@${user.username}</span>`).join(' ');
        
        return `
            <div class="comment ${comment.parent ? 'reply' : ''}" data-comment-id="${comment.id}">
                <div class="flex space-x-3">
                    <div class="flex-shrink-0">
                        <img class="h-8 w-8 rounded-full" 
                             src="https://ui-avatars.com/api/?name=${encodeURIComponent(comment.author.first_name + ' ' + comment.author.last_name)}&background=6366f1&color=fff" 
                             alt="${comment.author.first_name} ${comment.author.last_name}">
                    </div>
                    <div class="flex-1">
                        <div class="bg-gray-50 rounded-lg px-4 py-2">
                            <div class="flex items-center justify-between mb-1">
                                <h4 class="text-sm font-medium text-gray-900">
                                    ${comment.author.first_name} ${comment.author.last_name}
                                </h4>
                                <time class="text-xs text-gray-500">${timeAgo}</time>
                            </div>
                            <div class="comment-content text-sm text-gray-700">
                                ${this.formatCommentContent(comment.content)}
                            </div>
                            ${mentions ? `<div class="mt-2">${mentions}</div>` : ''}
                        </div>
                        <div class="flex items-center space-x-4 mt-2 text-xs text-gray-500">
                            <button type="button" class="hover:text-gray-700" onclick="showReplyForm(${comment.id})">
                                Reply
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    formatCommentContent(content) {
        // Convert line breaks to <br> tags
        content = content.replace(/\n/g, '<br>');
        
        // Convert @mentions to highlighted spans
        content = content.replace(/@(\w+)/g, '<span class="mention">@$1</span>');
        
        // Convert URLs to links
        const urlRegex = /(https?:\/\/[^\s]+)/g;
        content = content.replace(urlRegex, '<a href="$1" target="_blank" class="text-blue-600 hover:text-blue-800">$1</a>');
        
        return content;
    }

    setupMentionAutocomplete(textarea) {
        let mentionDropdown = null;
        
        textarea.addEventListener('input', async (e) => {
            const cursorPos = e.target.selectionStart;
            const textBeforeCursor = e.target.value.substring(0, cursorPos);
            const mentionMatch = textBeforeCursor.match(/@(\w*)$/);
            
            if (mentionMatch) {
                const query = mentionMatch[1];
                
                if (query.length >= 1) {
                    try {
                        const users = await this.searchUsers(query);
                        this.showMentionDropdown(textarea, users, mentionMatch.index);
                    } catch (error) {
                        console.error('User search error:', error);
                    }
                } else if (query.length === 0) {
                    // Show recent users or all users
                    try {
                        const users = await this.getRecentUsers();
                        this.showMentionDropdown(textarea, users, mentionMatch.index);
                    } catch (error) {
                        console.error('Recent users error:', error);
                    }
                }
            } else {
                this.hideMentionDropdown();
            }
        });
        
        textarea.addEventListener('keydown', (e) => {
            if (mentionDropdown && mentionDropdown.style.display !== 'none') {
                if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                    e.preventDefault();
                    this.navigateMentionDropdown(e.key === 'ArrowDown' ? 1 : -1);
                } else if (e.key === 'Enter' || e.key === 'Tab') {
                    e.preventDefault();
                    this.selectMentionItem();
                } else if (e.key === 'Escape') {
                    this.hideMentionDropdown();
                }
            }
        });
    }

    async searchUsers(query) {
        const response = await fetch(`/api/v1/users/search/?q=${encodeURIComponent(query)}`);
        if (response.ok) {
            const data = await response.json();
            return data.users || [];
        }
        return [];
    }

    async getRecentUsers() {
        const response = await fetch('/api/v1/users/recent/');
        if (response.ok) {
            const data = await response.json();
            return data.users || [];
        }
        return [];
    }

    showMentionDropdown(textarea, users, mentionStartPos) {
        this.hideMentionDropdown();
        
        if (users.length === 0) return;
        
        const dropdown = document.createElement('div');
        dropdown.id = 'mention-dropdown';
        dropdown.className = 'absolute z-50 w-64 bg-white border border-gray-200 rounded-md shadow-lg max-h-48 overflow-y-auto';
        
        users.forEach((user, index) => {
            const item = document.createElement('div');
            item.className = 'px-4 py-2 hover:bg-gray-50 cursor-pointer flex items-center space-x-2';
            item.dataset.index = index;
            item.dataset.username = user.username;
            item.innerHTML = `
                <img class="h-6 w-6 rounded-full" 
                     src="https://ui-avatars.com/api/?name=${encodeURIComponent(user.first_name + ' ' + user.last_name)}&background=6366f1&color=fff" 
                     alt="${user.first_name} ${user.last_name}">
                <div>
                    <div class="text-sm font-medium text-gray-900">${user.first_name} ${user.last_name}</div>
                    <div class="text-xs text-gray-500">@${user.username}</div>
                </div>
            `;
            
            item.addEventListener('click', () => {
                this.insertMention(textarea, user.username, mentionStartPos);
                this.hideMentionDropdown();
            });
            
            dropdown.appendChild(item);
        });
        
        // Position dropdown
        const rect = textarea.getBoundingClientRect();
        dropdown.style.position = 'absolute';
        dropdown.style.left = rect.left + 'px';
        dropdown.style.top = (rect.bottom + 5) + 'px';
        
        document.body.appendChild(dropdown);
        this.mentionDropdown = dropdown;
        this.selectedMentionIndex = 0;
        this.highlightMentionItem(0);
    }

    hideMentionDropdown() {
        if (this.mentionDropdown) {
            this.mentionDropdown.remove();
            this.mentionDropdown = null;
            this.selectedMentionIndex = -1;
        }
    }

    navigateMentionDropdown(direction) {
        if (!this.mentionDropdown) return;
        
        const items = this.mentionDropdown.querySelectorAll('[data-index]');
        const newIndex = Math.max(0, Math.min(items.length - 1, this.selectedMentionIndex + direction));
        
        this.highlightMentionItem(newIndex);
        this.selectedMentionIndex = newIndex;
    }

    highlightMentionItem(index) {
        if (!this.mentionDropdown) return;
        
        const items = this.mentionDropdown.querySelectorAll('[data-index]');
        items.forEach((item, i) => {
            if (i === index) {
                item.classList.add('bg-gray-50');
            } else {
                item.classList.remove('bg-gray-50');
            }
        });
    }

    selectMentionItem() {
        if (!this.mentionDropdown || this.selectedMentionIndex === -1) return;
        
        const selectedItem = this.mentionDropdown.querySelector(`[data-index="${this.selectedMentionIndex}"]`);
        if (selectedItem) {
            selectedItem.click();
        }
    }

    insertMention(textarea, username, mentionStartPos) {
        const currentValue = textarea.value;
        const cursorPos = textarea.selectionStart;
        const textBeforeMention = currentValue.substring(0, mentionStartPos);
        const textAfterCursor = currentValue.substring(cursorPos);
        
        const newValue = textBeforeMention + `@${username} ` + textAfterCursor;
        textarea.value = newValue;
        
        const newCursorPos = mentionStartPos + username.length + 2;
        textarea.setSelectionRange(newCursorPos, newCursorPos);
        textarea.focus();
    }

    autoExpandTextarea(e) {
        const textarea = e.target;
        textarea.style.height = 'auto';
        textarea.style.height = textarea.scrollHeight + 'px';
    }

    async autoSaveDocument() {
        const form = document.getElementById('document-edit-form');
        if (!form) return;

        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        try {
            const response = await fetch(`/api/v1/documents/${this.documentId}/`, {
                method: 'PATCH',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data),
            });

            if (response.ok) {
                this.showAutoSaveStatus('Saved', 'success');
            } else {
                this.showAutoSaveStatus('Save failed', 'error');
            }
        } catch (error) {
            console.error('Auto-save error:', error);
            this.showAutoSaveStatus('Save failed', 'error');
        }
    }

    showAutoSaveStatus(message, type) {
        const statusElement = document.getElementById('auto-save-status');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = type === 'success' ? 'text-green-600' : 'text-red-600';
            
            setTimeout(() => {
                statusElement.textContent = 'Auto-save enabled';
                statusElement.className = 'text-gray-500';
            }, 3000);
        }
    }

    async loadNotifications() {
        try {
            const response = await fetch('/api/v1/notifications/?is_read=false&limit=5');
            if (response.ok) {
                const data = await response.json();
                this.updateNotificationBadge(data.unread_count);
            }
        } catch (error) {
            console.error('Notifications load error:', error);
        }
    }

    updateNotificationBadge(count) {
        const badge = document.getElementById('notification-badge');
        if (badge) {
            if (count > 0) {
                badge.textContent = count > 99 ? '99+' : count;
                badge.classList.remove('hidden');
            } else {
                badge.classList.add('hidden');
            }
        }
    }

    updateCommentCount() {
        const commentHeader = document.querySelector('.card-header h2');
        if (commentHeader) {
            const currentText = commentHeader.textContent;
            const match = currentText.match(/Comments \((\d+)\)/);
            if (match) {
                const newCount = parseInt(match[1]) + 1;
                commentHeader.textContent = `Comments (${newCount})`;
            }
        }
    }

    handleKeyboardShortcuts(e) {
        // Ctrl/Cmd + Enter to submit comment
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            const commentForm = document.getElementById('comment-form');
            if (commentForm && document.activeElement.closest('#comment-form')) {
                e.preventDefault();
                commentForm.dispatchEvent(new Event('submit'));
            }
        }
        
        // Escape to close modals
        if (e.key === 'Escape') {
            this.hideMentionDropdown();
        }
    }

    timeAgo(date) {
        const now = new Date();
        const diffInSeconds = Math.floor((now - date) / 1000);
        
        if (diffInSeconds < 60) return 'just now';
        if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} minutes ago`;
        if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} hours ago`;
        if (diffInSeconds < 2592000) return `${Math.floor(diffInSeconds / 86400)} days ago`;
        
        return date.toLocaleDateString();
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

    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
               document.querySelector('meta[name=csrf-token]')?.getAttribute('content') || '';
    }

    showNotification(message, type = 'info') {
        // Reuse the notification system from the main document manager
        if (window.documentManager) {
            window.documentManager.showNotification(message, type);
        } else {
            // Fallback notification
            alert(message);
        }
    }
}

// Global functions for template usage
function toggleBookmark(documentId) {
    if (window.documentManager) {
        window.documentManager.toggleBookmark(documentId);
    }
}

function trackDownload(documentId) {
    fetch(`/api/v1/documents/${documentId}/track-download/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value || '',
        },
    }).catch(error => console.error('Download tracking error:', error));
}

/**
 * Enhanced PDF Viewer
 */
class PDFViewer {
    constructor(pdfUrl) {
        this.pdfUrl = pdfUrl;
        this.pdfDoc = null;
        this.currentPage = 1;
        this.totalPages = 0;
        this.scale = 1.0;
        this.canvas = null;
        this.ctx = null;
        this.isRendering = false;
        
        this.init();
    }
    
    async init() {
        this.canvas = document.getElementById('pdf-canvas');
        this.ctx = this.canvas.getContext('2d');
        
        this.bindEvents();
        await this.loadPDF();
    }
    
    bindEvents() {
        // Page navigation
        document.getElementById('pdf-prev-page').addEventListener('click', () => this.prevPage());
        document.getElementById('pdf-next-page').addEventListener('click', () => this.nextPage());
        document.getElementById('pdf-page-input').addEventListener('change', (e) => this.goToPage(parseInt(e.target.value)));
        
        // Zoom controls
        document.getElementById('pdf-zoom-in').addEventListener('click', () => this.zoomIn());
        document.getElementById('pdf-zoom-out').addEventListener('click', () => this.zoomOut());
        document.getElementById('pdf-fit-width').addEventListener('click', () => this.fitWidth());
        
        // Fullscreen
        document.getElementById('pdf-fullscreen').addEventListener('click', () => this.toggleFullscreen());
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboard(e));
        
        // Mouse wheel zoom
        this.canvas.addEventListener('wheel', (e) => this.handleWheel(e));
    }
    
    async loadPDF() {
        try {
            pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
            
            const loadingTask = pdfjsLib.getDocument(this.pdfUrl);
            this.pdfDoc = await loadingTask.promise;
            this.totalPages = this.pdfDoc.numPages;
            
            document.getElementById('pdf-total-pages').textContent = this.totalPages;
            document.getElementById('pdf-loading').classList.add('hidden');
            document.getElementById('pdf-canvas-container').classList.remove('hidden');
            
            this.updateNavigationButtons();
            await this.renderPage();
            
        } catch (error) {
            console.error('Error loading PDF:', error);
            this.showError();
        }
    }
    
    async renderPage() {
        if (this.isRendering) return;
        this.isRendering = true;
        
        try {
            const page = await this.pdfDoc.getPage(this.currentPage);
            const viewport = page.getViewport({ scale: this.scale });
            
            this.canvas.height = viewport.height;
            this.canvas.width = viewport.width;
            
            const renderContext = {
                canvasContext: this.ctx,
                viewport: viewport
            };
            
            await page.render(renderContext).promise;
            
            document.getElementById('pdf-page-input').value = this.currentPage;
            this.updateNavigationButtons();
            
        } catch (error) {
            console.error('Error rendering page:', error);
        } finally {
            this.isRendering = false;
        }
    }
    
    updateNavigationButtons() {
        const prevBtn = document.getElementById('pdf-prev-page');
        const nextBtn = document.getElementById('pdf-next-page');
        
        prevBtn.disabled = this.currentPage <= 1;
        nextBtn.disabled = this.currentPage >= this.totalPages;
        
        prevBtn.classList.toggle('opacity-50', prevBtn.disabled);
        nextBtn.classList.toggle('opacity-50', nextBtn.disabled);
    }
    
    async prevPage() {
        if (this.currentPage > 1) {
            this.currentPage--;
            await this.renderPage();
        }
    }
    
    async nextPage() {
        if (this.currentPage < this.totalPages) {
            this.currentPage++;
            await this.renderPage();
        }
    }
    
    async goToPage(pageNum) {
        if (pageNum >= 1 && pageNum <= this.totalPages && pageNum !== this.currentPage) {
            this.currentPage = pageNum;
            await this.renderPage();
        }
    }
    
    async zoomIn() {
        this.scale = Math.min(this.scale * 1.25, 3.0);
        await this.updateZoom();
    }
    
    async zoomOut() {
        this.scale = Math.max(this.scale / 1.25, 0.25);
        await this.updateZoom();
    }
    
    async fitWidth() {
        const container = document.getElementById('pdf-canvas-container');
        const containerWidth = container.clientWidth - 32; // Account for padding
        
        if (this.pdfDoc) {
            const page = await this.pdfDoc.getPage(this.currentPage);
            const viewport = page.getViewport({ scale: 1.0 });
            this.scale = containerWidth / viewport.width;
            await this.updateZoom();
        }
    }
    
    async updateZoom() {
        const zoomPercent = Math.round(this.scale * 100);
        document.getElementById('pdf-zoom-level').textContent = `${zoomPercent}%`;
        await this.renderPage();
    }
    
    toggleFullscreen() {
        const container = document.getElementById('pdf-preview-container');
        
        if (!document.fullscreenElement) {
            container.requestFullscreen().catch(err => {
                console.error('Error attempting to enable fullscreen:', err);
            });
        } else {
            document.exitFullscreen();
        }
    }
    
    handleKeyboard(e) {
        if (!this.canvas || !this.canvas.closest('#pdf-preview-container')) return;
        
        switch (e.key) {
            case 'ArrowLeft':
            case 'PageUp':
                e.preventDefault();
                this.prevPage();
                break;
            case 'ArrowRight':
            case 'PageDown':
                e.preventDefault();
                this.nextPage();
                break;
            case 'Home':
                e.preventDefault();
                this.goToPage(1);
                break;
            case 'End':
                e.preventDefault();
                this.goToPage(this.totalPages);
                break;
            case '+':
            case '=':
                if (e.ctrlKey || e.metaKey) {
                    e.preventDefault();
                    this.zoomIn();
                }
                break;
            case '-':
                if (e.ctrlKey || e.metaKey) {
                    e.preventDefault();
                    this.zoomOut();
                }
                break;
            case '0':
                if (e.ctrlKey || e.metaKey) {
                    e.preventDefault();
                    this.scale = 1.0;
                    this.updateZoom();
                }
                break;
            case 'f':
            case 'F11':
                e.preventDefault();
                this.toggleFullscreen();
                break;
        }
    }
    
    handleWheel(e) {
        if (e.ctrlKey || e.metaKey) {
            e.preventDefault();
            
            if (e.deltaY < 0) {
                this.zoomIn();
            } else {
                this.zoomOut();
            }
        }
    }
    
    showError() {
        document.getElementById('pdf-loading').classList.add('hidden');
        document.getElementById('pdf-error').classList.remove('hidden');
    }
}

// Global function to initialize PDF viewer
function initPDFViewer(pdfUrl) {
    window.pdfViewer = new PDFViewer(pdfUrl);
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.documentDetailManager = new DocumentDetailManager();
    
    // Also initialize the main document manager for shared functionality
    if (typeof DocumentManager !== 'undefined') {
        window.documentManager = new DocumentManager();
    }
});