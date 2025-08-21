# AI Quiz Generator

An intelligent quiz generation system that extracts content from documents (PDF, DOCX, TXT) and generates quizzes using Google's Generative AI. The system uses NLP techniques to analyze document content and creates various types of questions.

## Features

- **Multi-format Support**: Extracts text from PDF, DOCX, DOC, and TXT files
- **Page-wise & Paragraph-wise Extraction**: Organizes content by pages and paragraphs
- **Advanced NLP Analysis**:
  - Readability analysis (Flesch scores)
  - Key concept extraction using TF-IDF
  - Named entity recognition
  - Topic identification
  - Content summarization
- **Multiple Question Types**:
  - Multiple Choice
  - True/False
  - Fill in the Blank
  - Short Answer
  - Essay Questions
- **Customizable Quiz Generation**:
  - Number of questions
  - Difficulty levels (easy, medium, hard)
  - Focus on specific topics
- **Dual Interface**:
  - Web interface with beautiful UI
  - Command-line interface for automation

## Prerequisites

- Python 3.8 or higher
- Google Generative AI API key (get it from [Google AI Studio](https://makersuite.google.com/app/apikey))

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd quiz-generator
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Download spaCy language model:
```bash
python -m spacy download en_core_web_sm
```

5. Set up environment variables:
```bash
cp .env.example .env
```

Edit `.env` and add your Google API key:
```
GOOGLE_API_KEY=your_google_api_key_here
```

## Usage

### Web Interface

1. Start the Flask application:
```bash
python app.py
```

2. Open your browser and navigate to `http://localhost:5000`

3. Upload a document and configure quiz settings

4. View the generated quiz and download in JSON or text format

### Command-Line Interface

Basic usage:
```bash
python cli.py document.pdf
```

Advanced options:
```bash
# Generate 20 hard questions
python cli.py document.pdf -n 20 -d hard

# Generate only multiple choice and true/false questions
python cli.py document.pdf -t multiple_choice true_false

# Save quiz to file
python cli.py document.pdf -o my_quiz.json

# Export as text format
python cli.py document.pdf --format text -o my_quiz.txt
```

CLI Options:
- `-n, --num-questions`: Number of questions to generate (default: 10)
- `-d, --difficulty`: Difficulty level: easy, medium, hard (default: medium)
- `-t, --types`: Question types to generate
- `-o, --output`: Output file path
- `-f, --format`: Output format: json, text (default: json)

## API Endpoints

If using the web interface, the following API endpoints are available:

- `POST /api/generate-quiz`: Generate quiz from uploaded file
- `POST /api/export-quiz`: Export quiz in different formats
- `POST /api/analyze-file`: Analyze file without generating quiz

## Project Structure

```
quiz-generator/
├── app/
│   ├── file_extractor.py    # Document text extraction
│   ├── content_analyzer.py   # NLP content analysis
│   └── quiz_generator.py     # Quiz generation using Google AI
├── templates/
│   └── index.html           # Web interface template
├── static/
│   ├── css/
│   │   └── style.css        # Custom styles
│   └── js/
│       └── app.js           # Frontend JavaScript
├── uploads/                 # Temporary file storage
├── app.py                   # Flask web application
├── cli.py                   # Command-line interface
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## How It Works

1. **File Extraction**: The system extracts text content from uploaded documents, organizing it by pages and paragraphs.

2. **Content Analysis**: Using NLP techniques:
   - Calculates readability scores
   - Extracts key concepts using TF-IDF
   - Identifies named entities
   - Generates content summaries
   - Suggests quiz topics

3. **Quiz Generation**: Google's Generative AI creates questions based on:
   - Analyzed content
   - User preferences (question types, difficulty)
   - Identified key concepts and topics

## Example Output

```json
{
  "title": "Quiz based on Introduction to Machine Learning...",
  "total_questions": 10,
  "difficulty": "medium",
  "questions": [
    {
      "type": "multiple_choice",
      "question": "What is the primary goal of supervised learning?",
      "options": {
        "A": "To find patterns without labels",
        "B": "To predict outcomes based on labeled training data",
        "C": "To optimize reward functions",
        "D": "To reduce data dimensions"
      },
      "correct_answer": "B",
      "explanation": "Supervised learning uses labeled data to train models..."
    }
  ]
}
```

## Configuration

Environment variables in `.env`:
- `GOOGLE_API_KEY`: Your Google Generative AI API key (required)
- `FLASK_ENV`: Flask environment (development/production)
- `SECRET_KEY`: Flask secret key for sessions
- `UPLOAD_FOLDER`: Directory for temporary file uploads
- `MAX_CONTENT_LENGTH`: Maximum file size in bytes (default: 16MB)
- `ALLOWED_EXTENSIONS`: Comma-separated list of allowed file extensions

## Troubleshooting

1. **"Google API key not found"**: Make sure your `.env` file contains a valid `GOOGLE_API_KEY`

2. **"SpaCy model not found"**: Run `python -m spacy download en_core_web_sm`

3. **File upload errors**: Check that your file is under 16MB and in a supported format

4. **Quiz generation fails**: Ensure your document contains enough text content for analysis

## Security Notes

- API keys are stored in environment variables, never in code
- Uploaded files are temporarily stored and deleted after processing
- File uploads are restricted by size and type
- User input is sanitized before processing

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Google Generative AI for quiz question generation
- spaCy for NLP processing
- NLTK for text analysis
- Flask for the web framework