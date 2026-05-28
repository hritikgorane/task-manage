from flask import Flask, render_template, request, redirect, session, url_for, jsonify
import secrets
import requests
import os
import uuid


app = Flask(__name__)  
app.config['UPLOAD_FOLDER'] = 'media/images'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif','jpge','gif'}   # Folder to save uploaded images


 # Generate a random secret key
app.secret_key = "b3bdc4026f5e811b0590f5a27c8e63a4"

DJANGO_BASE_URL = "http://127.0.0.1:8000/"  # Adjust if your Django server runs elsewhere
 
UPLOAD_FOLDER = 'media/images'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


# register route
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        
        password = request.form['password']
        response = requests.post(f"{DJANGO_BASE_URL}/api/auth/register/", data={'username': username, 'email': email, 'password': password})
        
        if response.status_code == 201:
            return redirect(url_for('login'))
        
        else:  
            return "Registration failed"  
    
    return render_template('register.html')    


# login route
@app.route('/login', methods=['GET', 'POST'])
def login():   
    
    if request.method == 'POST':
       
        try :            
            username = request.form['username']
            password = request.form['password']

            response = requests.post(f"{DJANGO_BASE_URL}/api/auth/login/", data={'username':username,'password':password})

            try:
                data= response.json()
            
            except ValueError :
                return f"intenal Error : Django did not  return valid json:{response.status_code}"
            
            if response.status_code == 200 :
                access_token = data.get('access') 
                
                if access_token :
                    session['token'] = access_token    
                    return redirect(url_for('dashboard'))
               
                else : return "login sucedss but no token recevied"
            
            else:
                error_msg = "Invalid username or password. Please try again."  
                
                if isinstance(data, dict) and 'detail' in data:
                    error_msg = data.get('detail', error_msg)
                
                elif isinstance(data, dict):
                    error_msg = str(data) if data else error_msg
                
                return render_template('login.html', error=error_msg)
        
        except Exception as  e:
            return f"error  flask crashed : {str(e)} + seceret key is : {app.secret_key}"     
    
    return render_template('login.html')   
    
@app.route('/profile')
def profile():
    
    if 'token' not in session:
        return redirect(url_for('login'))
        
    headers = {'Authorization': f"Bearer {session['token']}"}
   
    try:  
        res = requests.get(f"{DJANGO_BASE_URL}/api/dashboard/", headers=headers)
        
        
        # Check if the response is actually JSON
        if res.status_code == 200:
            return render_template('profile.html', data=res.json())
        
        else:
            # This will show you if it's a 401, 404, or 500 error
            return f"Django Error {res.status_code}: {res.text}" 
            
    
    except Exception as e:
        return f"Flask Connection Error: {e}" 


# dashboard route
@app.route('/dashboard')
def dashboard():  
    
    if 'token' not in session:
        return redirect(url_for('login'))

    headers = {'Authorization': f"Bearer {session['token']}"}
   
    try:
        response = requests.get(f"{DJANGO_BASE_URL}/dashboard/read/", headers=headers)
        assigned_response = requests.get(f"{DJANGO_BASE_URL}/dashboard/assigned-to-me/", headers=headers)
       
        tasks = []
        assigned_tasks = []
       
        if response.status_code == 200:
            data = response.json()
            tasks = data if isinstance(data, list) else []
       
        if assigned_response.status_code == 200:
            adata = assigned_response.json()
            assigned_tasks = adata if isinstance(adata, list) else []
       
        return render_template('dashboard.html', tasks=tasks, assigned_tasks=assigned_tasks)
    
    except Exception as e:
        return f"Connection Error: {e}" 


# search bar for user only registerded
@app.route('/api/search-users')
def search_users():
    
    if 'token' not in session:
        return jsonify([]), 401
    
    q = request.args.get('q', '')
    headers = {'Authorization': f"Bearer {session['token']}"}
    
    try:
        r = requests.get(f"{DJANGO_BASE_URL}/api/users/search/", params={'q': q}, headers=headers)
        
        if r.status_code == 200:
            return jsonify(r.json())
        return jsonify([])
    
    except Exception:
        return jsonify([]), 500


