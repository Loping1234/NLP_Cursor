import os
import json
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import traceback
from io import BytesIO

# Import our custom modules
from app.file_extractor import FileExtractor
from app.content_analyzer import ContentAnalyzer
from app.quiz_generator import QuizGenerator

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 16777216))  # 16MB
app.config['ALLOWED_EXTENSIONS'] = set(os.getenv('ALLOWED_EXTENSIONS', 'pdf,docx,txt,doc').split(','))

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize components
file_extractor = FileExtractor()
content_analyzer = ContentAnalyzer()
quiz_generator = QuizGenerator()


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """Handle file upload and quiz generation"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Allowed types: PDF, DOCX, TXT, DOC'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get quiz parameters
        num_questions = int(request.form.get('num_questions', 10))
        difficulty = request.form.get('difficulty', 'medium')
        question_types = json.loads(request.form.get('question_types', '["multiple_choice", "true_false", "short_answer"]'))
        
        # Extract content from file
        print(f"Extracting content from {filename}...")
        extracted_content = file_extractor.extract_content(filepath)
        
        # Get summary statistics
        statistics = file_extractor.get_summary_statistics(extracted_content)
        
        # Analyze content
        print("Analyzing content...")
        content_analysis = content_analyzer.analyze_content(extracted_content)
        
        # Get content sections for quiz
        content_sections = content_analyzer.get_content_for_quiz(extracted_content)
        
        # Generate quiz
        print("Generating quiz...")
        quiz_config = {
            'num_questions': num_questions,
            'difficulty': difficulty,
            'question_types': question_types,
            'focus_topics': [topic['topic'] for topic in content_analysis.get('quiz_suggestions', [])[:3]]
        }
        
        quiz = quiz_generator.generate_quiz(content_analysis, content_sections, quiz_config)
        
        # Clean up uploaded file
        os.remove(filepath)
        
        # Prepare response
        response = {
            'success': True,
            'analysis': {
                'statistics': statistics,
                'readability': content_analysis.get('readability', {}),
                'key_concepts': content_analysis.get('key_concepts', [])[:10],
                'summary': content_analysis.get('summary', ''),
                'quiz_suggestions': content_analysis.get('quiz_suggestions', [])[:5]
            },
            'quiz': quiz
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        print(f"Error generating quiz: {str(e)}")
        traceback.print_exc()
        
        # Clean up file if it exists
        if 'filepath' in locals() and os.path.exists(filepath):
            os.remove(filepath)
        
        return jsonify({'error': str(e)}), 500


@app.route('/api/export-quiz', methods=['POST'])
def export_quiz():
    """Export quiz in requested format"""
    try:
        data = request.get_json()
        quiz = data.get('quiz')
        format_type = data.get('format', 'json')
        
        if not quiz:
            return jsonify({'error': 'No quiz data provided'}), 400
        
        # Export quiz
        if format_type == 'json':
            output = quiz_generator.export_quiz(quiz, 'json')
            mimetype = 'application/json'
            extension = 'json'
        else:
            output = quiz_generator.export_quiz(quiz, 'text')
            mimetype = 'text/plain'
            extension = 'txt'
        
        # Create file-like object
        output_io = BytesIO(output.encode('utf-8'))
        output_io.seek(0)
        
        return send_file(
            output_io,
            mimetype=mimetype,
            as_attachment=True,
            download_name=f'quiz.{extension}'
        )
        
    except Exception as e:
        print(f"Error exporting quiz: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze-file', methods=['POST'])
def analyze_file():
    """Analyze file without generating quiz"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        
        # Validate and save file
        if file.filename == '' or not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file'}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Extract and analyze content
        extracted_content = file_extractor.extract_content(filepath)
        statistics = file_extractor.get_summary_statistics(extracted_content)
        content_analysis = content_analyzer.analyze_content(extracted_content)
        
        # Clean up
        os.remove(filepath)
        
        # Return analysis results
        return jsonify({
            'success': True,
            'statistics': statistics,
            'analysis': content_analysis
        }), 200
        
    except Exception as e:
        print(f"Error analyzing file: {str(e)}")
        if 'filepath' in locals() and os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'error': str(e)}), 500


@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors"""
    return jsonify({'error': 'Internal server error occurred'}), 500


if __name__ == '__main__':
    # Run the application
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    print(f"Starting Quiz Generator application on port {port}...")
    print("Make sure you have set your GOOGLE_API_KEY in the .env file")
    
    app.run(host='0.0.0.0', port=port, debug=debug)