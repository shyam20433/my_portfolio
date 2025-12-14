from flask import Flask, render_template, request, jsonify
import json
import os
from datetime import datetime

app = Flask(__name__)

# Get the base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

print(f"✅ Base directory: {BASE_DIR}")
print(f"✅ Data directory: {DATA_DIR}")

# Load data from JSON files
def load_portfolio_data():
    """Load portfolio data from JSON file"""
    try:
        portfolio_path = os.path.join(DATA_DIR, 'portfolio.json')
        with open(portfolio_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f"✅ Portfolio loaded: {data.get('name')}")
            return data
    except FileNotFoundError:
        print(f"❌ portfolio.json not found at {portfolio_path}")
        return None
    except Exception as e:
        print(f"❌ Error loading portfolio.json: {e}")
        return None

def load_projects_data():
    """Load projects data from JSON file"""
    try:
        projects_path = os.path.join(DATA_DIR, 'projects.json')
        with open(projects_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                print("⚠️  projects.json is empty")
                return []
            # Parse multiple JSON objects separated by newlines
            projects = []
            lines = content.split('\n')
            print(f"DEBUG: Total lines in file: {len(lines)}")
            for idx, line in enumerate(lines):
                line = line.strip()
                if line:
                    try:
                        project = json.loads(line)
                        projects.append(project)
                        print(f"✅ Line {idx}: Loaded - {project.get('title')}")
                    except json.JSONDecodeError as e:
                        print(f"⚠️  Line {idx}: Parse error: {e}")
                        continue
            print(f"✅ Loaded {len(projects)} projects")
            return projects
    except FileNotFoundError:
        print(f"❌ projects.json not found at {projects_path}")
        return []
    except Exception as e:
        print(f"❌ Error loading projects.json: {e}")
        return []

print("✅ JSON file loaders initialized!")

def normalize_projects(raw_projects):
    """Normalize project objects to the keys used by the template."""
    normalized = []
    for item in (raw_projects or []):
        if not isinstance(item, dict):
            continue
        title = item.get('title') or item.get('name') or item.get('project_title') or ''
        category = item.get('category') or item.get('type') or item.get('tag') or 'Other'
        description = item.get('description') or item.get('desc') or item.get('about') or ''
        technologies = item.get('technologies') or item.get('tech') or item.get('tech_stack') or []
        if isinstance(technologies, str):
            technologies = [t.strip() for t in technologies.split(',') if t.strip()]
        # Image mapping and path cleanup
        image = item.get('image') or item.get('img') or item.get('thumbnail') or item.get('image_url') or ''
        if isinstance(image, str) and image:
            img = image.replace('\\', '/')
            if 'static/' in img:
                img = img.split('static/', 1)[1]
            image = img.lstrip('/')
        # Links
        github_url = item.get('github_url') or item.get('github') or item.get('repo') or ''
        live_url = item.get('live_url') or item.get('live') or item.get('demo') or item.get('demo_url') or ''
        # Ensure _id string
        project_id = item.get('_id')
        if isinstance(project_id, dict) and '$oid' in project_id:
            project_id = project_id['$oid']
        normalized.append({
            '_id': project_id,
            'title': title,
            'category': category,
            'description': description,
            'technologies': technologies if isinstance(technologies, list) else [],
            'image': image,
            'github_url': github_url,
            'live_url': live_url,
        })
    return normalized

def get_projects_from_json():
    """Get projects from JSON file"""
    projects = load_projects_data()
    return normalize_projects(projects)

def get_portfolio_from_json():
    """Get portfolio data from JSON file"""
    return load_portfolio_data()

@app.route('/health')
def health_check():
    """Health check endpoint for deployment monitoring"""
    try:
        portfolio_data = get_portfolio_from_json()
        projects_data = get_projects_from_json()
        
        return jsonify({
            'status': 'healthy',
            'database': 'json_files',
            'portfolio_loaded': portfolio_data is not None,
            'projects_count': len(projects_data),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/')
def index():
    projects = get_projects_from_json()
    data = get_portfolio_from_json() or {}
    
    # Provide default structure to prevent template errors
    if not data.get('name'):
        data['name'] = 'Portfolio'
    if not data.get('title'):
        data['title'] = 'Web Developer & Designer'
    if not data.get('email'):
        data['email'] = 'contact@example.com'
    if not data.get('phone'):
        data['phone'] = '+1 (555) 000-0000'
    if not data.get('location'):
        data['location'] = 'Your Location'
    
    data['projects'] = projects
    return render_template('index.html', data=data)

@app.route('/contact', methods=['POST'])
def contact():
    if request.method == 'POST':
        try:
            data = request.get_json()
            name = data.get('name')
            email = data.get('email')
            subject = data.get('subject')
            message = data.get('message')
            print(f"📧 Contact form: {name} ({email}) - {subject}")
            return jsonify({
                'success': True,
                'message': 'Thank you for your message! I will get back to you soon.'
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'message': 'Error processing contact form'
            }), 500

@app.route('/api/projects')
def get_projects():
    """API endpoint to get all projects"""
    projects = get_projects_from_json()
    return jsonify(projects)

@app.route('/api/projects', methods=['POST'])
def add_project():
    """Add a new project to JSON file"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['title', 'description', 'technologies']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'{field} is required'}), 400
        
        # Load existing projects
        projects = load_projects_data()
        
        # Create new project
        new_project = {
            'title': data['title'],
            'category': data.get('category', 'Other'),
            'description': data['description'],
            'technologies': data['technologies'],
            'image': data.get('image', 'images/project-placeholder.jpg'),
            'github_url': data.get('github_url', ''),
            'live_url': data.get('live_url', ''),
        }
        
        projects.append(new_project)
        
        # Save to JSON file
        projects_path = os.path.join(DATA_DIR, 'projects.json')
        with open(projects_path, 'w', encoding='utf-8') as f:
            for project in projects:
                f.write(json.dumps(project) + '\n')
        
        return jsonify({
            'success': True, 
            'message': 'Project added successfully'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error adding project: {str(e)}'}), 500

@app.route('/api/projects/<project_id>', methods=['PUT'])
def update_project(project_id):
    """Update an existing project in JSON file"""
    try:
        data = request.get_json()
        projects = load_projects_data()
        
        # Find and update project
        updated = False
        for project in projects:
            project_oid = project.get('_id')
            if isinstance(project_oid, dict) and project_oid.get('$oid') == project_id:
                project.update(data)
                updated = True
                break
        
        if not updated:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
        
        # Save to JSON file
        projects_path = os.path.join(DATA_DIR, 'projects.json')
        with open(projects_path, 'w', encoding='utf-8') as f:
            for project in projects:
                f.write(json.dumps(project) + '\n')
        
        return jsonify({'success': True, 'message': 'Project updated successfully'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error updating project: {str(e)}'}), 500

@app.route('/api/projects/<project_id>', methods=['DELETE'])
def delete_project(project_id):
    """Delete a project from JSON file"""
    try:
        projects = load_projects_data()
        
        # Find and remove project
        initial_count = len(projects)
        projects = [p for p in projects if not (isinstance(p.get('_id'), dict) and p['_id'].get('$oid') == project_id)]
        
        if len(projects) == initial_count:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
        
        # Save to JSON file
        projects_path = os.path.join(DATA_DIR, 'projects.json')
        with open(projects_path, 'w', encoding='utf-8') as f:
            for project in projects:
                f.write(json.dumps(project) + '\n')
        
        return jsonify({'success': True, 'message': 'Project deleted successfully'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error deleting project: {str(e)}'}), 500

@app.route('/api/portfolio')
def get_portfolio_data():
    """API endpoint to get the full portfolio (including projects)."""
    data = get_portfolio_from_json()
    if not data:
        return jsonify({'success': False, 'message': 'Portfolio not found'}), 404
    data['projects'] = get_projects_from_json()
    return jsonify(data)

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    print(f"❌ Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Production-ready configuration
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    app.run(debug=debug, host='0.0.0.0', port=port)