#assingd task route
@app.route('/api/assign-task/<int:task_id>', methods=['GET', 'POST', 'PATCH', 'DELETE'])
def assign_task(task_id):
    
    if 'token' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    headers = {'Authorization': f"Bearer {session['token']}"}

    
    # GET — Read: return assignment info for this task
   
    if request.method == 'GET':
        
        try:
            r = requests.get(f"{DJANGO_BASE_URL}/dashboard/read/", headers=headers)
            
            if r.status_code != 200:
                return jsonify({'error': _django_error_message(r)}), r.status_code
            
            tasks = r.json() if isinstance(r.json(), list) else []
            task = next((t for t in tasks if t.get('id') == task_id), None)
            
            if not task:
                return jsonify({'error': 'Task not found'}), 404
           
           
            return jsonify({
                'task_id': task_id,
                'assigned_to_id': task.get('assigned_to'),
                
                'assigned_to_username': task.get('assigned_to_username'),
                'assigned_at': task.get('assigned_at'),
            })
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # DELETE — Unassign: clear assignment
    if request.method == 'DELETE':
        try:
            r = requests.patch(
                f"{DJANGO_BASE_URL}/dashboard/assign/{task_id}/",
                json={'assigned_to_id': None, 'notify': False},
                headers={**headers, 'Content-Type': 'application/json'},
            )
            
            if r.status_code == 200:
                return jsonify(r.json())
            return jsonify({'error': _django_error_message(r)}), r.status_code
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # POST / PATCH — Create or update assignment
    if request.method in ('POST', 'PATCH'):
       
        data = request.get_json(silent=True) or request.form.to_dict() or {}
        assigned_to_id = data.get('assigned_to_id')
        
        if assigned_to_id is not None and assigned_to_id != '':
            try:
                assigned_to_id = int(assigned_to_id)
            except (TypeError, ValueError):
                return jsonify({'error': 'assigned_to_id must be an integer'}), 400
        
        else:
            assigned_to_id = None
        notify = data.get('notify', False) in (True, 'true', '1', 1)

       
        try:
            r = requests.patch(
                f"{DJANGO_BASE_URL}/dashboard/assign/{task_id}/",
                json={'assigned_to_id': assigned_to_id, 'notify': notify},
                headers={**headers, 'Content-Type': 'application/json'},
            )
            
            if r.status_code == 200:
                return jsonify(r.json())
            return jsonify({'error': _django_error_message(r)}), r.status_code
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'Method not allowed'}), 405 


def _django_error_message(response):
    """Extract error message from Django REST response."""
    try:
       
        data = response.json()
        if isinstance(data, dict):
            if 'detail' in data:
                return data['detail'] if isinstance(data['detail'], str) else str(data['detail'])
           
            if 'error' in data:
                return data['error']
    
    except (ValueError, TypeError):
        pass
   
    return response.text or 'Request failed'


# add task route
@app.route('/add_task', methods=['POST'])
def add_task():
   
    if 'token' not in session: 
        return redirect(url_for('login'))
    
    headers = {'Authorization': f"Bearer {session['token']}"}
    priority_map = {'Low': 'L', 'Medium': 'M', 'High': 'H'}
    
    new_task_data = {
        'title': (request.form.get('title') or '').strip(),
        'description': request.form.get('description') or '',
        
        'priority': priority_map.get(request.form.get('priority', 'Medium'), 'M'),
        'due_date': request.form.get('due_date') or '',
        
        'is_completed': 'False',
    }
    new_task_data = {k: (v if v is not None else '') for k, v in new_task_data.items()}

    files = request.files.getlist('image')
    
    django_files = []
    opened_files = []         

    try:
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        post_headers = {k: v for k, v in headers.items() if k.lower() != 'content-type'}
        
        for i, file in enumerate(files):
           
            if file and file.filename and file.filename.strip() != '':
                ext = os.path.splitext(file.filename)[1] or '.jpg'
                
                unique_name = f"{uuid.uuid4().hex[:8]}_{i}{ext}"
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                file.save(file_path)
                
                f = open(file_path, 'rb')
                opened_files.append(f)
                django_files.append(('image', (unique_name, f, file.content_type or 'image/jpeg')))

       
        response = requests.post(
            f"{DJANGO_BASE_URL}/dashboard/add/",
            data=new_task_data,
            
            files=django_files if django_files else None,
            headers=post_headers
        )
        
        # Cleanup: Close all opened file handles
        for f in opened_files:
            f.close()

        if response.status_code in (200, 201):
            return redirect(url_for('dashboard'))
        
        return f"Add task failed: {response.text}"

    except Exception as e:
        return f"Connection Error: {e}"

  # update route                                                                                   
