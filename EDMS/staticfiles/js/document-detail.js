// Document Detail JavaScript
document.addEventListener('DOMContentLoaded', function() {
    initializeDocumentDetail();
});

function initializeDocumentDetail() {
    const editForm = document.getElementById('document-edit-form');
    const versionForm = document.getElementById('version-upload-form');
    
    if (editForm) {
        editForm.addEventListener('submit', handleMetadataUpdate);
    }
    
    if (versionForm) {
        versionForm.addEventListener('submit', handleVersionUpload);
    }
}

function toggleEditMode() {
    const editForm = document.getElementById('metadata-edit-form');
    const isHidden = editForm.classList.contains('hidden');
    
    if (isHidden) {
        editForm.classList.remove('hidden');
        // Scroll to form
        editForm.scrollIntoView({ behavior: 'smooth' });
    } else {
        editForm.classList.add('hidden');
    }
}

function cancelEdit() {
    const editForm = document.getElementById('metadata-edit-form');
    editForm.classList.add('hidden');
    
    // Reset form to original values
    const form = document.getElementById('document-edit-form');
    form.reset();
}

async function handleMetadataUpdate(e) {
    e.preventDefault();
    
    const form = e.target;
    const formData = new FormData(form);
    
    // Convert to JSON for API call
    const data = {
        title: formData.get('title'),
        description: formData.get('description'),
        category: formData.get('category'),
        tags: formData.get('tags').split(',').map(tag => tag.trim()).filter(tag => tag)
    };
    
    try {
        EDMS.showLoading('Updating document...');
        
        const response = await fetch(`/documents/api/v1/documents/${getDocumentId()}/`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            const result = await response.json();
            showAlert('Document updated successfully!', 'success');
            
            // Update page content
            updatePageContent(result);
            
            // Hide edit form
            cancelEdit();
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to update document');
        }
        
    } catch (error) {
        console.error('Update error:', error);
        showAlert(error.message || 'An error occurred while updating the document.', 'error');
    } finally {
        EDMS.hideLoading();
    }
}

function updatePageContent(documentData) {
    // Update title
    const titleElements = document.querySelectorAll('h1');
    titleElements.forEach(el => {
        if (el.textContent.includes(documentData.title)) {
            el.textContent = documentData.title;
        }
    });
    
    // Update description
    const descElements = document.querySelectorAll('p.text-gray-600');
    if (descElements.length > 0 && documentData.description) {
        descElements[0].textContent = documentData.description;
    }
    
    // Update category display
    const categoryElements = document.querySelectorAll('.bg-primary-100');
    categoryElements.forEach(el => {
        if (el.textContent.includes('Category') || el.closest('dd')) {
            el.textContent = documentData.category_name;
        }
    });
    
    // Update tags display
    const tagsContainer = document.querySelector('[data-tags-container]');
    if (tagsContainer && documentData.tags) {
        tagsContainer.innerHTML = documentData.tags.map(tag => 
            `<span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-gray-100 text-gray-800">${tag}</span>`
        ).join('');
    }
}

function uploadNewVersion() {
    const modal = document.getElementById('version-upload-modal');
    modal.classList.remove('hidden');
}

function closeVersionModal() {
    const modal = document.getElementById('version-upload-modal');
    modal.classList.add('hidden');
    
    // Reset form
    const form = document.getElementById('version-upload-form');
    form.reset();
}

async function handleVersionUpload(e) {
    e.preventDefault();
    
    const form = e.target;
    const formData = new FormData(form);
    formData.append('document_id', getDocumentId());
    
    try {
        EDMS.showLoading('Uploading new version...');
        
        const response = await fetch('/documents/api/v1/documents/upload_version/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken()
            },
            body: formData
        });
        
        if (response.ok) {
            const result = await response.json();
            showAlert('New version uploaded successfully!', 'success');
            
            // Reload page to show new version
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to upload new version');
        }
        
    } catch (error) {
        console.error('Version upload error:', error);
        showAlert(error.message || 'An error occurred while uploading the new version.', 'error');
    } finally {
        EDMS.hideLoading();
        closeVersionModal();
    }
}

async function restoreVersion(versionNumber) {
    if (!confirm(`Are you sure you want to restore version ${versionNumber}? This will create a new version with the content from version ${versionNumber}.`)) {
        return;
    }
    
    try {
        EDMS.showLoading('Restoring version...');
        
        const response = await fetch(`/documents/api/v1/documents/${getDocumentId()}/restore_version/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ version_number: versionNumber })
        });
        
        if (response.ok) {
            showAlert('Version restored successfully!', 'success');
            
            // Reload page to show restored version
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to restore version');
        }
        
    } catch (error) {
        console.error('Version restore error:', error);
        showAlert(error.message || 'An error occurred while restoring the version.', 'error');
    } finally {
        EDMS.hideLoading();
    }
}

async function deleteDocument() {
    if (!confirm('Are you sure you want to delete this document? This action cannot be undone.')) {
        return;
    }
    
    try {
        EDMS.showLoading('Deleting document...');
        
        const response = await fetch(`/documents/api/v1/documents/${getDocumentId()}/`, {
            method: 'DELETE',
            headers: {
                'X-CSRFToken': getCsrfToken()
            }
        });
        
        if (response.ok) {
            showAlert('Document deleted successfully!', 'success');
            
            // Redirect to document list
            setTimeout(() => {
                window.location.href = '/documents/';
            }, 1500);
        } else {
            const error = await response.json();
            throw new Error(error.message || 'Failed to delete document');
        }
        
    } catch (error) {
        console.error('Delete error:', error);
        showAlert(error.message || 'An error occurred while deleting the document.', 'error');
    } finally {
        EDMS.hideLoading();
    }
}

// Utility functions
function getDocumentId() {
    // Extract document ID from URL
    const pathParts = window.location.pathname.split('/');
    return pathParts[pathParts.length - 2]; // Assuming URL is /documents/{id}/
}

function getCsrfToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]').value;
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