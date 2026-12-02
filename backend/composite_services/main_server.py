from flask import Flask, jsonify, request, g
from flask_cors import CORS
from supabase import create_client, Client
from functools import wraps
from dotenv import load_dotenv
import os
import io
import re
import uuid
import requests
import psycopg2
import base64
from datetime import datetime, timezone
from werkzeug.utils import secure_filename

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*", "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"], "allow_headers": ["Content-Type", "Authorization"]}})

# Initialize Supabase client
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

# Initialize Supabase client with ANON key for auth operations
supabase_anon: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_ANON_KEY")
)

# Authentication helper decorator
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Allow OPTIONS requests to pass through without auth
        if request.method == 'OPTIONS':
            return f(*args, **kwargs)
        
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid authorization header'}), 401
        token = auth_header.split(' ')[1]
        try:
            user = supabase_anon.auth.get_user(token)
            return f(*args, **kwargs)
        except Exception as e:
            return jsonify({'error': 'Invalid token'}), 401
    return decorated_function

# Ordering helper: rows without a sort_order (e.g. newly added entries) keep
# their existing relative order and come first; rows with a numeric
# sort_order follow, ascending.
# Sorting happens in Python so reads keep working before the sort_order
# column exists (see backend/migrations/2026-12-01_ordering.sql).
def apply_sort_order(rows):
    rows = rows or []

    def sort_key(row):
        value = row.get('sort_order') if isinstance(row, dict) else None
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return (1, value)
        return (0, 0)

    return sorted(rows, key=sort_key)

# Archiving: rows with archived = true stay in the database and are still sent
# to a signed-in editor, but never to the public site.
# Checked in Python (row.get('archived') is True) so reads keep working before
# the column exists (see backend/migrations/2026-12-02_archive.sql): no column
# simply means nothing is archived.
ARCHIVE_MIGRATION_MESSAGE = (
    "Archiving isn't set up yet: run backend/migrations/2026-12-02_archive.sql "
    "in the Supabase SQL editor."
)

def is_archived(row):
    return isinstance(row, dict) and row.get('archived') is True

def request_is_editor():
    """True if this request carries a valid editor token (checked like require_auth).

    Never raises and never errors the request: a missing, malformed or expired
    token just means "public", so public pages still load for visitors and for
    an editor whose session ran out. The answer is remembered for the request.
    """
    cached = g.get('is_editor')
    if cached is not None:
        return cached
    result = False
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header[len('Bearer '):].strip()
        if token:
            try:
                user = supabase_anon.auth.get_user(token)
                result = bool(getattr(user, 'user', None))
            except Exception:
                result = False
    g.is_editor = result
    return result

def visible_rows(rows):
    """Drop archived rows unless the request is from the editor.

    The token is only checked when there is something to hide, so ordinary
    page loads (and everything before the migration) cost no extra auth call.
    """
    rows = rows or []
    if not any(is_archived(row) for row in rows):
        return rows
    if request_is_editor():
        return rows
    return [row for row in rows if not is_archived(row)]

def hidden_from_public(row):
    """True when a single row must look like a 404 to this request."""
    return is_archived(row) and not request_is_editor()

def read_archived_flag(data, update_data):
    """Copy "archived" from a PUT body into update_data. Returns an error message or None."""
    if not isinstance(data, dict) or 'archived' not in data:
        return None
    value = data.get('archived')
    if not isinstance(value, bool):
        return '"archived" must be true or false'
    update_data['archived'] = value
    return None

def _archive_column_missing(error):
    lowered = str(error).lower()
    return 'archived' in lowered and (
        'does not exist' in lowered or 'schema cache' in lowered or 'column' in lowered
    )

