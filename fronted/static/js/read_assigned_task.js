        (function () {
            var btn = document.getElementById('btnCompleteInform');
            var toast = document.getElementById('completeToast');
            var toastMsg = document.getElementById('completeToastMessage');
            var errorToast = document.getElementById('errorToast');
            var errorToastMsg = document.getElementById('errorToastMessage');
            var errorToastTimeout;
            function showErrorToast(msg) {
                if (errorToastMsg) errorToastMsg.textContent = msg || 'Something went wrong.';
                if (errorToast) {
                    clearTimeout(errorToastTimeout);
                    errorToast.classList.add('is-visible');
                    errorToastTimeout = setTimeout(function () { errorToast.classList.remove('is-visible'); }, 3500);
                }
            }
            if (btn) btn.addEventListener('click', function () {
                var taskId = btn.dataset.taskId, owner = btn.dataset.owner || 'assigner';
                if (!taskId) return;
                btn.disabled = true;
                btn.textContent = 'Sending…';
                fetch('/api/complete-assigned-task/' + taskId, { method: 'POST' })
                    .then(function (r) {
                        if (r.ok) {
                            if (toastMsg) toastMsg.textContent = 'Task completed. ' + owner + ' has been informed.';
                            if (toast) {
                                toast.classList.add('is-visible');
                                setTimeout(function () {
                                    window.location.href = '/dashboard';
                                }, 2200);
                            } else {
                                window.location.href = '/dashboard';
                            }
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
        })();
   
    