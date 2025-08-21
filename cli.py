#!/usr/bin/env python3
"""
Command-line interface for the Quiz Generator
"""

import os
import sys
import argparse
import json
from dotenv import load_dotenv
from tabulate import tabulate
from colorama import init, Fore, Style

# Import our modules
from app.file_extractor import FileExtractor
from app.content_analyzer import ContentAnalyzer
from app.quiz_generator import QuizGenerator

# Initialize colorama for cross-platform colored output
init()

# Load environment variables
load_dotenv()


class QuizGeneratorCLI:
    """Command-line interface for quiz generation"""
    
    def __init__(self):
        self.file_extractor = FileExtractor()
        self.content_analyzer = ContentAnalyzer()
        self.quiz_generator = QuizGenerator()
    
    def print_header(self, text):
        """Print a formatted header"""
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{text.center(60)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    def print_success(self, text):
        """Print success message"""
        print(f"{Fore.GREEN}✓ {text}{Style.RESET_ALL}")
    
    def print_error(self, text):
        """Print error message"""
        print(f"{Fore.RED}✗ {text}{Style.RESET_ALL}")
    
    def print_info(self, text):
        """Print info message"""
        print(f"{Fore.YELLOW}ℹ {text}{Style.RESET_ALL}")
    
    def process_file(self, filepath, num_questions=10, difficulty='medium', 
                    question_types=None, output_file=None, output_format='json'):
        """Process a file and generate quiz"""
        
        if question_types is None:
            question_types = ['multiple_choice', 'true_false', 'short_answer']
        
        try:
            # Check if file exists
            if not os.path.exists(filepath):
                self.print_error(f"File not found: {filepath}")
                return False
            
            self.print_header("Quiz Generator CLI")
            
            # Step 1: Extract content
            self.print_info("Extracting content from file...")
            extracted_content = self.file_extractor.extract_content(filepath)
            statistics = self.file_extractor.get_summary_statistics(extracted_content)
            self.print_success("Content extracted successfully!")
            
            # Display statistics
            self.display_statistics(statistics)
            
            # Step 2: Analyze content
            self.print_info("Analyzing content...")
            content_analysis = self.content_analyzer.analyze_content(extracted_content)
            content_sections = self.content_analyzer.get_content_for_quiz(extracted_content)
            self.print_success("Content analysis complete!")
            
            # Display analysis results
            self.display_analysis(content_analysis)
            
            # Step 3: Generate quiz
            self.print_info("Generating quiz questions...")
            quiz_config = {
                'num_questions': num_questions,
                'difficulty': difficulty,
                'question_types': question_types,
                'focus_topics': [topic['topic'] for topic in content_analysis.get('quiz_suggestions', [])[:3]]
            }
            
            quiz = self.quiz_generator.generate_quiz(content_analysis, content_sections, quiz_config)
            self.print_success(f"Generated {len(quiz['questions'])} questions!")
            
            # Display quiz summary
            self.display_quiz_summary(quiz)
            
            # Save quiz if output file specified
            if output_file:
                self.save_quiz(quiz, output_file, output_format)
            else:
                # Display quiz questions
                self.display_quiz(quiz)
            
            return True
            
        except Exception as e:
            self.print_error(f"Error: {str(e)}")
            return False
    
    def display_statistics(self, stats):
        """Display document statistics"""
        print(f"\n{Fore.BLUE}Document Statistics:{Style.RESET_ALL}")
        table_data = [
            ["Total Pages", stats['total_pages']],
            ["Total Words", f"{stats['total_words']:,}"],
            ["Total Characters", f"{stats['total_characters']:,}"],
            ["Total Paragraphs", stats['total_paragraphs']],
            ["Avg Words/Page", f"{stats['avg_words_per_page']:.1f}"],
            ["Avg Paragraphs/Page", f"{stats['avg_paragraphs_per_page']:.1f}"]
        ]
        print(tabulate(table_data, headers=["Metric", "Value"], tablefmt="grid"))
    
    def display_analysis(self, analysis):
        """Display content analysis results"""
        print(f"\n{Fore.BLUE}Content Analysis:{Style.RESET_ALL}")
        
        # Readability
        readability = analysis.get('readability', {})
        print(f"\nReadability:")
        print(f"  • Flesch Reading Ease: {readability.get('flesch_reading_ease', 0):.1f}")
        print(f"  • Flesch-Kincaid Grade: {readability.get('flesch_kincaid_grade', 0):.1f}")
        print(f"  • Difficulty Level: {readability.get('difficulty_level', 'unknown').replace('_', ' ').title()}")
        
        # Key concepts
        concepts = analysis.get('key_concepts', [])[:10]
        if concepts:
            print(f"\n{Fore.BLUE}Top Key Concepts:{Style.RESET_ALL}")
            for i, concept in enumerate(concepts, 1):
                print(f"  {i}. {concept['concept']}", end="")
                if 'frequency' in concept:
                    print(f" (frequency: {concept['frequency']})", end="")
                print()
        
        # Summary
        summary = analysis.get('summary', '')
        if summary:
            print(f"\n{Fore.BLUE}Summary:{Style.RESET_ALL}")
            print(f"  {summary[:200]}...")
    
    def display_quiz_summary(self, quiz):
        """Display quiz summary"""
        print(f"\n{Fore.BLUE}Quiz Summary:{Style.RESET_ALL}")
        print(f"  • Title: {quiz['title']}")
        print(f"  • Total Questions: {quiz['total_questions']}")
        print(f"  • Difficulty: {quiz['difficulty'].title()}")
        
        # Count question types
        type_counts = {}
        for q in quiz['questions']:
            q_type = q['type']
            type_counts[q_type] = type_counts.get(q_type, 0) + 1
        
        print(f"\n{Fore.BLUE}Question Types:{Style.RESET_ALL}")
        for q_type, count in type_counts.items():
            print(f"  • {self.get_question_type_label(q_type)}: {count}")
    
    def display_quiz(self, quiz):
        """Display quiz questions"""
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'QUIZ QUESTIONS'.center(60)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        
        for i, question in enumerate(quiz['questions'], 1):
            print(f"\n{Fore.GREEN}Question {i} ({self.get_question_type_label(question['type'])}):{Style.RESET_ALL}")
            
            if question['type'] == 'multiple_choice':
                print(f"{question['question']}")
                for key, value in question.get('options', {}).items():
                    print(f"  {key}) {value}")
                print(f"{Fore.YELLOW}Answer: {question.get('correct_answer', 'N/A')}{Style.RESET_ALL}")
                if question.get('explanation'):
                    print(f"Explanation: {question['explanation']}")
            
            elif question['type'] == 'true_false':
                print(f"Statement: {question.get('statement', 'N/A')}")
                print(f"{Fore.YELLOW}Answer: {question.get('correct_answer', 'N/A')}{Style.RESET_ALL}")
                if question.get('explanation'):
                    print(f"Explanation: {question['explanation']}")
            
            elif question['type'] == 'fill_in_blank':
                print(f"{question.get('question', 'N/A')}")
                print(f"{Fore.YELLOW}Answer: {question.get('answer', 'N/A')}{Style.RESET_ALL}")
                if question.get('alternatives'):
                    print(f"Alternatives: {', '.join(question['alternatives'])}")
            
            elif question['type'] == 'short_answer':
                print(f"{question.get('question', 'N/A')}")
                print(f"{Fore.YELLOW}Model Answer: {question.get('model_answer', 'N/A')}{Style.RESET_ALL}")
                if question.get('key_points'):
                    print(f"Key Points: {', '.join(question['key_points'])}")
            
            elif question['type'] == 'essay':
                print(f"{question.get('question', 'N/A')}")
                print(f"{Fore.YELLOW}Expected Outline: {question.get('expected_outline', 'N/A')}{Style.RESET_ALL}")
                if question.get('grading_criteria'):
                    print(f"Grading Criteria: {question['grading_criteria']}")
            
            print("-" * 60)
    
    def save_quiz(self, quiz, output_file, format_type):
        """Save quiz to file"""
        try:
            output = self.quiz_generator.export_quiz(quiz, format_type)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(output)
            
            self.print_success(f"Quiz saved to: {output_file}")
            
        except Exception as e:
            self.print_error(f"Failed to save quiz: {str(e)}")
    
    def get_question_type_label(self, q_type):
        """Get readable label for question type"""
        labels = {
            'multiple_choice': 'Multiple Choice',
            'true_false': 'True/False',
            'fill_in_blank': 'Fill in the Blank',
            'short_answer': 'Short Answer',
            'essay': 'Essay'
        }
        return labels.get(q_type, q_type)


def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(
        description='Generate quizzes from documents using AI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.pdf
  %(prog)s document.pdf -n 20 -d hard
  %(prog)s document.pdf -t multiple_choice true_false -o quiz.json
  %(prog)s document.pdf --format text -o quiz.txt
        """
    )
    
    parser.add_argument('file', help='Path to the document file (PDF, DOCX, TXT)')
    parser.add_argument('-n', '--num-questions', type=int, default=10,
                       help='Number of questions to generate (default: 10)')
    parser.add_argument('-d', '--difficulty', choices=['easy', 'medium', 'hard'],
                       default='medium', help='Difficulty level (default: medium)')
    parser.add_argument('-t', '--types', nargs='+', 
                       choices=['multiple_choice', 'true_false', 'fill_in_blank', 
                               'short_answer', 'essay'],
                       default=['multiple_choice', 'true_false', 'short_answer'],
                       help='Question types to generate')
    parser.add_argument('-o', '--output', help='Output file path')
    parser.add_argument('-f', '--format', choices=['json', 'text'], default='json',
                       help='Output format (default: json)')
    
    args = parser.parse_args()
    
    # Check if Google API key is set
    if not os.getenv('GOOGLE_API_KEY'):
        print(f"{Fore.RED}Error: GOOGLE_API_KEY not found in environment variables.{Style.RESET_ALL}")
        print("Please set it in your .env file or export it:")
        print("  export GOOGLE_API_KEY=your_api_key_here")
        sys.exit(1)
    
    # Create CLI instance and process file
    cli = QuizGeneratorCLI()
    success = cli.process_file(
        args.file,
        num_questions=args.num_questions,
        difficulty=args.difficulty,
        question_types=args.types,
        output_file=args.output,
        output_format=args.format
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()