# Auth Login endpoint
@app.route('/api/auth/login', methods=['POST', 'OPTIONS'])
def login():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json() or {}
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        response = supabase_anon.auth.sign_in_with_password({'email': email, 'password': password})
        return jsonify({
            'message': 'Login successful',
            'access_token': response.session.access_token,
            'refresh_token': response.session.refresh_token,
            'user': {
                'id': response.user.id,
                'email': response.user.email
            }
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 401

# Auth Logout endpoint
@app.route('/api/auth/logout', methods=['POST', 'OPTIONS'])
@require_auth
def logout():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        supabase_anon.auth.sign_out()
        return jsonify({'message': 'Logged out successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Auth Validate endpoint
@app.route('/api/auth/validate', methods=['POST', 'OPTIONS'])
def validate_token():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'No valid authorization header'}), 401
        token = auth_header.split(' ')[1]
        user = supabase_anon.auth.get_user(token)
        if not getattr(user, 'user', None):
            return jsonify({'error': 'Invalid token'}), 401
        return jsonify({
            'valid': True,
            'user': {
                'id': user.user.id,
                'email': user.user.email
            }
        }), 200
    except Exception:
        return jsonify({'error': 'Invalid token'}), 401

# Auth Refresh endpoint
@app.route('/api/auth/refresh', methods=['POST', 'OPTIONS'])
def refresh_token():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        refresh_token = data.get('refresh_token')
        if not refresh_token:
            return jsonify({'error': 'Refresh token required'}), 400
        response = supabase_anon.auth.refresh_session(refresh_token)
        return jsonify({
            'access_token': response.session.access_token,
            'refresh_token': response.session.refresh_token
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 401

# Skills endpoint with proficiency labels resolved from prof_level table
@app.route('/api/skills', methods=['GET'])
def get_skills():
    try:
        skills_res = supabase.table('skills').select('*').execute()
        skills = skills_res.data or []

        # Attempt to fetch proficiency levels mapping from `prof_lvl`
        try:
            levels_res = supabase.table('prof_lvl').select('*').execute()
            levels = levels_res.data or []
            level_map = {}
            for lvl in levels:
                key_raw = lvl.get('id') or lvl.get('level') or lvl.get('value')
                key_str = str(key_raw).strip() if key_raw is not None else None
                label = (
                    lvl.get('level')
                    or lvl.get('label')
                    or lvl.get('name')
                    or lvl.get('level_name')
                    or key_str
                )
                if key_str:
                    level_map[key_str] = label
            # attach label
            for s in skills:
                prof_val = s.get('proficiency')
                key_lookup = str(prof_val).strip() if prof_val is not None else None
                if key_lookup and key_lookup in level_map:
                    s['proficiency_label'] = level_map.get(key_lookup)
        except Exception:
            # If mapping fails, return skills without labels
            pass

        return jsonify(apply_sort_order(visible_rows(skills))), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create new skill
@app.route('/api/skills', methods=['POST', 'OPTIONS'])
@require_auth
def create_skill():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        if not data.get('skill_name'):
            return jsonify({'error': 'skill_name is required'}), 400
        new_skill = {
            'skill_name': data.get('skill_name'),
            'proficiency': data.get('proficiency'),
            'category': data.get('category')
        }
        new_skill = {k: v for k, v in new_skill.items() if v is not None}
        response = supabase.table('skills').insert(new_skill).execute()
        return jsonify({'data': response.data, 'message': 'Skill created'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update skill
@app.route('/api/skills/<int:skill_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_skill(skill_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        update_data = {}
        for key in ['skill_name', 'proficiency', 'category']:
            if key in data:
                update_data[key] = data[key]
        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        response = supabase.table('skills').update(update_data).eq('id', skill_id).execute()
        if response.data:
            return jsonify({'data': response.data, 'message': 'Skill updated'}), 200
        return jsonify({'error': 'Skill not found'}), 404
    except Exception as e:
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete skill
@app.route('/api/skills/<int:skill_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_skill(skill_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('skills').delete().eq('id', skill_id).execute()
        if response.data:
            return jsonify({'message': 'Skill deleted'}), 200
        return jsonify({'error': 'Skill not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Education endpoint
@app.route('/api/education', methods=['GET'])
def get_education():
    try:
        response = supabase.table('education').select('*').order('start_date', desc=True).execute()
        return jsonify(apply_sort_order(visible_rows(response.data))), 200
    except Exception as e:
        print(f"GET education error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# Create new education
@app.route('/api/education', methods=['POST', 'OPTIONS'])
@require_auth
def create_education():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        # Handle both JSON and form-data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        new_item = {
            'institute_name': data.get('institute_name'),
            'certification': data.get('certification'),
            'start_date': (None if data.get('start_date') == '' else data.get('start_date')),
            'finish_date': (None if data.get('finish_date') == '' else data.get('finish_date'))
        }
        
        # Handle logo upload
        logo_file = request.files.get('organisation_logo') if request.files else None
        if logo_file:
            content = logo_file.read() or b''
            if len(content) > 2 * 1024 * 1024:  # 2 MB max
                return jsonify({'error': 'Logo too large (max 2 MB)'}), 413
            new_item['organisation_logo'] = base64.b64encode(content).decode('utf-8')
        
        new_item = {k: v for k, v in new_item.items() if v is not None}
        response = supabase.table('education').insert(new_item).execute()
        return jsonify({'data': response.data, 'message': 'Education created'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update education
@app.route('/api/education/<int:edu_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_education(edu_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        print(f"=== UPDATE EDUCATION {edu_id} ===")
        # Prefer JSON when provided; otherwise fall back to form fields
        data = request.get_json(silent=True) or request.form.to_dict() or {}
        print(f"Data received: {data}")
        
        update_data = {}
        for key in ['institute_name', 'certification', 'start_date', 'finish_date']:
            if key in data:
                # Convert empty strings to None for date fields
                value = data[key]
                if key in ['start_date', 'finish_date'] and value == '':
                    value = None
                update_data[key] = value
        
        # Handle logo upload
        logo_file = request.files.get('organisation_logo') if request.files else None
        print(f"Logo file: {logo_file}")
        if logo_file:
            content = logo_file.read() or b''
            print(f"Logo size: {len(content)} bytes")
            if len(content) > 2 * 1024 * 1024:  # 2 MB max
                return jsonify({'error': 'Logo too large (max 2 MB)'}), 413
            # Store as base64 since column is TEXT type
            update_data['organisation_logo'] = base64.b64encode(content).decode('utf-8')

        # JSON only: a form field is a string, which read_archived_flag rejects
        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400

        print(f"Update data keys: {list(update_data.keys())}")
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        
        # Update all fields including logo using table API (logo is now base64 TEXT)
        response = supabase.table('education').update(update_data).eq('id', edu_id).execute()
        if not response.data:
            return jsonify({'error': 'Education not found'}), 404
        
        return jsonify({'data': response.data, 'message': 'Education updated'}), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"Update education error: {str(e)}")
        print(f"Traceback:\n{tb}")
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete education
@app.route('/api/education/<int:edu_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_education(edu_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('education').delete().eq('id', edu_id).execute()
        if response.data:
            return jsonify({'message': 'Education deleted'}), 200
        return jsonify({'error': 'Education not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Work experience endpoint
@app.route('/api/work', methods=['GET'])
def get_work():
    try:
        response = supabase.table('work_experience').select('*').order('start_date', desc=True).execute()
        return jsonify(apply_sort_order(visible_rows(response.data))), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create new work experience
@app.route('/api/work', methods=['POST', 'OPTIONS'])
@require_auth
def create_work():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        # Handle both JSON and form-data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        new_item = {
            'company_name': data.get('company_name'),
            'role': data.get('role'),
            'start_date': (None if data.get('start_date') == '' else data.get('start_date')),
            'end_date': (None if data.get('end_date') == '' else data.get('end_date')),
            'description': data.get('description')
        }
        
        # Handle logo upload
        logo_file = request.files.get('organisation_logo') if request.files else None
        if logo_file:
            content = logo_file.read() or b''
            if len(content) > 2 * 1024 * 1024:  # 2 MB max
                return jsonify({'error': 'Logo too large (max 2 MB)'}), 413
            new_item['organization_logo'] = base64.b64encode(content).decode('utf-8')
        
        new_item = {k: v for k, v in new_item.items() if v is not None}
        response = supabase.table('work_experience').insert(new_item).execute()
        return jsonify({'data': response.data, 'message': 'Work experience created'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update work experience
@app.route('/api/work/<int:work_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_work(work_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        # Handle both JSON and form-data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        update_data = {}
        for key in ['company_name', 'role', 'start_date', 'end_date', 'description']:
            if key in data:
                value = data[key]
                if key in ['start_date', 'end_date'] and value == '':
                    value = None
                update_data[key] = value
        
        # Handle logo upload
        logo_file = request.files.get('organisation_logo') if request.files else None
        if logo_file:
            content = logo_file.read() or b''
            if len(content) > 2 * 1024 * 1024:  # 2 MB max
                return jsonify({'error': 'Logo too large (max 2 MB)'}), 413
            update_data['organization_logo'] = base64.b64encode(content).decode('utf-8')

        # JSON only: a form field is a string, which read_archived_flag rejects
        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400

        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        response = supabase.table('work_experience').update(update_data).eq('id', work_id).execute()
        if response.data:
            return jsonify({'data': response.data, 'message': 'Work experience updated'}), 200
        return jsonify({'error': 'Work experience not found'}), 404
    except Exception as e:
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete work experience
@app.route('/api/work/<int:work_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_work(work_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('work_experience').delete().eq('id', work_id).execute()
        if response.data:
            return jsonify({'message': 'Work experience deleted'}), 200
        return jsonify({'error': 'Work experience not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Upload organization logo for work experience
@app.route('/api/work/<int:work_id>/logo', methods=['POST', 'OPTIONS'])
@require_auth
def upload_work_logo(work_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        MAX_BYTES = 2 * 1024 * 1024  # 2 MB for logos
        clear_flag = request.form.get('clear')
        uploaded = request.files.get('logo') if request.files else None

        if clear_flag and clear_flag.lower() == 'true':
            response = supabase.table('work_experience').update({'organization_logo': None}).eq('id', work_id).execute()
            if response.data:
                return jsonify({'message': 'Logo cleared'}), 200
            return jsonify({'error': 'Work experience not found'}), 404

        if not uploaded:
            return jsonify({'error': 'No logo file provided'}), 400

        content = uploaded.read() or b''
        if len(content) > MAX_BYTES:
            return jsonify({'error': 'Logo too large (max 2 MB)'}), 413
        
        base64_value = base64.b64encode(content).decode('utf-8')
        response = supabase.table('work_experience').update({'organization_logo': base64_value}).eq('id', work_id).execute()
        if response.data:
            return jsonify({'message': 'Logo uploaded', 'size_bytes': len(content)}), 200
        return jsonify({'error': 'Work experience not found'}), 404
    except Exception as e:
        return jsonify({'error': f'Logo upload failed: {str(e)}'}), 500

# Download work organization logo
@app.route('/api/work/<int:work_id>/logo', methods=['GET'])
def get_work_logo(work_id):
    try:
        from flask import send_file
        import io
        
        # '*' (not just the logo) so the archived flag is read once the column exists
        response = supabase.table('work_experience').select('*').eq('id', work_id).execute()
        if not response.data or hidden_from_public(response.data[0]):
            return jsonify({'error': 'Work experience not found'}), 404
        
        logo_data = response.data[0].get('organization_logo')
        if not logo_data:
            return jsonify({'error': 'No logo found'}), 404
        
        # Convert base64 to bytes (handle legacy hex format too)
        base64_str = logo_data
        if base64_str.startswith('\\x'):  # Legacy hex format
            hex_str = base64_str[2:]
            file_bytes = bytes.fromhex(hex_str)
        else:
            # Base64 format (current)
            file_bytes = base64.b64decode(base64_str)
        
        # Detect image type
        mimetype = 'image/png'
        if file_bytes.startswith(b'\xff\xd8\xff'):
            mimetype = 'image/jpeg'
        elif file_bytes.startswith(b'GIF'):
            mimetype = 'image/gif'
        elif file_bytes.startswith(b'<svg'):
            mimetype = 'image/svg+xml'
        
        return send_file(io.BytesIO(file_bytes), mimetype=mimetype)
    except Exception as e:
        return jsonify({'error': f'Logo retrieval failed: {str(e)}'}), 500

# Community service endpoint
@app.route('/api/community', methods=['GET'])
def get_community():
    try:
        response = supabase.table('community_service').select('*').execute()
        return jsonify(apply_sort_order(visible_rows(response.data))), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create new community service
@app.route('/api/community', methods=['POST', 'OPTIONS'])
@require_auth
def create_community():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        # Column is programme_name; accept legacy "organization" as an alias.
        programme_name = data.get('programme_name')
        if programme_name is None:
            programme_name = data.get('organization')
        new_item = {
            'programme_name': programme_name,
            'role': data.get('role'),
            'start_date': (None if data.get('start_date') == '' else data.get('start_date')),
            'end_date': (None if data.get('end_date') == '' else data.get('end_date')),
            'description': data.get('description')
        }
        new_item = {k: v for k, v in new_item.items() if v is not None}
        response = supabase.table('community_service').insert(new_item).execute()
        return jsonify({'data': response.data, 'message': 'Community service created'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update community service
@app.route('/api/community/<int:comm_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_community(comm_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        update_data = {}
        for key in ['programme_name', 'role', 'start_date', 'end_date', 'description']:
            if key in data:
                value = data[key]
                if key in ['start_date', 'end_date'] and value == '':
                    value = None
                update_data[key] = value
        # Legacy alias: "organization" maps to the programme_name column.
        if 'programme_name' not in update_data and 'organization' in data:
            update_data['programme_name'] = data['organization']
        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        response = supabase.table('community_service').update(update_data).eq('id', comm_id).execute()
        if response.data:
            return jsonify({'data': response.data, 'message': 'Community service updated'}), 200
        return jsonify({'error': 'Community service not found'}), 404
    except Exception as e:
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete community service
@app.route('/api/community/<int:comm_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_community(comm_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('community_service').delete().eq('id', comm_id).execute()
        if response.data:
            return jsonify({'message': 'Community service deleted'}), 200
        return jsonify({'error': 'Community service not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Upload files to community service
@app.route('/api/community/<int:comm_id>/files', methods=['POST', 'OPTIONS'])
@require_auth
def upload_community_files(comm_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file
        uploaded_files = []
        if request.files:
            uploaded_files.extend(request.files.getlist('files'))
            uploaded_files.extend(request.files.getlist('files[]'))
            single_file = request.files.get('file')
            if single_file:
                uploaded_files.append(single_file)
            if not uploaded_files:
                uploaded_files.extend(list(request.files.values()))

        if not uploaded_files:
            return jsonify({'error': 'No files provided'}), 400

        base64_values = []
        total_size = 0
        
        for uploaded in uploaded_files:
            content = uploaded.read() or b''
            if len(content) > MAX_BYTES:
                return jsonify({'error': f'File {uploaded.filename} too large (max 10 MB per file)'}), 413
            total_size += len(content)
            base64_value = base64.b64encode(content).decode('utf-8')
            base64_values.append(base64_value)
        
        store_value = base64_values if len(base64_values) > 1 else base64_values[0]

        response = supabase.table('community_service').update({'project_files': store_value}).eq('id', comm_id).execute()
        if response.data:
            return jsonify({
                'message': f'{len(base64_values)} file(s) uploaded', 
                'file_count': len(base64_values),
                'total_size_bytes': total_size
            }), 200
        return jsonify({'error': 'Community service not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Download community file
@app.route('/api/community/<int:comm_id>/files/<int:file_index>', methods=['GET'])
def download_community_file(comm_id, file_index):
    try:
        from flask import send_file
        # '*' (not just the files) so the archived flag is read once the column exists
        response = supabase.table('community_service').select('*').eq('id', comm_id).execute()
        if not response.data or hidden_from_public(response.data[0]):
            return jsonify({'error': 'Community service not found'}), 404

        files = response.data[0].get('project_files')
        if not files:
            return jsonify({'error': 'No files found'}), 404
        
        # Handle single file or array
        if isinstance(files, str):
            base64_str = files
        elif isinstance(files, list):
            if file_index >= len(files):
                return jsonify({'error': 'File index out of range'}), 404
            base64_str = files[file_index]
        else:
            return jsonify({'error': 'Invalid file data'}), 500
        
        # Decode base64
        file_bytes = base64.b64decode(base64_str)
        
        return send_file(
            io.BytesIO(file_bytes),
            mimetype='application/octet-stream',
            as_attachment=True,
            download_name=f'community_{comm_id}_file_{file_index}'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Delete community file
@app.route('/api/community/<int:comm_id>/files/<int:file_index>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_community_file(comm_id, file_index):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('community_service').select('project_files').eq('id', comm_id).execute()
        if not response.data:
            return jsonify({'error': 'Community service not found'}), 404
        
        current_files = response.data[0].get('project_files')
        if isinstance(current_files, list):
            base64_values = current_files
        elif isinstance(current_files, str):
            base64_values = [current_files] if current_files else []
        else:
            base64_values = []
        
        if 0 <= file_index < len(base64_values):
            base64_values.pop(file_index)
        
        new_value = base64_values if len(base64_values) > 1 else (base64_values[0] if base64_values else None)
        upd = supabase.table('community_service').update({'project_files': new_value}).eq('id', comm_id).execute()
        if upd.data:
            return jsonify({'message': 'File deleted'}), 200
        return jsonify({'error': 'Failed to update'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Projects/Other information endpoint
@app.route('/api/projects', methods=['GET'])
def get_projects():
    try:
        response = supabase.table('other_information').select('*').execute()
        return jsonify(apply_sort_order(visible_rows(response.data))), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create new project
@app.route('/api/projects', methods=['POST', 'OPTIONS'])
@require_auth
def create_project():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        new_item = {
            'project_name': data.get('project_name'),
            'description': data.get('description'),
            'takeaways': data.get('takeaways'),
            'skills_applied': data.get('skills_applied'),
            'start_date': (None if data.get('start_date') == '' else data.get('start_date')),
            'end_date': (None if data.get('end_date') == '' else data.get('end_date')),
            'video_demo': data.get('video_demo'),
            'technologies': data.get('technologies'),
            'url': data.get('url')
        }
        new_item = {k: v for k, v in new_item.items() if v is not None}
        response = supabase.table('other_information').insert(new_item).execute()
        return jsonify({'data': response.data, 'message': 'Project created'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update project
@app.route('/api/projects/<int:proj_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_project(proj_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        update_data = {}
        for key in ['project_name', 'description', 'takeaways', 'skills_applied', 'start_date', 'end_date', 'video_demo', 'technologies', 'url']:
            if key in data:
                value = data[key]
                if key in ['start_date', 'end_date'] and value == '':
                    value = None
                update_data[key] = value
        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400
        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400
        response = supabase.table('other_information').update(update_data).eq('id', proj_id).execute()
        if response.data:
            return jsonify({'data': response.data, 'message': 'Project updated'}), 200
        return jsonify({'error': 'Project not found'}), 404
    except Exception as e:
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete project
@app.route('/api/projects/<int:proj_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_project(proj_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('other_information').delete().eq('id', proj_id).execute()
        if response.data:
            return jsonify({'message': 'Project deleted'}), 200
        return jsonify({'error': 'Project not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Upload files to project
@app.route('/api/projects/<int:proj_id>/files', methods=['POST', 'OPTIONS'])
@require_auth
def upload_project_files(proj_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file
        uploaded_files = []
        if request.files:
            uploaded_files.extend(request.files.getlist('files'))
            uploaded_files.extend(request.files.getlist('files[]'))
            single_file = request.files.get('file')
            if single_file:
                uploaded_files.append(single_file)
            if not uploaded_files:
                uploaded_files.extend(list(request.files.values()))

        if not uploaded_files:
            return jsonify({'error': 'No files provided'}), 400

        base64_values = []
        total_size = 0
        
        for uploaded in uploaded_files:
            content = uploaded.read() or b''
            if len(content) > MAX_BYTES:
                return jsonify({'error': f'File {uploaded.filename} too large (max 10 MB per file)'}), 413
            total_size += len(content)
            base64_value = base64.b64encode(content).decode('utf-8')
            base64_values.append(base64_value)
        
        store_value = base64_values if len(base64_values) > 1 else base64_values[0]

        response = supabase.table('other_information').update({'project_files': store_value}).eq('id', proj_id).execute()
        if response.data:
            return jsonify({
                'message': f'{len(base64_values)} file(s) uploaded', 
                'file_count': len(base64_values),
                'total_size_bytes': total_size
            }), 200
        return jsonify({'error': 'Project not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Download project file
@app.route('/api/projects/<int:proj_id>/files/<int:file_index>', methods=['GET'])
def download_project_file(proj_id, file_index):
    try:
        from flask import send_file
        # '*' (not just the files) so the archived flag is read once the column exists
        response = supabase.table('other_information').select('*').eq('id', proj_id).execute()
        if not response.data or hidden_from_public(response.data[0]):
            return jsonify({'error': 'Project not found'}), 404

        files = response.data[0].get('project_files')
        if not files:
            return jsonify({'error': 'No files found'}), 404
        
        # Handle single file or array
        if isinstance(files, str):
            base64_str = files
        elif isinstance(files, list):
            if file_index >= len(files):
                return jsonify({'error': 'File index out of range'}), 404
            base64_str = files[file_index]
        else:
            return jsonify({'error': 'Invalid file data'}), 500
        
        # Decode base64
        file_bytes = base64.b64decode(base64_str)
        
        return send_file(
            io.BytesIO(file_bytes),
            mimetype='application/octet-stream',
            as_attachment=True,
            download_name=f'project_{proj_id}_file_{file_index}'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Delete project file
@app.route('/api/projects/<int:proj_id>/files/<int:file_index>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_project_file(proj_id, file_index):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('other_information').select('project_files').eq('id', proj_id).execute()
        if not response.data:
            return jsonify({'error': 'Project not found'}), 404
        
        current_files = response.data[0].get('project_files')
        if isinstance(current_files, list):
            base64_values = current_files
        elif isinstance(current_files, str):
            base64_values = [current_files] if current_files else []
        else:
            base64_values = []
        
        if 0 <= file_index < len(base64_values):
            base64_values.pop(file_index)
        
        new_value = base64_values if len(base64_values) > 1 else (base64_values[0] if base64_values else None)
        upd = supabase.table('other_information').update({'project_files': new_value}).eq('id', proj_id).execute()
        if upd.data:
            return jsonify({'message': 'File deleted'}), 200
        return jsonify({'error': 'Failed to update'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# A reflection (e_portfolio row) can be attached to one project / experience
# entry. Stored as "<collection>:<id>" in e_portfolio.linked_entry, e.g. "work:6".
# Needs backend/migrations/2026-12-02_reflection_links.sql.
LINKABLE_COLLECTIONS = ('work', 'community', 'projects')

def normalize_linked_entry(value):
    """Return (clean_value, error). '' / None -> (None, None) = not linked."""
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, 'linked_entry must be a string like "work:6"'
    value = value.strip()
    if value == '':
        return None, None
    collection, sep, raw_id = value.partition(':')
    if not sep or collection not in LINKABLE_COLLECTIONS or not (raw_id.isascii() and raw_id.isdigit()):
        return None, 'linked_entry must look like "work:6", "community:3" or "projects:2"'
    return f'{collection}:{int(raw_id)}', None

LINK_MIGRATION_MESSAGE = (
    "Linking reflections isn't set up yet: run backend/migrations/2026-12-02_reflection_links.sql "
    "in the Supabase SQL editor."
)

def _link_column_missing(error):
    lowered = str(error).lower()
    return 'linked_entry' in lowered and (
        'does not exist' in lowered or 'schema cache' in lowered or 'column' in lowered
    )

# E-Portfolio activities endpoint
@app.route('/api/e-portfolio', methods=['GET'])
def get_e_portfolio():
    try:
        response = supabase.table('e_portfolio').select('*').execute()
        return jsonify(apply_sort_order(visible_rows(response.data))), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get single e-portfolio activity by ID
@app.route('/api/e-portfolio/<int:item_id>', methods=['GET'])
def get_e_portfolio_item(item_id):
    try:
        response = supabase.table('e_portfolio').select('*').eq('id', item_id).execute()
        if response.data and not hidden_from_public(response.data[0]):
            return jsonify(response.data[0]), 200
        return jsonify({'error': 'E-portfolio activity not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create new e-portfolio activity
@app.route('/api/e-portfolio', methods=['POST', 'OPTIONS'])
@require_auth
def create_e_portfolio():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        if not data.get('activity_name'):
            return jsonify({'error': 'activity_name is required'}), 400

        new_item = {
            'activity_name': data.get('activity_name'),
            'activity_type': data.get('activity_type'),
            'start_date': (None if data.get('start_date') == '' else data.get('start_date')),
            'finish_date': (None if data.get('finish_date') == '' else data.get('finish_date')),
            'organisation_module': data.get('organisation_module'),
            'description': data.get('description'),
            'what_i_did': data.get('what_i_did'),
            'skills_tools_acquired': data.get('skills_tools_acquired'),
            'takeaways': data.get('takeaways'),
            'artefacts_evidence_files': data.get('artefacts_evidence_files'),
            'artefacts_evidence_links_texts': data.get('artefacts_evidence_links_texts'),
            'relevance_career': data.get('relevance_career')
        }
        # Remove None values
        new_item = {k: v for k, v in new_item.items() if v is not None}

        # Only sent by the new editor, so older clients keep working before the migration runs
        if 'linked_entry' in data:
            linked, link_error = normalize_linked_entry(data.get('linked_entry'))
            if link_error:
                return jsonify({'error': link_error}), 400
            if linked is not None:
                new_item['linked_entry'] = linked

        response = supabase.table('e_portfolio').insert(new_item).execute()
        return jsonify({'data': response.data, 'message': 'E-portfolio activity created'}), 201
    except Exception as e:
        if _link_column_missing(e):
            return jsonify({'error': LINK_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Update e-portfolio activity
@app.route('/api/e-portfolio/<int:item_id>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_e_portfolio(item_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        allowed_fields = [
            'activity_name', 'activity_type', 'start_date', 'finish_date',
            'organisation_module', 'description', 'what_i_did',
            'skills_tools_acquired', 'takeaways', 'artefacts_evidence_files',
            'artefacts_evidence_links_texts', 'relevance_career'
        ]
        update_data = {}
        for key in allowed_fields:
            if key in data:
                value = data[key]
                if key in ['start_date', 'finish_date'] and value == '':
                    value = None
                update_data[key] = value

        if 'linked_entry' in data:
            linked, link_error = normalize_linked_entry(data.get('linked_entry'))
            if link_error:
                return jsonify({'error': link_error}), 400
            update_data['linked_entry'] = linked  # None clears the link

        archive_error = read_archived_flag(data, update_data)
        if archive_error:
            return jsonify({'error': archive_error}), 400

        if not update_data:
            return jsonify({'error': 'No fields to update'}), 400

        response = supabase.table('e_portfolio').update(update_data).eq('id', item_id).execute()
        if response.data:
            return jsonify({'data': response.data, 'message': 'E-portfolio activity updated'}), 200
        return jsonify({'error': 'E-portfolio activity not found'}), 404
    except Exception as e:
        if _link_column_missing(e):
            return jsonify({'error': LINK_MIGRATION_MESSAGE}), 409
        if _archive_column_missing(e):
            return jsonify({'error': ARCHIVE_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Delete e-portfolio activity
@app.route('/api/e-portfolio/<int:item_id>', methods=['DELETE', 'OPTIONS'])
@require_auth
def delete_e_portfolio(item_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        response = supabase.table('e_portfolio').delete().eq('id', item_id).execute()
        if response.data:
            return jsonify({'message': 'E-portfolio activity deleted'}), 200
        return jsonify({'error': 'E-portfolio activity not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Download e-portfolio evidence file
@app.route('/api/e-portfolio/<int:item_id>/download/<int:file_index>', methods=['GET'])
def download_e_portfolio_file(item_id, file_index=0):
    try:
        from flask import send_file
        import io
        
        # '*' (not just the files) so the archived flag is read once the column exists
        response = supabase.table('e_portfolio').select('*').eq('id', item_id).execute()
        if not response.data or hidden_from_public(response.data[0]):
            return jsonify({'error': 'E-portfolio activity not found'}), 404
        
        files_data = response.data[0].get('artefacts_evidence_files')
        if not files_data:
            return jsonify({'error': 'No evidence files found'}), 404
        
        # Handle both single file (string) and multiple files (array)
        if isinstance(files_data, str):
            files_list = [files_data]
        elif isinstance(files_data, list):
            files_list = files_data
        else:
            return jsonify({'error': 'Invalid file data format'}), 500
        
        if file_index >= len(files_list):
            return jsonify({'error': 'File index out of range'}), 404
        
        hex_str = files_list[file_index]
        if hex_str.startswith('\\x'):
            hex_str = hex_str[2:]
        
        file_bytes = bytes.fromhex(hex_str)
        return send_file(
            io.BytesIO(file_bytes),
            as_attachment=True,
            download_name=f'evidence_{item_id}_{file_index}',
            mimetype='application/octet-stream'
        )
    except Exception as e:
        return jsonify({'error': f'Download failed: {str(e)}'}), 500

# Preview e-portfolio evidence file
@app.route('/api/e-portfolio/<int:item_id>/preview/<int:file_index>', methods=['GET'])
def preview_e_portfolio_file(item_id, file_index=0):
    try:
        from flask import send_file
        import io
        
        # '*' (not just the files) so the archived flag is read once the column exists
        response = supabase.table('e_portfolio').select('*').eq('id', item_id).execute()
        if not response.data or hidden_from_public(response.data[0]):
            return jsonify({'error': 'E-portfolio activity not found'}), 404
        
        files_data = response.data[0].get('artefacts_evidence_files')
        if not files_data:
            return jsonify({'error': 'No evidence files found'}), 404
        
        # Handle both single file (string) and multiple files (array)
        if isinstance(files_data, str):
            files_list = [files_data]
        elif isinstance(files_data, list):
            files_list = files_data
        else:
            return jsonify({'error': 'Invalid file data format'}), 500
        
        if file_index >= len(files_list):
            return jsonify({'error': 'File index out of range'}), 404
        
        hex_str = files_list[file_index]
        if hex_str.startswith('\\x'):
            hex_str = hex_str[2:]
        
        file_bytes = bytes.fromhex(hex_str)
        
        # Try to detect mime type based on file signature
        mimetype = 'application/octet-stream'
        if file_bytes.startswith(b'%PDF'):
            mimetype = 'application/pdf'
        elif file_bytes.startswith(b'\x89PNG'):
            mimetype = 'image/png'
        elif file_bytes.startswith(b'\xff\xd8\xff'):
            mimetype = 'image/jpeg'
        elif file_bytes.startswith(b'GIF'):
            mimetype = 'image/gif'
        
        return send_file(
            io.BytesIO(file_bytes),
            mimetype=mimetype
        )
    except Exception as e:
        return jsonify({'error': f'Preview failed: {str(e)}'}), 500

# Upload artefact file (stores as hex string in artefacts_evidence_files)
@app.route('/api/e-portfolio/<int:item_id>/upload', methods=['POST', 'OPTIONS'])
@require_auth
def upload_e_portfolio_file(item_id):
    if request.method == 'OPTIONS':
        return '', 204
    try:
        # Optional max size guard (10 MB per file)
        MAX_BYTES = 10 * 1024 * 1024
        # Allow clearing existing file with clear=true and no file
        clear_flag = request.form.get('clear')

        # Collect files from the common field names used by browsers/clients
        uploaded_files = []
        if request.files:
            # files (array)
            uploaded_files.extend(request.files.getlist('files'))
            uploaded_files.extend(request.files.getlist('files[]'))
            # file (single)
            single_file = request.files.get('file')
            if single_file:
                uploaded_files.append(single_file)
            # Fallback: if above are empty, grab any remaining files
            if not uploaded_files:
                uploaded_files.extend(list(request.files.values()))

        if clear_flag and clear_flag.lower() == 'true':
            response = supabase.table('e_portfolio').update({'artefacts_evidence_files': None}).eq('id', item_id).execute()
            if response.data:
                return jsonify({'message': 'Files cleared'}), 200
            return jsonify({'error': 'E-portfolio activity not found'}), 404

        if not uploaded_files:
            return jsonify({'error': 'No files provided'}), 400

        base64_values = []
        total_size = 0
        
        for uploaded in uploaded_files:
            content = uploaded.read() or b''
            if len(content) > MAX_BYTES:
                return jsonify({'error': f'File {uploaded.filename} too large (max 10 MB per file)'}), 413
            total_size += len(content)
            base64_value = base64.b64encode(content).decode('utf-8')
            base64_values.append(base64_value)
        
        # Store as array if multiple files, single string if one file
        store_value = base64_values if len(base64_values) > 1 else base64_values[0]

        try:
            response = supabase.table('e_portfolio').update({'artefacts_evidence_files': store_value}).eq('id', item_id).execute()
            if getattr(response, 'error', None):
                raise Exception(str(response.error))
            if response.data:
                return jsonify({
                    'message': f'{len(base64_values)} file(s) uploaded', 
                    'file_count': len(base64_values),
                    'total_size_bytes': total_size
                }), 200
            # No data returned counts as not found
            raise Exception('PGRST204: artefacts_evidence_files not available or record missing')
        except Exception as update_err:
            # If the column is missing in schema cache (PGRST204) or not present, fall back to storage URLs
            err_msg = str(update_err)
            if 'PGRST204' not in err_msg and 'artefacts_evidence_files' not in err_msg and 'schema cache' not in err_msg:
                # If it's a genuine missing record, surface it
                if 'not found' in err_msg.lower():
                    return jsonify({'error': 'E-portfolio activity not found'}), 404
                # Otherwise bubble up as server error
                return jsonify({'error': f'Upload failed: {err_msg}'}), 500

            try:
                bucket_name = 'eportfolio-evidence'
                try:
                    supabase.storage.create_bucket(bucket_name)
                except Exception as create_err:
                    # ignore if already exists
                    if '409' not in str(create_err) and 'exists' not in str(create_err).lower():
                        raise

                public_urls = []
                for uploaded, content in zip(uploaded_files, [base64.b64decode(b) if not b.startswith('\\x') else bytes.fromhex(b[2:]) for b in base64_values]):
                    filename = secure_filename(uploaded.filename or 'evidence')
                    path = f"{item_id}/{uuid.uuid4().hex}_{filename}"
                    mime = uploaded.mimetype or 'application/octet-stream'
                    supabase.storage.from_(bucket_name).upload(path, content, {'contentType': mime})
                    public_url_resp = supabase.storage.from_(bucket_name).get_public_url(path)
                    public_url = public_url_resp.get('publicURL') if isinstance(public_url_resp, dict) else public_url_resp
                    public_urls.append(public_url)

                # Append to the existing evidence links instead of replacing them
                existing_resp = supabase.table('e_portfolio').select('artefacts_evidence_links_texts').eq('id', item_id).execute()
                existing_rows = existing_resp.data or []
                existing_links = ((existing_rows[0] or {}).get('artefacts_evidence_links_texts') if existing_rows else None) or ''
                link_payload = '\n'.join([s for s in [existing_links.rstrip()] + public_urls if s])
                link_update = supabase.table('e_portfolio').update({'artefacts_evidence_links_texts': link_payload}).eq('id', item_id).execute()
                if getattr(link_update, 'error', None):
                    raise Exception(str(link_update.error))
                if link_update.data:
                    return jsonify({
                        'message': 'File stored in bucket (column missing fallback)',
                        'storage_urls': public_urls,
                        'file_count': len(public_urls),
                        'total_size_bytes': total_size
                    }), 200
                return jsonify({'error': 'E-portfolio activity not found'}), 404
            except Exception as fallback_err:
                return jsonify({'error': f'Upload fallback failed: {str(fallback_err)}'}), 500
    except Exception as e:
        # Provide clearer server-side error context
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

# List evidence files (bytea + storage URLs)
@app.route('/api/e-portfolio/<int:item_id>/files', methods=['GET'])
def list_eportfolio_files(item_id):
    try:
        # '*' (not just the files) so the archived flag is read once the column exists
        resp = supabase.table('e_portfolio').select('*').eq('id', item_id).execute()
        if not resp.data or hidden_from_public(resp.data[0]):
            return jsonify({'error': 'E-portfolio activity not found'}), 404
        row = resp.data[0]
        files_field = row.get('artefacts_evidence_files')
        links_field = row.get('artefacts_evidence_links_texts') or ''
        items = []
        # Bytea files
        if isinstance(files_field, str) and files_field:
            items.append({'source': 'bytea', 'index': 0})
        elif isinstance(files_field, list):
            for idx in range(len(files_field)):
                items.append({'source': 'bytea', 'index': idx})
        # Storage/public URLs (split by newline)
        for url in [u.strip() for u in str(links_field).split('\n') if u.strip()]:
            items.append({'source': 'url', 'url': url})
        return jsonify({'items': items}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Delete a single evidence file
@app.route('/api/e-portfolio/<int:item_id>/files/<int:file_index>', methods=['DELETE'])
@require_auth
def delete_eportfolio_file(item_id, file_index):
    try:
        source = request.args.get('source', 'bytea')
        # Load current row
        resp = supabase.table('e_portfolio').select('artefacts_evidence_files, artefacts_evidence_links_texts').eq('id', item_id).execute()
        if not resp.data:
            return jsonify({'error': 'E-portfolio activity not found'}), 404
        row = resp.data[0]

        if source == 'bytea':
            files_field = row.get('artefacts_evidence_files')
            if isinstance(files_field, str):
                if file_index != 0:
                    return jsonify({'error': 'Index out of range'}), 400
                new_value = None
            elif isinstance(files_field, list):
                if file_index < 0 or file_index >= len(files_field):
                    return jsonify({'error': 'Index out of range'}), 400
                new_list = files_field[:file_index] + files_field[file_index+1:]
                new_value = new_list if new_list else None
            else:
                return jsonify({'error': 'No bytea files'}), 404

            upd = supabase.table('e_portfolio').update({'artefacts_evidence_files': new_value}).eq('id', item_id).execute()
            if upd.data:
                return jsonify({'message': 'File removed'}), 200
            return jsonify({'error': 'Update failed'}), 500

        elif source == 'url':
            # URL-based removal
            links_field = row.get('artefacts_evidence_links_texts') or ''
            urls = [u.strip() for u in str(links_field).split('\n') if u.strip()]
            if file_index < 0 or file_index >= len(urls):
                return jsonify({'error': 'Index out of range'}), 400
            url_to_remove = urls[file_index]
            # Try to delete from bucket if this is a public storage URL
            try:
                # Expected format: .../storage/v1/object/public/<bucket>/<path>
                marker = '/storage/v1/object/public/'
                if marker in url_to_remove:
                    tail = url_to_remove.split(marker, 1)[1]
                    bucket, path = tail.split('/', 1)
                    supabase.storage.from_(bucket).remove([path])
            except Exception as storage_err:
                # Log but don't fail if storage cleanup fails
                print(f"Storage cleanup warning: {storage_err}")
            new_urls = urls[:file_index] + urls[file_index+1:]
            new_links = '\n'.join(new_urls) if new_urls else None
            upd = supabase.table('e_portfolio').update({'artefacts_evidence_links_texts': new_links}).eq('id', item_id).execute()
            if upd.data:
                return jsonify({'message': 'Link removed'}), 200
            return jsonify({'error': 'Update failed'}), 500
        else:
            return jsonify({'error': 'Invalid source parameter'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Proficiency levels endpoint (for Skills dropdown)
@app.route('/api/prof-levels', methods=['GET'])
def get_prof_levels():
    try:
        # Table name: prof_lvl with columns id (varchar/int) and level (text)
        response = supabase.table('prof_lvl').select('*').execute()
        return jsonify(response.data), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Collection name (as used in API paths) -> Supabase table
ORDER_TABLES = {
    'work': 'work_experience',
    'community': 'community_service',
    'projects': 'other_information',
    'e-portfolio': 'e_portfolio',
    'education': 'education',
    'skills': 'skills'
}
ORDER_MAX_ITEMS = 500
ORDER_MIGRATION_MESSAGE = (
    "Ordering isn't set up yet: run backend/migrations/2026-12-01_ordering.sql "
    "in the Supabase SQL editor."
)

def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)

def _is_missing_sort_order_column(error):
    code = str(getattr(error, 'code', '') or '')
    message = str(getattr(error, 'message', '') or '') + ' ' + str(error)
    if code in ('42703', 'PGRST204'):
        return True
    lowered = message.lower()
    return 'sort_order' in lowered and (
        'does not exist' in lowered or 'schema cache' in lowered or 'column' in lowered
    )

# Save display order for a collection (editor drag-and-drop)
@app.route('/api/order/<collection>', methods=['PUT', 'OPTIONS'])
@require_auth
def update_order(collection):
    if request.method == 'OPTIONS':
        return '', 204
    table = ORDER_TABLES.get(collection)
    if not table:
        return jsonify({'error': f'Unknown collection: {collection}'}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        return jsonify({'error': 'Body must be {"items": [{"id": <int>, "sort_order": <int>}, ...]}'}), 400
    items = data['items']
    if len(items) > ORDER_MAX_ITEMS:
        return jsonify({'error': f'Too many items (max {ORDER_MAX_ITEMS})'}), 400

    seen_ids = set()
    for item in items:
        if not isinstance(item, dict):
            return jsonify({'error': 'Each item must be an object with id and sort_order'}), 400
        item_id = item.get('id')
        sort_order = item.get('sort_order')
        if not _is_int(item_id) or not _is_int(sort_order):
            return jsonify({'error': 'Each item needs an integer id and an integer sort_order'}), 400
        if not (-2147483648 <= sort_order <= 2147483647):
            return jsonify({'error': 'sort_order is out of range'}), 400
        if item_id in seen_ids:
            return jsonify({'error': f'Duplicate id: {item_id}'}), 400
        seen_ids.add(item_id)

    updated = 0
    try:
        for item in items:
            response = supabase.table(table).update({'sort_order': item['sort_order']}).eq('id', item['id']).execute()
            if response.data:
                updated += 1
        return jsonify({'updated': updated}), 200
    except Exception as e:
        if _is_missing_sort_order_column(e):
            return jsonify({'error': ORDER_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# ── Profile photo (hero avatar) ──────────────────────────────────────────────
# Stored as a data URL in public.site_settings under key 'profile_photo'
# (see backend/migrations/2026-12-02_site_settings.sql). The frontend crops and
# shrinks the image to <= 512x512 JPEG before upload, so the value stays small.
SITE_SETTINGS_TABLE = 'site_settings'
PROFILE_PHOTO_KEY = 'profile_photo'
PROFILE_PHOTO_MAX_BYTES = 2 * 1024 * 1024  # decoded image size
PROFILE_PHOTO_PREFIX = re.compile(r'^data:image/(jpeg|png|webp);base64,')
SITE_SETTINGS_MIGRATION_MESSAGE = (
    "Profile photo storage isn't set up yet: run backend/migrations/2026-12-02_site_settings.sql "
    "in the Supabase SQL editor."
)

def _site_settings_missing(error):
    code = str(getattr(error, 'code', '') or '')
    if code in ('PGRST205', '42P01'):
        return True
    lowered = (str(getattr(error, 'message', '') or '') + ' ' + str(error)).lower()
    return 'site_settings' in lowered and (
        'relation' in lowered or 'schema cache' in lowered or 'does not exist' in lowered
    )

def _image_bytes_match(kind, raw):
    if kind == 'jpeg':
        return raw.startswith(b'\xff\xd8\xff')
    if kind == 'png':
        return raw.startswith(b'\x89PNG')
    if kind == 'webp':
        return len(raw) >= 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'
    return False

# Public: the hero must never break, so any failure reads as "no photo"
@app.route('/api/profile-photo', methods=['GET'])
def get_profile_photo():
    try:
        response = (
            supabase.table(SITE_SETTINGS_TABLE)
            .select('value')
            .eq('key', PROFILE_PHOTO_KEY)
            .limit(1)
            .execute()
        )
        rows = response.data or []
        value = rows[0].get('value') if rows else None
        return jsonify({'photo': value or None}), 200
    except Exception as e:
        print(f"GET profile photo error: {str(e)}")
        return jsonify({'photo': None}), 200

@app.route('/api/profile-photo', methods=['PUT', 'OPTIONS'])
@require_auth
def update_profile_photo():
    if request.method == 'OPTIONS':
        return '', 204
    data = request.get_json(silent=True)
    photo = data.get('photo') if isinstance(data, dict) else None
    if not isinstance(photo, str):
        return jsonify({'error': 'Body must be {"photo": "data:image/...;base64,..."}'}), 400
    match = PROFILE_PHOTO_PREFIX.match(photo)
    if not match:
        return jsonify({'error': 'The photo must be a JPG, PNG or WebP image.'}), 400
    # Cheap early reject before decoding: base64 is ~4/3 the decoded size
    if len(photo) - match.end() > (PROFILE_PHOTO_MAX_BYTES * 4) // 3 + 8:
        return jsonify({'error': 'Photo too large (max 2 MB).'}), 413
    try:
        raw = base64.b64decode(photo[match.end():], validate=True)
    except Exception:
        return jsonify({'error': "The photo data couldn't be read. Please choose the image again."}), 400
    if len(raw) > PROFILE_PHOTO_MAX_BYTES:
        return jsonify({'error': 'Photo too large (max 2 MB).'}), 413
    if not _image_bytes_match(match.group(1), raw):
        return jsonify({'error': "The photo data doesn't match its image type. Please choose the image again."}), 400

    try:
        # "key" is the primary key, so PostgREST merges on it (no on_conflict needed)
        supabase.table(SITE_SETTINGS_TABLE).upsert({
            'key': PROFILE_PHOTO_KEY,
            'value': photo,
            'updated_at': datetime.now(timezone.utc).isoformat()
        }).execute()
        return jsonify({'photo': photo}), 200
    except Exception as e:
        if _site_settings_missing(e):
            return jsonify({'error': SITE_SETTINGS_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

@app.route('/api/profile-photo', methods=['DELETE'])
@require_auth
def delete_profile_photo():
    try:
        supabase.table(SITE_SETTINGS_TABLE).delete().eq('key', PROFILE_PHOTO_KEY).execute()
        return jsonify({'photo': None}), 200
    except Exception as e:
        if _site_settings_missing(e):
            return jsonify({'error': SITE_SETTINGS_MIGRATION_MESSAGE}), 409
        return jsonify({'error': str(e)}), 500

# Get all portfolio data at once
@app.route('/api/portfolio', methods=['GET'])
def get_portfolio():
    try:
        skills = supabase.table('skills').select('*').execute()
        education = supabase.table('education').select('*').order('start_date', desc=True).execute()
        work = supabase.table('work_experience').select('*').order('start_date', desc=True).execute()
        community = supabase.table('community_service').select('*').execute()
        projects = supabase.table('other_information').select('*').execute()
        # Try to resolve proficiency labels for portfolio skills as well
        skills_data = skills.data or []
        try:
            levels_res = supabase.table('prof_lvl').select('*').execute()
            levels = levels_res.data or []
            level_map = {}
            for lvl in levels:
                key_raw = lvl.get('id') or lvl.get('level') or lvl.get('value')
                key_str = str(key_raw).strip() if key_raw is not None else None
                label = (
                    lvl.get('level')
                    or lvl.get('label')
                    or lvl.get('name')
                    or lvl.get('level_name')
                    or key_str
                )
                if key_str:
                    level_map[key_str] = label
            for s in skills_data:
                prof_val = s.get('proficiency')
                key_lookup = str(prof_val).strip() if prof_val is not None else None
                if key_lookup and key_lookup in level_map:
                    s['proficiency_label'] = level_map.get(key_lookup)
        except Exception:
            pass

        return jsonify({
            'skills': apply_sort_order(visible_rows(skills_data)),
            'education': apply_sort_order(visible_rows(education.data)),
            'work': apply_sort_order(visible_rows(work.data)),
            'community': apply_sort_order(visible_rows(community.data)),
            'projects': apply_sort_order(visible_rows(projects.data))
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)