@app.route('/modify_task/<int:task_id>', methods=['GET', 'POST'])
def modify_task(task_id):
    
    if 'token' not in session:           
        return redirect(url_for('login'))                 
   
    headers = {'Authorization': f"Bearer {session['token']}"}      
    url = f"{DJANGO_BASE_URL}/dashboard/modify/{task_id}/"
        
    if request.method == 'GET': 
        
        # Modify endpoint allows only PATCH; load task from read list instead
        res = requests.get(f"{DJANGO_BASE_URL}/dashboard/read/", headers=headers)
        
        if res.status_code != 200:
            return f"Error loading tasks: {res.status_code} — {res.text}"
        
        tasks = res.json() if isinstance(res.json(), list) else []
        task = next((t for t in tasks if t.get('id') == task_id), None) 
        
        if not task:
            return f"Task {task_id} not found."
        
        return render_template('edit_task.html', task=task) 

    # POST: update task from form (metadata + optional images)
    priority_map = {'Low': 'L', 'Medium': 'M', 'High': 'H'}
    raw_priority = request.form.get('priority') or 'Medium'
   
    priority = priority_map.get(raw_priority, 'M')
    due_date = request.form.get('due_date') or None
    
    is_completed = request.form.get('is_completed') == 'on'
    
    
    payload = {
        'title': request.form.get('title'),
        'description': request.form.get('description') or '',
        
        'priority': priority,
        'is_completed': is_completed,
        
        'due_date': due_date,
    }
    patch_res = requests.patch(url, json=payload, headers={**headers, 'Content-Type': 'application/json'})
    
    if patch_res.status_code not in (200, 201):
        return f"Update failed: {patch_res.status_code} — {patch_res.text}"

    # Handle image uploads: save locally + send to Django (PostgreSQL + media)
    files = request.files.getlist('image') or request.files.getlist('images') or []
    
    if files and any(f and f.filename and f.filename.strip() for f in files):
        django_files = []
        opened = []
        
        try:
            for i, file in enumerate(files):
                
                if file and file.filename and file.filename.strip():
                    ext = os.path.splitext(file.filename)[1] or '.jpg'
                    unique_name = f"{uuid.uuid4().hex[:8]}_{i}{ext}"
                   
                    local_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                    file.save(local_path)
                    
                    
                    fh = open(local_path, 'rb')
                    opened.append(fh)
                    django_files.append(('images', (unique_name, fh, file.content_type or 'image/jpeg')))
            
            
            if django_files:
                img_url = f"{DJANGO_BASE_URL}/dashboard/image/{task_id}/"
                img_headers = {k: v for k, v in headers.items() if k.lower() != 'content-type'}
                requests.patch(img_url, files=django_files, headers=img_headers)
        
        finally:
            for fh in opened:
                fh.close()

    return redirect(url_for('dashboard'))


# destory route
@app.route('/remove_task/<int:task_id>')
def remove_task(task_id):
    
    if 'token' not in session: return redirect(url_for('login'))
    
    headers = {'Authorization': f"Bearer {session['token']}"}
    requests.delete(f"{DJANGO_BASE_URL}/dashboard/remove/{task_id}/", headers=headers)
    
    return redirect(url_for('dashboard'))

# Inside your upload route in fronted/app.py


