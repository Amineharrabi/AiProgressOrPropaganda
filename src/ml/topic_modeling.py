"""
Topic modeling module for AI Hype Detection
"""

import logging
from typing import List, Dict, Any, Optional
import numpy as np

logger = logging.getLogger(__name__)

class TopicModeler:
    """
    Topic modeling utilities for text analysis
    """
    
    def __init__(self, n_topics: int = 5):
        """
        Initialize topic modeler
        
        Args:
            n_topics: Number of topics to extract
        """
        self.n_topics = n_topics
        logger.info(f"Topic modeler initialized with {n_topics} topics")
    
    def extract_topics(self, texts: List[str], method: str = 'keyword_based') -> Dict[str, Any]:
        """
        Extract topics from texts using simple keyword-based approach
        
        Args:
            texts: List of texts to analyze
            method: Method for topic extraction ('keyword_based', 'tfidf')
            
        Returns:
            Dictionary with topic information
        """
        if not texts:
            return {'topics': [], 'status': 'no_texts'}
        
        if method == 'keyword_based':
            return self._keyword_based_topic_extraction(texts)
        else:
            return self._keyword_based_topic_extraction(texts)  # Default fallback
    
    def _keyword_based_topic_extraction(self, texts: List[str]) -> Dict[str, Any]:
        """Extract topics using keyword-based approach"""
        # AI and tech related keywords
        ai_keywords = {
            'artificial_intelligence': ['artificial intelligence', 'AI', 'machine learning', 'ML', 'deep learning'],
            'automation': ['automation', 'automated', 'robotic', 'robot'],
            'technology': ['technology', 'tech', 'innovation', 'digital', 'computer'],
            'business': ['business', 'industry', 'market', 'commercial', 'enterprise'],
            'research': ['research', 'study', 'paper', 'academic', 'university']
        }
        
        topic_scores = {}
        
        # Calculate topic scores based on keyword frequency
        for topic, keywords in ai_keywords.items():
            score = 0
            for text in texts:
                text_lower = text.lower()
                for keyword in keywords:
                    score += text_lower.count(keyword)
            topic_scores[topic] = score
        
        # Sort topics by score
        sorted_topics = sorted(topic_scores.items(), key=lambda x: x[1], reverse=True)
        
        topics = []
        for topic, score in sorted_topics[:self.n_topics]:
            topics.append({
                'topic': topic,
                'score': score,
                'keywords': ai_keywords[topic]
            })
        
        return {
            'topics': topics,
            'n_topics': len(topics),
            'method': 'keyword_based',
            'status': 'success'
        }
    
    def find_ai_related_topics(self, texts: List[str]) -> Dict[str, Any]:
        """
        Find AI-related topics specifically
        
        Args:
            texts: List of texts to analyze
            
        Returns:
            Dictionary with AI topic information
        """
        ai_specific_keywords = {
            'ai_breakthrough': ['breakthrough', 'revolutionary', 'game-changing', 'disruptive'],
            'ai_applications': ['application', 'use case', 'implementation', 'deployment'],
            'ai_ethics': ['ethics', 'bias', 'fairness', 'responsible', 'transparency'],
            'ai_performance': ['performance', 'accuracy', 'benchmark', 'evaluation'],
            'ai_investment': ['investment', 'funding', 'valuation', 'IPO', 'acquisition']
        }
        
        return self._extract_specific_topics(texts, ai_specific_keywords, "ai_specific")
    
    def _extract_specific_topics(self, texts: List[str], keywords: Dict[str, List[str]], topic_type: str) -> Dict[str, Any]:
        """Extract specific types of topics"""
        topic_scores = {}
        
        for topic, keywords_list in keywords.items():
            score = 0
            for text in texts:
                text_lower = text.lower()
                for keyword in keywords_list:
                    score += text_lower.count(keyword)
            topic_scores[topic] = score
        
        # Filter out topics with zero scores
        filtered_topics = {k: v for k, v in topic_scores.items() if v > 0}
        
        sorted_topics = sorted(filtered_topics.items(), key=lambda x: x[1], reverse=True)
        
        topics = []
        for topic, score in sorted_topics:
            topics.append({
                'topic': topic,
                'score': score,
                'keywords': keywords[topic]
            })
        
        return {
            'topic_type': topic_type,
            'topics': topics,
            'total_topics': len(topics),
            'status': 'success'
        }