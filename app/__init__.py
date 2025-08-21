# Quiz Generator Package
"""
AI-powered quiz generation system that extracts content from documents
and generates quizzes using Google's Generative AI.
"""

__version__ = "1.0.0"
__author__ = "AI Quiz Generator Team"

from .file_extractor import FileExtractor
from .content_analyzer import ContentAnalyzer
from .quiz_generator import QuizGenerator

__all__ = ['FileExtractor', 'ContentAnalyzer', 'QuizGenerator']