@app.route('/upload_action/<int:task_id>', methods=['POST'])
def upload_action(task_id):
   
    if 'token' not in session:
        return redirect(url_for('login'))
    files = request.files.getlist('images')
    
    if not files or (files[0].filename or '').strip() == '':
        return redirect(request.referrer or url_for('modify_task', task_id=task_id)) 

    token = session.get('token') or session.get('access_token')
   
    headers = {'Authorization': f"Bearer {token}"}
    headers = {k: v for k, v in headers.items() if k.lower() != 'content-type'}
    
    api_url = f"{DJANGO_BASE_URL}/dashboard/image/{task_id}/"
    django_files = []
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
   
   
    for i, file in enumerate(files):
        ext = os.path.splitext(file.filename)[1] or '.jpg'
        unique_name = f"{uuid.uuid4().hex[:8]}_{i}{ext}"
        
        content_type = file.content_type or 'image/jpeg'
        file_content = file.read()
        
        django_files.append(('images', (unique_name, file_content, content_type)))
        file.seek(0)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))

   
    try:
        response = requests.patch(api_url, files=django_files, headers=headers)
        if response.status_code not in [200, 201]:
            print(f"Upload failed: {response.status_code} — {response.text}")
    

    except Exception as e:
        print(f"API error: {e}")
    
    return redirect(url_for('modify_task', task_id=task_id)) 


# image destory route
@app.route('/delete_image/<int:image_id>', methods=['POST'])
def delete_image(image_id):
    
    token = session.get('token')
    headers = {'Authorization': f"Bearer {token}"}
    
    # URL to the TaskImageDeleteView in Django         
    api_url = f"{DJANGO_BASE_URL}/dashboard/image/remove/{image_id}/"
    
    try:
        response = requests.delete(api_url, headers=headers) 

        if response.status_code == 204:
            print("Deleted successfully")
        else:
            print("Delete failed:", response.text)

    except Exception as e:
        print("Error:", str(e))

    # Redirect back to page
    return redirect(url_for('dashboard'))


@app.route('/submit-task/<int:task_id>', methods=['POST'])
def submit_task(task_id): # Add task_id here
   
    token = session.get('token') 
    
    
    if not token:
        return jsonify({"error": "No authentication token found"}), 401

    files = request.files.getlist('photos') 
    if not files or files[0].filename == '':
        return jsonify({"error": "No files uploaded"}), 400

    headers = {'Authorization': f'Bearer {token}'}

    upload_data = []
    
    for f in files:
        # Crucial: Don't forget to f.seek(0) if the file was read elsewhere
        upload_data.append(('images', (f.filename, f.read(), f.content_type)))
    
    try:
        # FIX: Construct the URL using the actual task_id
        django_url = f"{DJANGO_BASE_URL}/dashboard/image/{task_id}/"
        
        response = requests.post(
            django_url, 
            files=upload_data, 
            headers=headers
        )
        
        if response.status_code in [200, 201]:
            # Usually you want to redirect back to dashboard after success
            return redirect(url_for('dashboard'))
        return jsonify({"error": "Upload failed", "details": response.text}), response.status_code

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/image_task/<int:task_id>')
def image_task(task_id):
    
    if 'token' not in session:
        return redirect(url_for('login'))
    
    start_index = request.args.get('img_idx', 0, type=int)
        
    headers = {'Authorization': f"Bearer {session['token']}"}
   
   
    try:
        response = requests.get(f"{DJANGO_BASE_URL}/dashboard/read/", headers=headers)
        data = response.json() if response.ok else []
        tasks = data if isinstance(data, list) else []
        task = next((t for t in tasks if t.get('id') == task_id), None)
        
        if not task:
            return "Task not found.", 404   

        image_url = task.get('image_url')
        task_images = task.get('task_images') or []
        all_images = []
        
        
        for ti in task_images:
            if ti.get('image_url'):
                all_images.append(ti['image_url'])
       
        if not all_images and image_url:
            all_images = [image_url]          
        
        if not all_images:
            return "This task has no image.", 404
        
        
        return render_template('imgine.html',
                               all_images=all_images,
                               task_title=task.get('title', 'Task image'),start_index= start_index )       
    
    except Exception as e:
        return f"Error: {e}", 500


