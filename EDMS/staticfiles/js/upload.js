// Document Upload JavaScript
let selectedFiles = [];
let uploadInProgress = false;

document.addEventListener('DOMContentLoaded', function() {
    initializeUpload();
});

function initializeUpload() {
    const uploadArea = document.getElementById('upload-area');
    const fileInput = document.getElementById('file-input');
    const uploadForm = document.getElementById('upload-form');
    
    // Form submission
    uploadForm.addEventListener('submit', handleFormSubmit);
    
    // File input change
    fileInput.addEventListener('change', handleFileSelect);
    
    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });
}

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function handleDragEnter(e) {
    const uploadArea = document.getElementById('upload-area');
    uploadArea.classList.add('border-primary-400', 'bg-primary-50');
}

function handleDragLeave(e) {
    const uploadArea = document.getElementById('upload-area');
    uploadArea.classList.remove('border-primary-400', 'bg-primary-50');
}

function handleDragOver(e) {
    e.dataTransfer.dropEffect = 'copy';
}

function handleDrop(e) {
    const uploadArea = document.getElementById('upload-area');
    uploadArea.classList.remove('border-primary-400', 'bg-primary-50');
    
    const files = e.dataTransfer.files;
    handleFiles(files);
}

function handleFileSelect(e) {
    const files = e.target.files;
    handleFiles(files);
}

function handleFiles(files) {
    const allowedTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain', 'image/jpeg', 'image/png', 'image/gif'];
    const maxSize = 50 * 1024 * 1024; // 50MB
    
    for (let file of files) {
        // Validate file type
        if (!allowedTypes.includes(file.type)) {
            showAlert(`File "${file.name}" is not a supported format.`, 'error');
            continue;
        }
        
        // Validate file size
        if (file.size > maxSize) {
            showAlert(`File "${file.name}" is too large. Maximum size is 50MB.`, 'error');
            continue;
        }
        
        // Check for duplicates
        if (selectedFiles.some(f => f.name === file.name && f.size === file.size)) {
            showAlert(`File "${file.name}" is already selected.`, 'warning');
            continue;
        }
        
        selectedFiles.push(file);
    }
    
    updateFileList();
    updateUploadButton();
}

function updateFileList() {
    const fileList = document.getElementById('file-list');
    const fileItems = document.getElementById('file-items');
    const metadataSection = document.getElementById('metadata-section');
    
    if (selectedFiles.length === 0) {
        fileList.classList.add('hidden');
        metadataSection.classList.add('hidden');
        return;
    }
    
    fileList.classList.remove('hidden');
    metadataSection.classList.remove('hidden');
    
    fileItems.innerHTML = '';
    
    selectedFiles.forEach((file, index) => {
        const fileItem = createFileItem(file, index);
        fileItems.appendChild(fileItem);
    });
}

function createFileItem(file, index) {
    const div = document.createElement('div');
    div.className = 'flex items-center justify-between p-3 bg-gray-50 rounded-lg';
    
    div.innerHTML = `
        <div class="flex items-center">
            <div class="flex-shrink-0">
                ${getFileIcon(file.type)}
            </div>
            <div class="ml-3">
                <p class="text-sm font-medium text-gray-900">${file.name}</p>
                <p class="text-sm text-gray-500">${EDMS.formatFileSize(file.size)}</p>
            </div>
        </div>
        <button type="button" class="text-red-600 hover:text-red-800" onclick="removeFile(${index})">
            <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
        </button>
    `;
    
    return div;
}

function getFileIcon(fileType) {
    const iconClass = "h-8 w-8";
    
    if (fileType.includes('pdf')) {
        return `<svg class="${iconClass} text-red-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z" clip-rule="evenodd" />
        </svg>`;
    } else if (fileType.includes('word') || fileType.includes('document')) {
        return `<svg class="${iconClass} text-blue-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clip-rule="evenodd" />
        </svg>`;
    } else if (fileType.includes('image')) {
        return `<svg class="${iconClass} text-green-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z" clip-rule="evenodd" />
        </svg>`;
    } else {
        return `<svg class="${iconClass} text-gray-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clip-rule="evenodd" />
        </svg>`;
    }
}

function removeFile(index) {
    selectedFiles.splice(index, 1);
    updateFileList();
    updateUploadButton();
}

