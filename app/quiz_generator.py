import os
import json
import time
from typing import Dict, List, Optional
from dotenv import load_dotenv
import google.generativeai as genai


class QuizGenerator:
    """Generate quizzes using Google's Generative AI API"""
    
    def __init__(self):
        load_dotenv()
        self.api_key = os.getenv('GOOGLE_API_KEY')
        
        if not self.api_key:
            raise ValueError("Google API key not found. Please set GOOGLE_API_KEY in .env file")
        
        # Configure the API
        genai.configure(api_key=self.api_key)
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-pro')
        
        # Question type templates
        self.question_types = {
            'multiple_choice': 'Multiple Choice',
            'true_false': 'True/False',
            'fill_in_blank': 'Fill in the Blank',
            'short_answer': 'Short Answer',
            'essay': 'Essay Question'
        }
    
    def generate_quiz(self, content_analysis: Dict, content_sections: List[Dict], 
                     quiz_config: Dict = None) -> Dict:
        """
        Generate a quiz based on analyzed content
        
        Args:
            content_analysis: Analysis results from ContentAnalyzer
            content_sections: Selected content sections for quiz generation
            quiz_config: Configuration for quiz generation
            
        Returns:
            Dictionary containing generated quiz questions
        """
        if not quiz_config:
            quiz_config = {
                'num_questions': 10,
                'difficulty': 'medium',
                'question_types': ['multiple_choice', 'true_false', 'short_answer'],
                'focus_topics': []
            }
        
        # Prepare context for the AI
        context = self._prepare_context(content_analysis, content_sections)
        
        # Generate questions
        questions = []
        questions_per_type = max(1, quiz_config['num_questions'] // len(quiz_config['question_types']))
        
        for q_type in quiz_config['question_types']:
            generated = self._generate_questions_by_type(
                context, 
                q_type, 
                questions_per_type,
                quiz_config['difficulty'],
                quiz_config.get('focus_topics', [])
            )
            questions.extend(generated)
        
        # Create quiz structure
        quiz = {
            'title': f"Quiz based on {content_analysis.get('summary', 'uploaded content')[:50]}...",
            'total_questions': len(questions),
            'difficulty': quiz_config['difficulty'],
            'questions': questions,
            'metadata': {
                'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'content_statistics': {
                    'readability': content_analysis.get('readability', {}),
                    'key_topics': [t['topic'] for t in content_analysis.get('quiz_suggestions', [])[:5]]
                }
            }
        }
        
        return quiz
    
    def _prepare_context(self, content_analysis: Dict, content_sections: List[Dict]) -> str:
        """Prepare context string for AI prompt"""
        context_parts = []
        
        # Add summary
        context_parts.append(f"Document Summary: {content_analysis.get('summary', 'No summary available')}")
        
        # Add key concepts
        concepts = content_analysis.get('key_concepts', [])[:10]
        if concepts:
            concept_list = ', '.join([c['concept'] for c in concepts])
            context_parts.append(f"Key Concepts: {concept_list}")
        
        # Add important sentences
        important_sentences = content_analysis.get('important_sentences', [])[:5]
        if important_sentences:
            context_parts.append("Important Information:")
            for sent in important_sentences:
                context_parts.append(f"- {sent}")
        
        # Add content sections
        context_parts.append("\nContent Sections:")
        for i, section in enumerate(content_sections[:3]):  # Limit to 3 sections
            context_parts.append(f"\nSection {i+1} (Page {section['page_number']}):")
            context_parts.append(section['content'][:1000])  # Limit content length
        
        return '\n'.join(context_parts)
    
    def _generate_questions_by_type(self, context: str, question_type: str, 
                                  num_questions: int, difficulty: str,
                                  focus_topics: List[str]) -> List[Dict]:
        """Generate questions of a specific type using Google's AI"""
        questions = []
        
        # Create prompt based on question type
        prompt = self._create_prompt(context, question_type, num_questions, difficulty, focus_topics)
        
        try:
            # Generate content using Google's AI
            response = self.model.generate_content(prompt)
            
            # Parse the response
            parsed_questions = self._parse_ai_response(response.text, question_type)
            questions.extend(parsed_questions)
            
        except Exception as e:
            print(f"Error generating {question_type} questions: {str(e)}")
            # Generate fallback questions
            questions.append(self._create_fallback_question(question_type))
        
        return questions
    
    def _create_prompt(self, context: str, question_type: str, 
                      num_questions: int, difficulty: str,
                      focus_topics: List[str]) -> str:
        """Create prompt for Google's AI based on question type"""
        
        base_prompt = f"""Based on the following content, generate {num_questions} {self.question_types[question_type]} questions.
        
Difficulty Level: {difficulty}
{'Focus on these topics: ' + ', '.join(focus_topics) if focus_topics else ''}

Content:
{context}

Please generate questions that:
1. Test understanding of the key concepts
2. Are clear and unambiguous
3. Are appropriate for the {difficulty} difficulty level
4. Cover different aspects of the content

"""
        
        # Add specific instructions based on question type
        if question_type == 'multiple_choice':
            base_prompt += """
For each multiple choice question, provide:
- The question
- Four options (A, B, C, D)
- The correct answer
- A brief explanation

Format each question as:
Question: [question text]
A) [option A]
B) [option B]
C) [option C]
D) [option D]
Correct Answer: [A/B/C/D]
Explanation: [brief explanation]
---
"""
        
        elif question_type == 'true_false':
            base_prompt += """
For each true/false question, provide:
- The statement
- Whether it's True or False
- A brief explanation

Format each question as:
Statement: [statement text]
Answer: [True/False]
Explanation: [brief explanation]
---
"""
        
        elif question_type == 'fill_in_blank':
            base_prompt += """
For each fill-in-the-blank question, provide:
- The sentence with a blank (use _____ for the blank)
- The correct answer
- Alternative acceptable answers (if any)

Format each question as:
Question: [sentence with _____]
Answer: [correct answer]
Alternatives: [alternative answers, if any]
---
"""
        
        elif question_type == 'short_answer':
            base_prompt += """
For each short answer question, provide:
- The question
- A model answer (2-3 sentences)
- Key points that should be included

Format each question as:
Question: [question text]
Model Answer: [expected answer]
Key Points: [important points to include]
---
"""
        
        elif question_type == 'essay':
            base_prompt += """
For each essay question, provide:
- The question/prompt
- An outline of expected response
- Grading criteria

Format each question as:
Question: [essay prompt]
Expected Outline: [main points to cover]
Grading Criteria: [what to look for in the answer]
---
"""
        
        return base_prompt
    
    def _parse_ai_response(self, response_text: str, question_type: str) -> List[Dict]:
        """Parse AI response into structured questions"""
        questions = []
        
        # Split response by separator
        question_blocks = response_text.strip().split('---')
        
        for block in question_blocks:
            if not block.strip():
                continue
            
            question_data = self._parse_question_block(block.strip(), question_type)
            if question_data:
                questions.append(question_data)
        
        return questions
    
    def _parse_question_block(self, block: str, question_type: str) -> Optional[Dict]:
        """Parse a single question block based on question type"""
        lines = block.strip().split('\n')
        question_data = {'type': question_type}
        
        try:
            if question_type == 'multiple_choice':
                for line in lines:
                    if line.startswith('Question:'):
                        question_data['question'] = line.replace('Question:', '').strip()
                    elif line.startswith(('A)', 'B)', 'C)', 'D)')):
                        if 'options' not in question_data:
                            question_data['options'] = {}
                        option = line[0]
                        question_data['options'][option] = line[3:].strip()
                    elif line.startswith('Correct Answer:'):
                        question_data['correct_answer'] = line.replace('Correct Answer:', '').strip()
                    elif line.startswith('Explanation:'):
                        question_data['explanation'] = line.replace('Explanation:', '').strip()
            
            elif question_type == 'true_false':
                for line in lines:
                    if line.startswith('Statement:'):
                        question_data['statement'] = line.replace('Statement:', '').strip()
                    elif line.startswith('Answer:'):
                        answer = line.replace('Answer:', '').strip().lower()
                        question_data['correct_answer'] = answer == 'true'
                    elif line.startswith('Explanation:'):
                        question_data['explanation'] = line.replace('Explanation:', '').strip()
            
            elif question_type == 'fill_in_blank':
                for line in lines:
                    if line.startswith('Question:'):
                        question_data['question'] = line.replace('Question:', '').strip()
                    elif line.startswith('Answer:'):
                        question_data['answer'] = line.replace('Answer:', '').strip()
                    elif line.startswith('Alternatives:'):
                        alts = line.replace('Alternatives:', '').strip()
                        question_data['alternatives'] = [a.strip() for a in alts.split(',') if a.strip()]
            
            elif question_type == 'short_answer':
                for line in lines:
                    if line.startswith('Question:'):
                        question_data['question'] = line.replace('Question:', '').strip()
                    elif line.startswith('Model Answer:'):
                        question_data['model_answer'] = line.replace('Model Answer:', '').strip()
                    elif line.startswith('Key Points:'):
                        points = line.replace('Key Points:', '').strip()
                        question_data['key_points'] = [p.strip() for p in points.split(',') if p.strip()]
            
            elif question_type == 'essay':
                for line in lines:
                    if line.startswith('Question:'):
                        question_data['question'] = line.replace('Question:', '').strip()
                    elif line.startswith('Expected Outline:'):
                        question_data['expected_outline'] = line.replace('Expected Outline:', '').strip()
                    elif line.startswith('Grading Criteria:'):
                        question_data['grading_criteria'] = line.replace('Grading Criteria:', '').strip()
            
            # Validate that we have minimum required fields
            if self._validate_question(question_data, question_type):
                return question_data
            
        except Exception as e:
            print(f"Error parsing question block: {str(e)}")
        
        return None
    
    def _validate_question(self, question_data: Dict, question_type: str) -> bool:
        """Validate that question has required fields"""
        required_fields = {
            'multiple_choice': ['question', 'options', 'correct_answer'],
            'true_false': ['statement', 'correct_answer'],
            'fill_in_blank': ['question', 'answer'],
            'short_answer': ['question', 'model_answer'],
            'essay': ['question', 'expected_outline']
        }
        
        fields = required_fields.get(question_type, [])
        return all(field in question_data for field in fields)
    
    def _create_fallback_question(self, question_type: str) -> Dict:
        """Create a fallback question if AI generation fails"""
        fallback_questions = {
            'multiple_choice': {
                'type': 'multiple_choice',
                'question': 'What is the main topic of the document?',
                'options': {
                    'A': 'Topic A',
                    'B': 'Topic B',
                    'C': 'Topic C',
                    'D': 'Topic D'
                },
                'correct_answer': 'A',
                'explanation': 'Please review the document to determine the correct answer.'
            },
            'true_false': {
                'type': 'true_false',
                'statement': 'The document discusses important concepts.',
                'correct_answer': True,
                'explanation': 'This is a general statement about the document.'
            },
            'fill_in_blank': {
                'type': 'fill_in_blank',
                'question': 'The main topic of the document is _____.',
                'answer': 'to be determined',
                'alternatives': []
            },
            'short_answer': {
                'type': 'short_answer',
                'question': 'Summarize the main idea of the document in your own words.',
                'model_answer': 'The document discusses various important concepts and ideas.',
                'key_points': ['main topic', 'key concepts', 'important details']
            },
            'essay': {
                'type': 'essay',
                'question': 'Discuss the main themes presented in the document and their significance.',
                'expected_outline': 'Introduction, Main themes, Analysis, Conclusion',
                'grading_criteria': 'Understanding of content, Critical thinking, Clear expression'
            }
        }
        
        return fallback_questions.get(question_type, fallback_questions['multiple_choice'])
    
    def export_quiz(self, quiz: Dict, format: str = 'json') -> str:
        """Export quiz in various formats"""
        if format == 'json':
            return json.dumps(quiz, indent=2)
        
        elif format == 'text':
            output = []
            output.append(f"Quiz: {quiz['title']}")
            output.append(f"Total Questions: {quiz['total_questions']}")
            output.append(f"Difficulty: {quiz['difficulty']}")
            output.append("\n" + "="*50 + "\n")
            
            for i, question in enumerate(quiz['questions'], 1):
                output.append(f"Question {i} ({question['type']}):")
                
                if question['type'] == 'multiple_choice':
                    output.append(question['question'])
                    for opt, text in question.get('options', {}).items():
                        output.append(f"  {opt}) {text}")
                    output.append(f"Answer: {question.get('correct_answer', 'N/A')}")
                
                elif question['type'] == 'true_false':
                    output.append(f"Statement: {question.get('statement', 'N/A')}")
                    output.append(f"Answer: {question.get('correct_answer', 'N/A')}")
                
                elif question['type'] == 'fill_in_blank':
                    output.append(question.get('question', 'N/A'))
                    output.append(f"Answer: {question.get('answer', 'N/A')}")
                
                elif question['type'] == 'short_answer':
                    output.append(question.get('question', 'N/A'))
                    output.append(f"Model Answer: {question.get('model_answer', 'N/A')}")
                
                elif question['type'] == 'essay':
                    output.append(question.get('question', 'N/A'))
                    output.append(f"Expected Outline: {question.get('expected_outline', 'N/A')}")
                
                output.append("\n")
            
            return '\n'.join(output)
        
        else:
            raise ValueError(f"Unsupported export format: {format}")