@app.route('/read_task/<int:task_id>')
def read_task(task_id):
    
    if 'token' not in session:
        return redirect(url_for('login'))
    
    headers = {'Authorization': f"Bearer {session['token']}"}
    
    try:
        res = requests.get(f"{DJANGO_BASE_URL}/dashboard/read/", headers=headers)
        
        if res.status_code != 200:
            return f"Error loading task: {res.text}"
        
        tasks = res.json() if isinstance(res.json(), list) else []
        task = next((t for t in tasks if t.get('id') == task_id), None)
        
        
        if not task:
            return f"Task {task_id} not found."
        return render_template('read_task.html', task=task)   
    
    except Exception as e:
        return f"Connection Error: {e}"


@app.route('/api/task/<int:task_id>/mark-incomplete', methods=['POST'])
def mark_task_incomplete(task_id):
    
    """Assigner marks a task back as not complete (e.g. when assignee said done but it's not)."""
    
    if 'token' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    headers = {'Authorization': f"Bearer {session['token']}", 'Content-Type': 'application/json'}
    
    try:
        r = requests.patch(f"{DJANGO_BASE_URL}/dashboard/modify/{task_id}/", json={'is_completed': False}, headers=headers)
        
        if r.status_code == 200:
            return jsonify(r.json())
       
        err = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
        return jsonify({'error': err.get('detail', r.text or 'Failed')}), r.status_code
    
    except Exception as e:  
        return jsonify({'error': str(e)}), 500
        

@app.route('/api/notify-buddy/<int:task_id>', methods=['POST'])
def notify_buddy(task_id):
    
    """Assignee notifies the assigner (buddy). Records timestamp so assigner sees notify status."""
    
    if 'token' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    headers = {'Authorization': f"Bearer {session['token']}"}
   
    try:
        r = requests.post(f"{DJANGO_BASE_URL}/dashboard/assigned-to-me/{task_id}/notify-assigner/", headers=headers)
       
        if r.status_code == 200:
            return jsonify(r.json())
       
        err = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
        return jsonify({'error': err.get('detail', r.text or 'Failed')}), r.status_code
   
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/complete-assigned-task/<int:task_id>', methods=['POST'])
def complete_assigned_task(task_id):
    
    """Assignee marks an assigned task as completed and informs the assigner."""
    
    if 'token' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    headers = {'Authorization': f"Bearer {session['token']}"}
   
    try:
        r = requests.post(f"{DJANGO_BASE_URL}/dashboard/assigned-to-me/{task_id}/complete/", headers=headers)
       
        if r.status_code == 200:
            return jsonify(r.json())
       
        err = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
        return jsonify({'error': err.get('detail', r.text or 'Failed')}), r.status_code
   
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/view_assigned_task/<int:task_id>')
def view_assigned_task(task_id):

    """View a task that was assigned to the current user (assignee)."""
    
    if 'token' not in session:
        return redirect(url_for('login'))
    
    headers = {'Authorization': f"Bearer {session['token']}"}
   
    try:
        res = requests.get(f"{DJANGO_BASE_URL}/dashboard/assigned-to-me/", headers=headers)
        
        if res.status_code != 200:
            return f"Error loading assigned tasks: {res.text}"
        
        tasks = res.json() if isinstance(res.json(), list) else []
        task = next((t for t in tasks if t.get('id') == task_id), None)
       
        if not task:
           
            return f"Assigned task {task_id} not found or no longer assigned to you.", 404
        return render_template('read_assigned_task.html', task=task)
   
    except Exception as e:
        return f"Connection Error: {e}"



@app.route('/debug-session')

def debug_session():
    return {

        "secret_key_exists": app.secret_key is not None,
        "session_token_exists": 'token' in session,
        "token_value": session.get('token')[:10] + "..." if 'token' in session else "None"

    }


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))





if __name__ == '__main__':
    app.run(port=5000, debug=True)

