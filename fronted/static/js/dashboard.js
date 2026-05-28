        (function () {
            var overlay = document.getElementById('deleteModal');
            var taskTitleEl = document.getElementById('modalTaskTitle');
            var cancelBtn = document.getElementById('modalCancel');
            var confirmBtn = document.getElementById('modalConfirm');
            var deleteUrl = null;

            function openModal(url, title) {
                deleteUrl = url;
                taskTitleEl.textContent = title ? '"' + title + '"' : '';
                overlay.classList.add('is-open');
            }

            function closeModal() {
                overlay.classList.remove('is-open');
                deleteUrl = null;
            }

            document.querySelectorAll('.btn-remove').forEach(function (link) {
                link.addEventListener('click', function (e) {
                    e.preventDefault();
                    openModal(link.getAttribute('href'), link.getAttribute('data-title') || '');
                });
            });

            cancelBtn.addEventListener('click', closeModal);
            confirmBtn.addEventListener('click', function () {
                if (deleteUrl) window.location.href = deleteUrl;
                closeModal();
            });

            overlay.addEventListener('click', function (e) {
                if (e.target === overlay) closeModal();
            });

            // Error toast (replaces alert)
            var errorToast = document.getElementById('errorToast');
            var errorToastMessage = document.getElementById('errorToastMessage');
            var errorToastTimeout;
            function showErrorToast(msg) {
                if (errorToastMessage) errorToastMessage.textContent = msg || 'Something went wrong.';
                if (errorToast) {
                    clearTimeout(errorToastTimeout);
                    errorToast.classList.add('is-visible');
                    errorToastTimeout = setTimeout(function () {
                        errorToast.classList.remove('is-visible');
                    }, 3500);
                }
            }

            // Image delete confirm modal (replaces confirm)
            var imageDeleteModal = document.getElementById('imageDeleteModal');
            var imageDeleteForm = document.getElementById('imageDeleteModalForm');
            var imageDeleteCancel = document.getElementById('imageDeleteModalCancel');
            document.querySelectorAll('.js-image-delete-form').forEach(function (form) {
                form.addEventListener('submit', function (e) {
                    e.preventDefault();
                    var action = form.getAttribute('action');
                    if (imageDeleteModal && imageDeleteForm) {
                        imageDeleteForm.action = action;
                        imageDeleteModal.classList.add('is-open');
                    } else {
                        if (confirm('Remove this image?')) form.submit();
                    }
                });
            });
            if (imageDeleteCancel) imageDeleteCancel.addEventListener('click', function () {
                imageDeleteModal.classList.remove('is-open');
            });
            if (imageDeleteModal) imageDeleteModal.addEventListener('click', function (e) {
                if (e.target === imageDeleteModal) imageDeleteModal.classList.remove('is-open');
            });

            // Image preview for uploaded task image
            var imageInput = document.getElementById('image');
            var previewCard = document.getElementById('imagePreviewCard');
            var previewImg = document.getElementById('imagePreviewImg');
            var previewText = document.getElementById('imagePreviewText');

            if (imageInput && previewCard && previewImg && previewText) {
                imageInput.addEventListener('change', function () {
                    var file = this.files && this.files[0];
                    if (file && file.type && file.type.indexOf('image') === 0) {
                        var url = URL.createObjectURL(file);
                        previewImg.src = url;
                        previewImg.style.display = 'block';
                        previewText.style.display = 'none';
                    } else {
                        previewImg.removeAttribute('src');
                        previewImg.style.display = 'none';
                        previewText.style.display = 'block';
                    }
                });
            }


    document.getElementById('image').addEventListener('change', function() {
    const previewBody = document.querySelector('.image-preview-body');
    const previewText = document.getElementById('imagePreviewText');
    
    // Clear existing previews
    previewBody.querySelectorAll('img').forEach(img => img.remove());
    
    if (this.files && this.files.length > 0) {
        previewText.style.display = 'none';
        
        Array.from(this.files).forEach(file => {
            const reader = new FileReader();
            reader.onload = function(e) {
                const img = document.createElement('img');
                img.src = e.target.result;
                img.style.width = '80px';
                img.style.height = '60px';
                img.style.margin = '5px';
                img.style.borderRadius = '4px';
                img.style.objectFit = 'cover';
                previewBody.appendChild(img);
            }
            reader.readAsDataURL(file);
        });
    } else {
        previewText.style.display = 'block';
    }
});


            // ——— User search (top bar) ———
            var searchInput = document.getElementById('userSearchInput');
            var searchResults = document.getElementById('searchResults');
            var assignToPanel = document.getElementById('assignToPanel');
            var assignToUsername = document.getElementById('assignToUsername');
            var assignTaskSelect = document.getElementById('assignTaskSelect');
            var btnAssign = document.getElementById('btnAssign');
            var btnAssignNotify = document.getElementById('btnAssignNotify');
            var selectedUserId = null;
            var searchDebounce = null;

            function renderSearchResults(users) {
                searchResults.innerHTML = '';
                if (!users || !users.length) return;
                users.forEach(function (u) {
                    var item = document.createElement('div');
                    item.className = 'search-result-item';
                    item.innerHTML = '<span><span class="search-result-username">' + (u.username || '') + '</span><br><span class="search-result-email">' + (u.email || '') + '</span></span>';
                    item.dataset.userId = u.id;
                    item.dataset.username = u.username || '';
                    item.addEventListener('click', function () {
                        selectedUserId = u.id;
                        assignToUsername.textContent = u.username || '';
                        assignToPanel.classList.add('is-visible');
                        searchResults.innerHTML = '';
                        searchInput.value = '';
                    });
                    searchResults.appendChild(item);
                });
            }

            if (searchInput && searchResults) {
                searchInput.addEventListener('input', function () {
                    clearTimeout(searchDebounce);
                    var q = this.value.trim();
                    if (q.length < 2) {
                        searchResults.innerHTML = '';
                        return;
                    }
                    searchDebounce = setTimeout(function () {
                        fetch('/api/search-users?q=' + encodeURIComponent(q))
                            .then(function (r) { return r.json(); })
                            .then(renderSearchResults)
                            .catch(function () { renderSearchResults([]); });
                    }, 280);
                });
                document.addEventListener('click', function (e) {
                    if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) searchResults.innerHTML = '';
                });
            }

            function doAssign(taskId, notify, userIdOverride) {
                var uid = userIdOverride !== undefined ? userIdOverride : selectedUserId;
                if (!taskId || uid === null) return;
                fetch('/api/assign-task/' + taskId, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ assigned_to_id: uid, notify: !!notify })
                })
                    .then(function (r) {
                        if (r.ok) window.location.reload();
                        else return r.json().then(function (d) { showErrorToast(d.error || 'Assign failed'); });
                    })
                    .catch(function () { showErrorToast('Request failed'); });
            }

            if (btnAssign) btnAssign.addEventListener('click', function () {
                var taskId = assignTaskSelect && assignTaskSelect.value;
                if (!taskId) { showErrorToast('Select a task'); return; }
                doAssign(parseInt(taskId, 10), false);
            });
            if (btnAssignNotify) btnAssignNotify.addEventListener('click', function () {
                var taskId = assignTaskSelect && assignTaskSelect.value;
                if (!taskId) { showErrorToast('Select a task'); return; }
                doAssign(parseInt(taskId, 10), true);
            });

            // ——— Assign modal (from table row) ———
            var assignModal = document.getElementById('assignModal');
            var assignModalSearch = document.getElementById('assignModalSearch');
            var assignModalResults = document.getElementById('assignModalResults');
            var assignModalTaskTitle = document.getElementById('assignModalTaskTitle');
            var assignModalSelected = document.getElementById('assignModalSelected');
            var assignModalCancel = document.getElementById('assignModalCancel');
            var assignModalDoAssign = document.getElementById('assignModalDoAssign');
            var assignModalDoNotify = document.getElementById('assignModalDoNotify');
            var assignModalTaskId = null;
            var assignModalUserId = null;
            var assignModalDebounce = null;

            function openAssignModal(taskId, taskTitle) {
                assignModalTaskId = taskId;
                assignModalUserId = null;
                if (assignModalTaskTitle) assignModalTaskTitle.textContent = '"' + (taskTitle || '') + '"';
                if (assignModalSelected) assignModalSelected.textContent = '';
                if (assignModalSearch) assignModalSearch.value = '';
                if (assignModalResults) assignModalResults.innerHTML = '';
                assignModal.classList.add('is-open');
            }

            function closeAssignModal() {
                assignModal.classList.remove('is-open');
                assignModalTaskId = null;
                assignModalUserId = null;
            }

            document.querySelectorAll('.btn-assign-task').forEach(function (el) {
                el.addEventListener('click', function (e) {
                    e.preventDefault();
                    openAssignModal(parseInt(el.dataset.taskId, 10), el.dataset.taskTitle || '');
                });
            });

            if (assignModalSearch && assignModalResults) {
                assignModalSearch.addEventListener('input', function () {
                    clearTimeout(assignModalDebounce);
                    var q = this.value.trim();
                    if (q.length < 2) {
                        assignModalResults.innerHTML = '';
                        return;
                    }
                    assignModalDebounce = setTimeout(function () {
                        fetch('/api/search-users?q=' + encodeURIComponent(q))
                            .then(function (r) { return r.json(); })
                            .then(function (users) {
                                assignModalResults.innerHTML = '';
                                if (!users || !users.length) return;
                                users.forEach(function (u) {
                                    var item = document.createElement('div');
                                    item.className = 'search-result-item';
                                    item.innerHTML = '<span><span class="search-result-username">' + (u.username || '') + '</span></span>';
                                    item.dataset.userId = u.id;
                                    item.dataset.username = u.username || '';
                                    item.addEventListener('click', function () {
                                        assignModalUserId = u.id;
                                        if (assignModalSelected) assignModalSelected.textContent = 'Assign to: @' + (u.username || '');
                                        assignModalResults.innerHTML = '';
                                    });
                                    assignModalResults.appendChild(item);
                                });
                            });
                    }, 280);
                });
            }

            if (assignModalDoAssign) assignModalDoAssign.addEventListener('click', function () {
                if (!assignModalTaskId || assignModalUserId === null) { showErrorToast('Search and select a user'); return; }
                doAssign(assignModalTaskId, false, assignModalUserId);
                closeAssignModal();
            });
            if (assignModalDoNotify) assignModalDoNotify.addEventListener('click', function () {
                if (!assignModalTaskId || assignModalUserId === null) { showErrorToast('Search and select a user'); return; }
                doAssign(assignModalTaskId, true, assignModalUserId);
                closeAssignModal();
            });
            if (assignModalCancel) assignModalCancel.addEventListener('click', closeAssignModal);
            assignModal.addEventListener('click', function (e) { if (e.target === assignModal) closeAssignModal(); });

            // Notify buddy (assigned-to-me cards) — beautiful toast + API
            var notifyBuddyToast = document.getElementById('notifyBuddyToast');
            var notifyBuddyToastMessage = document.getElementById('notifyBuddyToastMessage');
            function showNotifyBuddyToast(ownerName) {
                if (notifyBuddyToastMessage) notifyBuddyToastMessage.textContent = 'Notification sent to ' + (ownerName || 'assigner') + '.';
                if (notifyBuddyToast) {
                    notifyBuddyToast.classList.add('is-visible');
                    setTimeout(function () {
                        notifyBuddyToast.classList.remove('is-visible');
                        window.location.reload();
                    }, 2200);
                } else {
                    window.location.reload();
                }
            }

            
            document.querySelectorAll('.btn-notify-buddy').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    var taskId = btn.dataset.taskId;
                    var owner = btn.dataset.owner || 'assigner';
                    if (!taskId) return;
                    btn.disabled = true;
                    btn.textContent = 'Sending…';
                    fetch('/api/notify-buddy/' + taskId, { method: 'POST' })
                        .then(function (r) {
                            if (r.ok) {
                                showNotifyBuddyToast(owner);
                            } else {
                                btn.disabled = false;
                                btn.textContent = 'Notify buddy';
                                return r.json().then(function (d) { showErrorToast(d.error || 'Failed'); });
                            }
                        })
                        .catch(function () {
                            btn.disabled = false;
                            btn.textContent = 'Notify buddy';
                            showErrorToast('Request failed');
                        });
                });
            });

            // Yes, task is completed – inform assigner (assigned-to-me cards) – beautiful toast
            var completeToast = document.getElementById('completeToast');
            var completeToastMessage = document.getElementById('completeToastMessage');
            function showCompleteToast(ownerName) {
                if (completeToastMessage) completeToastMessage.textContent = 'Task completed. ' + (ownerName || 'Assigner') + ' has been informed.';
                if (completeToast) {
                    completeToast.classList.add('is-visible');
                    setTimeout(function () {
                        completeToast.classList.remove('is-visible');
                        window.location.reload();
                    }, 2200);
                } else {
                    window.location.reload();
                }
            }


            function showIncompleteToast() {
                var toast = document.getElementById('incompleteToast');
                if (toast) {
                    toast.classList.add('is-visible');
                    setTimeout(function () {
                        toast.classList.remove('is-visible');
                        window.location.reload();
                    }, 2200);
                } else {
                    window.location.reload();
                }
            }


            document.querySelectorAll('.btn-mark-incomplete').forEach(function (link) {
                link.addEventListener('click', function (e) {
                    e.preventDefault();
                    var taskId = link.dataset.taskId;
                    if (!taskId) return;
                    link.style.pointerEvents = 'none';
                    link.textContent = 'Updating…';
                    fetch('/api/task/' + taskId + '/mark-incomplete', { method: 'POST' })
                        .then(function (r) {
                            if (r.ok) showIncompleteToast();
                            else {
                                link.style.pointerEvents = '';
                                link.textContent = 'Mark incomplete';
                                return r.json().then(function (d) { showErrorToast(d.error || 'Failed'); });
                            }
                        })
                        .catch(function () {
                            link.style.pointerEvents = '';
                            link.textContent = 'Mark incomplete';
                            showErrorToast('Request failed');
                        });
                });
            });

            document.querySelectorAll('.btn-complete-assigned').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    var taskId = btn.dataset.taskId;
                    var owner = btn.dataset.owner || 'assigner';
                    if (!taskId) return;
                    btn.disabled = true;
                    btn.textContent = 'Sending…';
                    fetch('/api/complete-assigned-task/' + taskId, { method: 'POST' })
                        .then(function (r) {
                            if (r.ok) {
                                showCompleteToast(owner);
                            } else {
                                btn.disabled = false;
                                btn.textContent = 'Yes, task is completed – inform assigner';
                                return r.json().then(function (d) { showErrorToast(d.error || 'Failed'); });
                            }
                        })
                        .catch(function () {
                            btn.disabled = false;
                            btn.textContent = 'Yes, task is completed – inform assigner';
                            showErrorToast('Request failed');
                        });
                });
            });
        })();




fetch('/api/dashboard/', {
    method: 'GET',
    headers: {
        "Authorization": "Bearer " + localStorage.getItem("token"),
        "Content-Type": "application/json"
    }
})


.then(response => {
    if (!response.ok) {
        throw new Error("Unauthorized or API error");
    }
    return response.json();
})


.then(data => {
    document.getElementById("welcome-msg").innerText = data.message;
    document.getElementById("user-id").innerText = data.user.id;
    document.getElementById("username").innerText = data.user.username;
    document.getElementById("email").innerText = data.user.email;
})


.catch(error => {
    console.error("Error:", error);
    document.getElementById("welcome-msg").innerText = "Failed to load profile";
});

        
        

    

