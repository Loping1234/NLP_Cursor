import nltk
import spacy
from collections import Counter
from typing import Dict, List, Tuple
import re
from textstat import flesch_reading_ease, flesch_kincaid_grade
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.nlp.stemmers import Stemmer
from sumy.utils import get_stop_words


class ContentAnalyzer:
    """Analyze document content using NLP techniques"""
    
    def __init__(self):
        # Download required NLTK data
        self._setup_nltk()
        
        # Load spaCy model (will need to download: python -m spacy download en_core_web_sm)
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except:
            print("SpaCy model not found. Please run: python -m spacy download en_core_web_sm")
            self.nlp = None
            
        self.tfidf_vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        
    def _setup_nltk(self):
        """Download required NLTK data"""
        nltk_downloads = ['punkt', 'averaged_perceptron_tagger', 'maxent_ne_chunker', 
                         'words', 'stopwords', 'wordnet']
        for item in nltk_downloads:
            try:
                nltk.data.find(f'tokenizers/{item}')
            except LookupError:
                nltk.download(item, quiet=True)
    
    def analyze_content(self, content: Dict) -> Dict:
        """
        Comprehensive content analysis including key concepts, entities, and topics
        
        Args:
            content: Dictionary containing extracted content from file_extractor
            
        Returns:
            Dictionary containing analysis results
        """
        full_text = content['full_text']
        
        analysis = {
            'readability': self._analyze_readability(full_text),
            'key_concepts': self._extract_key_concepts(full_text),
            'entities': self._extract_entities(full_text) if self.nlp else [],
            'topics': self._identify_topics(content),
            'summary': self._generate_summary(full_text),
            'important_sentences': self._extract_important_sentences(full_text),
            'content_structure': self._analyze_structure(content),
            'quiz_suggestions': self._suggest_quiz_topics(content)
        }
        
        return analysis
    
    def _analyze_readability(self, text: str) -> Dict:
        """Analyze text readability metrics"""
        try:
            return {
                'flesch_reading_ease': flesch_reading_ease(text),
                'flesch_kincaid_grade': flesch_kincaid_grade(text),
                'difficulty_level': self._classify_difficulty(flesch_reading_ease(text))
            }
        except:
            return {
                'flesch_reading_ease': 0,
                'flesch_kincaid_grade': 0,
                'difficulty_level': 'medium'
            }
    
    def _classify_difficulty(self, score: float) -> str:
        """Classify text difficulty based on Flesch Reading Ease score"""
        if score >= 90:
            return 'very_easy'
        elif score >= 80:
            return 'easy'
        elif score >= 70:
            return 'fairly_easy'
        elif score >= 60:
            return 'medium'
        elif score >= 50:
            return 'fairly_difficult'
        elif score >= 30:
            return 'difficult'
        else:
            return 'very_difficult'
    
    def _extract_key_concepts(self, text: str) -> List[Dict]:
        """Extract key concepts using TF-IDF and noun phrase extraction"""
        concepts = []
        
        # Extract noun phrases using NLTK
        sentences = nltk.sent_tokenize(text)
        noun_phrases = []
        
        for sentence in sentences[:50]:  # Limit to first 50 sentences for efficiency
            tokens = nltk.word_tokenize(sentence)
            pos_tags = nltk.pos_tag(tokens)
            
            # Extract noun phrases
            grammar = "NP: {<DT>?<JJ>*<NN.*>+}"
            cp = nltk.RegexpParser(grammar)
            tree = cp.parse(pos_tags)
            
            for subtree in tree.subtrees(filter=lambda t: t.label() == 'NP'):
                phrase = ' '.join(word for word, pos in subtree.leaves())
                if len(phrase.split()) > 1:  # Multi-word phrases
                    noun_phrases.append(phrase.lower())
        
        # Count frequency of noun phrases
        phrase_freq = Counter(noun_phrases)
        
        # Get top concepts
        for phrase, freq in phrase_freq.most_common(20):
            if freq > 1:  # Appears at least twice
                concepts.append({
                    'concept': phrase,
                    'frequency': freq,
                    'type': 'noun_phrase'
                })
        
        # Add TF-IDF based key terms
        try:
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([text])
            feature_names = self.tfidf_vectorizer.get_feature_names_out()
            tfidf_scores = zip(feature_names, tfidf_matrix.toarray()[0])
            
            for word, score in sorted(tfidf_scores, key=lambda x: x[1], reverse=True)[:15]:
                if score > 0.1:
                    concepts.append({
                        'concept': word,
                        'tfidf_score': float(score),
                        'type': 'keyword'
                    })
        except:
            pass
        
        return concepts
    
    def _extract_entities(self, text: str) -> List[Dict]:
        """Extract named entities using spaCy"""
        if not self.nlp:
            return []
        
        entities = []
        doc = self.nlp(text[:1000000])  # Limit text length for processing
        
        entity_freq = Counter()
        for ent in doc.ents:
            entity_freq[(ent.text, ent.label_)] += 1
        
        for (text, label), freq in entity_freq.most_common(30):
            entities.append({
                'entity': text,
                'type': label,
                'frequency': freq
            })
        
        return entities
    
    def _identify_topics(self, content: Dict) -> List[Dict]:
        """Identify main topics from the content"""
        topics = []
        
        # Analyze each page for topic consistency
        page_texts = [page['text'] for page in content['pages']]
        
        if len(page_texts) > 1:
            # Use TF-IDF to find topics
            try:
                vectorizer = TfidfVectorizer(max_features=50, stop_words='english', 
                                           min_df=2, max_df=0.8)
                tfidf_matrix = vectorizer.fit_transform(page_texts)
                feature_names = vectorizer.get_feature_names_out()
                
                # Get average TF-IDF scores across all pages
                avg_scores = np.mean(tfidf_matrix.toarray(), axis=0)
                
                # Get top topics
                top_indices = avg_scores.argsort()[-20:][::-1]
                
                for idx in top_indices:
                    if avg_scores[idx] > 0.05:
                        topics.append({
                            'topic': feature_names[idx],
                            'relevance_score': float(avg_scores[idx]),
                            'pages_mentioned': int(np.sum(tfidf_matrix.toarray()[:, idx] > 0))
                        })
            except:
                pass
        
        return topics
    
    def _generate_summary(self, text: str) -> str:
        """Generate a summary of the text using LSA summarization"""
        try:
            parser = PlaintextParser.from_string(text[:5000], Tokenizer("english"))
            stemmer = Stemmer("english")
            summarizer = LsaSummarizer(stemmer)
            summarizer.stop_words = get_stop_words("english")
            
            summary_sentences = summarizer(parser.document, sentences_count=5)
            summary = ' '.join(str(sentence) for sentence in summary_sentences)
            
            return summary
        except:
            # Fallback to simple extraction
            sentences = nltk.sent_tokenize(text)
            return ' '.join(sentences[:5])
    
    def _extract_important_sentences(self, text: str) -> List[str]:
        """Extract important sentences that could be good for quiz questions"""
        sentences = nltk.sent_tokenize(text)
        important_sentences = []
        
        # Patterns that indicate important information
        importance_patterns = [
            r'\b(?:is|are|was|were)\s+(?:defined as|called|known as|referred to as)\b',
            r'\b(?:means|meaning|signifies|indicates|represents)\b',
            r'\b(?:consists of|comprises|includes|contains)\b',
            r'\b(?:because|therefore|thus|hence|consequently)\b',
            r'\b(?:first|second|third|finally|lastly)\b',
            r'\b(?:important|significant|crucial|essential|key)\b',
            r'\b(?:remember|note|notice|observe)\b',
            r'\b\d+\.?\s*(?:percent|%)\b',
            r'\b(?:in\s+\d{4}|on\s+\w+\s+\d+)\b',  # Dates
        ]
        
        for sentence in sentences:
            # Check if sentence matches importance patterns
            for pattern in importance_patterns:
                if re.search(pattern, sentence, re.IGNORECASE):
                    if 20 < len(sentence) < 200:  # Reasonable sentence length
                        important_sentences.append(sentence.strip())
                        break
        
        # Remove duplicates while preserving order
        seen = set()
        unique_sentences = []
        for sent in important_sentences:
            if sent not in seen:
                seen.add(sent)
                unique_sentences.append(sent)
        
        return unique_sentences[:20]  # Return top 20 important sentences
    
    def _analyze_structure(self, content: Dict) -> Dict:
        """Analyze the structure of the content"""
        structure = {
            'total_sections': 0,
            'avg_section_length': 0,
            'has_numbered_sections': False,
            'has_bullet_points': False,
            'paragraph_distribution': []
        }
        
        full_text = content['full_text']
        
        # Check for numbered sections
        numbered_pattern = r'^\s*\d+\.?\s+[A-Z]'
        if re.search(numbered_pattern, full_text, re.MULTILINE):
            structure['has_numbered_sections'] = True
        
        # Check for bullet points
        bullet_pattern = r'^\s*[•·▪▫◦‣⁃]\s+'
        if re.search(bullet_pattern, full_text, re.MULTILINE):
            structure['has_bullet_points'] = True
        
        # Analyze paragraph distribution
        for page in content['pages']:
            structure['paragraph_distribution'].append(len(page['paragraphs']))
        
        return structure
    
    def _suggest_quiz_topics(self, content: Dict) -> List[Dict]:
        """Suggest topics suitable for quiz generation"""
        suggestions = []
        
        # Based on the analysis, suggest quiz topics
        analysis_temp = {
            'key_concepts': self._extract_key_concepts(content['full_text']),
            'entities': self._extract_entities(content['full_text']) if self.nlp else [],
            'topics': self._identify_topics(content)
        }
        
        # Suggest based on key concepts
        for concept in analysis_temp['key_concepts'][:10]:
            if concept.get('frequency', 0) > 2 or concept.get('tfidf_score', 0) > 0.2:
                suggestions.append({
                    'topic': concept['concept'],
                    'type': 'concept',
                    'suggested_question_types': ['definition', 'multiple_choice', 'true_false']
                })
        
        # Suggest based on entities
        for entity in analysis_temp['entities'][:5]:
            if entity['frequency'] > 1:
                suggestions.append({
                    'topic': entity['entity'],
                    'type': f"entity_{entity['type']}",
                    'suggested_question_types': ['who_what_when', 'multiple_choice']
                })
        
        # Suggest based on topics
        for topic in analysis_temp['topics'][:5]:
            if topic['pages_mentioned'] > 1:
                suggestions.append({
                    'topic': topic['topic'],
                    'type': 'main_topic',
                    'suggested_question_types': ['explanation', 'multiple_choice', 'essay']
                })
        
        return suggestions
    
    def get_content_for_quiz(self, content: Dict, num_sections: int = 5) -> List[Dict]:
        """
        Get the most relevant content sections for quiz generation
        
        Args:
            content: Extracted content dictionary
            num_sections: Number of content sections to return
            
        Returns:
            List of content sections with metadata
        """
        sections = []
        
        # Select diverse paragraphs from different pages
        total_pages = content['total_pages']
        pages_per_section = max(1, total_pages // num_sections)
        
        for i in range(0, min(total_pages, num_sections)):
            page_idx = i * pages_per_section
            if page_idx < len(content['pages']):
                page = content['pages'][page_idx]
                
                # Select the most substantial paragraphs from this page
                paragraphs = page['paragraphs']
                selected_paragraphs = []
                
                for para in paragraphs:
                    if len(para.split()) > 20:  # Substantial paragraphs
                        selected_paragraphs.append(para)
                    
                    if len(selected_paragraphs) >= 2:  # Limit paragraphs per section
                        break
                
                if selected_paragraphs:
                    sections.append({
                        'page_number': page['page_number'],
                        'content': '\n\n'.join(selected_paragraphs),
                        'word_count': sum(len(p.split()) for p in selected_paragraphs)
                    })
        
        return sections