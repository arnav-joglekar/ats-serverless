import os
import json
import logging
from flask import Flask, jsonify, request, make_response
import requests

app = Flask(__name__)

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Load configuration from environment variables
WORKABLE_API_KEY = os.environ.get('WORKABLE_API_KEY')
WORKABLE_SUBDOMAIN = os.environ.get('WORKABLE_SUBDOMAIN', '').strip()

# Sanitize subdomain if user accidentally puts full URL
if WORKABLE_SUBDOMAIN:
    WORKABLE_SUBDOMAIN = WORKABLE_SUBDOMAIN.replace('https://', '').replace('http://', '').replace('.workable.com', '').strip('/')

if not WORKABLE_API_KEY or not WORKABLE_SUBDOMAIN:
    logger.warning("Missing WORKABLE_API_KEY or WORKABLE_SUBDOMAIN in environment variables.")

BASE_URL = f"https://{WORKABLE_SUBDOMAIN}.workable.com/spi/v3"
HEADERS = {
    'Authorization': f"Bearer {WORKABLE_API_KEY}",
    'Content-Type': 'application/json'
}

def upstream_error_handler(error):
    """Handles upstream ATS errors and returns a clean JSON response."""
    logger.error(f"Upstream error: {error}")
    if isinstance(error, requests.exceptions.HTTPError):
        status_code = error.response.status_code
        try:
             # Try to parse the upstream error message if available
            upstream_data = error.response.json()
            message = upstream_data.get('error', 'Upstream ATS error')
        except ValueError:
            message = 'Upstream ATS error'
        
        return make_response(jsonify({'error': message}), status_code)
    
    return make_response(jsonify({'error': 'Internal Server Error'}), 500)


@app.route('/jobs', methods=['GET'])
def get_jobs():
    """Fetch open jobs from Workable and return a standardized list."""
    try:
        response = requests.get(f"{BASE_URL}/jobs", headers=HEADERS, params={'state': 'published'})
        
        response.raise_for_status()
        data = response.json()
        
        jobs = []
        for job in data.get('jobs', []):
            location = job.get('location', {})
            city = location.get('city', '')
            country = location.get('country', '')
            formatted_location = f"{city}, {country}".strip(', ')
            
            # Map Workable state to standardized status
            workable_state = job.get('state', 'closed')
            status = 'CLOSED'
            if workable_state == 'published':
                status = 'OPEN'
            elif workable_state == 'draft':
                status = 'DRAFT'
            
            jobs.append({
                'id': job.get('shortcode'),
                'title': job.get('title'),
                'location': formatted_location,
                'status': status,
                'external_url': job.get('url')
            })
            
        return jsonify(jobs)
    except Exception as e:
        return upstream_error_handler(e)


@app.route('/candidates', methods=['POST'])
def create_candidate():
    """Create a candidate and attach them to a job."""
    try:
        data = request.get_json()
        if not data:
             return make_response(jsonify({'error': 'Invalid input'}), 400)

        name = data.get('name', '').strip()
        email = data.get('email')
        job_id = data.get('job_id')
        phone = data.get('phone', '')
        resume_url = data.get('resume_url', '')

        if not name or not email or not job_id:
            return make_response(jsonify({'error': 'Missing required fields: name, email, job_id'}), 400)

        # Split name into firstname and lastname
        parts = name.split(' ', 1)
        firstname = parts[0]
        lastname = parts[1] if len(parts) > 1 else ''

        # Build candidate payload dynamically to avoid sending empty strings
        candidate_data = {
            'firstname': firstname,
            'lastname': lastname,
            'email': email
        }
        
        if phone:
            candidate_data['phone'] = phone
        if resume_url:
            candidate_data['resume_url'] = resume_url

        payload = {'candidate': candidate_data}

        # Workable API: POST /jobs/{shortcode}/candidates
        response = requests.post(f"{BASE_URL}/jobs/{job_id}/candidates", headers=HEADERS, json=payload)
        response.raise_for_status()
        result = response.json()
        
        candidate_id = result.get('candidate', {}).get('id')
        
        return make_response(jsonify({'id': candidate_id, 'message': 'Candidate created successfully'}), 201)

    except Exception as e:
        return upstream_error_handler(e)


@app.route('/applications', methods=['GET'])
def get_applications():
    """View who has applied to a specific job."""
    job_id = request.args.get('job_id')
    if not job_id:
        return make_response(jsonify({'error': 'Missing job_id parameter'}), 400)

    try:
        response = requests.get(f"{BASE_URL}/jobs/{job_id}/candidates", headers=HEADERS)
        response.raise_for_status()
        data = response.json()
        
        applications = []
        for candidate in data.get('candidates', []):
            # Map Workable stage to standardized status
            # Workable stages: 'applied', 'phone-screen', 'interview', 'offer', 'hired', 'disqualified' (examples)
            stage = candidate.get('stage', '').lower()
            status = 'SCREENING' # Default
            
            if stage in ['applied', 'new']:
                status = 'APPLIED'
            elif stage in ['hired', 'offer']:
                status = 'HIRED'
            elif stage in ['disqualified', 'rejected']:
                status = 'REJECTED'
            
            applications.append({
                'id': candidate.get('id'),
                'candidate_name': candidate.get('name'),
                'email': candidate.get('email'),
                'status': status
            })
            
        return jsonify(applications)

    except Exception as e:
        return upstream_error_handler(e)

if __name__ == '__main__':
    app.run(debug=True)