function updateUploadButton() {
    const uploadBtn = document.getElementById('upload-btn');
    uploadBtn.disabled = selectedFiles.length === 0 || uploadInProgress;
}

function resetForm() {
    selectedFiles = [];
    document.getElementById('upload-form').reset();
    document.getElementById('file-list').classList.add('hidden');
    document.getElementById('metadata-section').classList.add('hidden');
    document.getElementById('upload-progress').classList.add('hidden');
    updateUploadButton();
}

async function handleFormSubmit(e) {
    e.preventDefault();
    
    if (selectedFiles.length === 0) {
        showAlert('Please select at least one file to upload.', 'error');
        return;
    }
    
    if (uploadInProgress) {
        return;
    }
    
    const form = e.target;
    const ajaxMode = document.getElementById('ajax-upload-mode').checked;
    
    if (ajaxMode && window.ajaxOps) {
        // Use AJAX upload with progress tracking
        await handleAjaxUpload(form);
    } else {
        // Use traditional form upload
        await handleTraditionalUpload(form);
    }
}

async function handleAjaxUpload(form) {
    uploadInProgress = true;
    updateUploadButton();
    
    const metadata = {
        title: form.title.value,
        category: form.category.value,
        description: form.description.value,
        tags: form.tags.value,
        is_public: form.is_public.checked
    };
    
    try {
        // Upload files one by one with progress tracking
        for (const file of selectedFiles) {
            await window.ajaxOps.uploadFileWithProgress(file, metadata);
        }
        
        // Reset form after successful upload
        setTimeout(() => {
            resetForm();
            window.location.href = '/documents/';
        }, 2000);
        
    } catch (error) {
        console.error('AJAX upload error:', error);
        showAlert(error.message || 'An error occurred during upload.', 'error');
    } finally {
        uploadInProgress = false;
        updateUploadButton();
    }
}

async function handleTraditionalUpload(form) {
    uploadInProgress = true;
    updateUploadButton();
    
    const formData = new FormData();
    
    // Add form fields
    formData.append('title', form.title.value);
    formData.append('category', form.category.value);
    formData.append('description', form.description.value);
    formData.append('tags', form.tags.value);
    formData.append('is_public', form.is_public.checked);
    
    // Add files
    selectedFiles.forEach(file => {
        formData.append('files', file);
    });
    
    // Add CSRF token
    formData.append('csrfmiddlewaretoken', document.querySelector('[name=csrfmiddlewaretoken]').value);
    
    try {
        showUploadProgress();
        
        const response = await fetch(form.action || window.location.href, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        });
        
        const result = await response.json();
        
        if (response.ok && result.success) {
            showAlert('Documents uploaded successfully!', 'success');
            setTimeout(() => {
                window.location.href = result.redirect_url || '/documents/';
            }, 2000);
        } else {
            throw new Error(result.message || 'Upload failed');
        }
        
    } catch (error) {
        console.error('Upload error:', error);
        showAlert(error.message || 'An error occurred during upload.', 'error');
        hideUploadProgress();
        uploadInProgress = false;
        updateUploadButton();
    }
}

function showUploadProgress() {
    document.getElementById('upload-progress').classList.remove('hidden');
    
    // Simulate progress (in real implementation, this would be actual progress)
    let progress = 0;
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
    
    const interval = setInterval(() => {
        progress += Math.random() * 15;
        if (progress > 90) progress = 90;
        
        progressBar.style.width = progress + '%';
        progressText.textContent = `Uploading... ${Math.round(progress)}%`;
        
        if (progress >= 90) {
            clearInterval(interval);
            progressText.textContent = 'Processing files...';
        }
    }, 200);
}

function hideUploadProgress() {
    document.getElementById('upload-progress').classList.add('hidden');
    document.getElementById('progress-bar').style.width = '0%';
}

function showAlert(message, type = 'info') {
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} animate-fade-in`;
    alertDiv.innerHTML = `
        <div class="flex items-center justify-between">
            <span>${message}</span>
            <button type="button" onclick="this.parentElement.parentElement.remove()">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
                </svg>
            </button>
        </div>
    `;
    
    // Insert at the top of the content area
    const content = document.querySelector('main .container');
    content.insertBefore(alertDiv, content.firstChild);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}