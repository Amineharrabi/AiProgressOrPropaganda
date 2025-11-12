#!/usr/bin/env python3
"""
API Key Setup Helper for AI Hype Detection System
This script helps you set up and verify your API keys
"""

import os
import sys
import requests
from pathlib import Path
import json

def create_env_file():
    """Create .env file from .env.example"""
    env_example_path = Path(".env.example")
    env_path = Path(".env")
    
    if env_path.exists():
        print("✅ .env file already exists")
        return False
    
    if env_example_path.exists():
        with open(env_example_path, 'r') as f:
            content = f.read()
        
        with open(env_path, 'w') as f:
            f.write(content)
        
        print("✅ Created .env file from .env.example")
        return True
    else:
        print("❌ .env.example file not found")
        return False

def check_api_key_requirements():
    """Check which API keys are required vs optional"""
    requirements = {
        "Required": [],
        "Highly Recommended": [
            "REDDIT_CLIENT_ID",
            "REDDIT_CLIENT_SECRET", 
            "REDDIT_USER_AGENT"
        ],
        "Optional (Better Data)": [
            "GITHUB_TOKEN",
            "GOOGLE_NEWS_API_KEY",
            "SEMANTIC_SCHOLAR_API_KEY"
        ],
        "Optional (Future Features)": [
            "TWITTER_BEARER_TOKEN"
        ]
    }
    
    print("\\n📋 API Key Requirements:")
    print("=" * 50)
    
    for category, keys in requirements.items():
        print(f"\\n{category}:")
        for key in keys:
            print(f"  • {key}")
    
    return requirements

def test_api_endpoints():
    """Test basic connectivity to data sources"""
    print("\\n🧪 Testing Data Source Connectivity:")
    print("=" * 50)
    
    endpoints = {
        "Reddit API": "https://www.reddit.com/r/MachineLearning.json",
        "GitHub API": "https://api.github.com/search/repositories?q=ai&sort=stars",
        "Google News": "https://news.google.com/rss/search?q=artificial%20intelligence",
        "arXiv API": "http://export.arxiv.org/api/query?search_query=cat:cs.AI",
        "Hacker News": "https://hacker-news.firebaseio.com/v0/topstories.json",
        "Hugging Face": "https://huggingface.co/api/models?task=text-classification"
    }
    
    for name, url in endpoints.items():
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                print(f"✅ {name}: Connected successfully")
            else:
                print(f"⚠️  {name}: HTTP {response.status_code}")
        except Exception as e:
            print(f"❌ {name}: Connection failed - {str(e)[:50]}...")

def get_api_setup_instructions():
    """Print detailed instructions for getting each API key"""
    instructions = {
        "REDDIT_API": {
            "title": "🔴 Reddit API (REQUIRED for best data)",
            "steps": [
                "1. Go to https://www.reddit.com/prefs/apps",
                "2. Click 'Create App' or 'Create Another App'",
                "3. Choose 'script' as the app type",
                "4. Name: 'AI Hype Detector'",
                "5. Description: 'AI trend analysis tool'",
                "6. About URL: leave blank",
                "7. Redirect URI: http://localhost:8080",
                "8. Copy 'client_id' (under the app name) and 'client_secret'",
                "9. Add REDDIT_USER_AGENT = 'AIHypeDetector/1.0 (by /u/your_username)'"
            ],
            "free": True,
            "rate_limit": "60 requests/minute"
        },
        "GITHUB_API": {
            "title": "🐙 GitHub API (RECOMMENDED)",
            "steps": [
                "1. Go to https://github.com/settings/tokens",
                "2. Click 'Generate new token (classic)'",
                "3. Select scopes: 'public_repo', 'read:org', 'read:user'",
                "4. Name: 'AI Hype Detector'",
                "5. Expiration: choose your preference",
                "6. Click 'Generate token'",
                "7. Copy the token immediately (you won't see it again)"
            ],
            "free": True,
            "rate_limit": "5000 requests/hour"
        },
        "GOOGLE_NEWS_API": {
            "title": "📰 Google News API (OPTIONAL)",
            "steps": [
                "1. Go to https://developers.google.com/news-api",
                "2. Click 'Get Started'",
                "3. Create a new project or use existing",
                "4. Enable the News API",
                "5. Create credentials (API key)",
                "6. Copy the API key"
            ],
            "free": True,
            "rate_limit": "100 requests/day (free tier)"
        },
        "SEMANTIC_SCHOLAR_API": {
            "title": "📚 Semantic Scholar API (OPTIONAL)",
            "steps": [
                "1. Go to https://www.semanticscholar.org/product/api",
                "2. Sign up for a free account",
                "3. Generate an API key",
                "4. Copy the API key"
            ],
            "free": True,
            "rate_limit": "100 requests/second"
        }
    }
    
    print("\\n📖 Detailed API Setup Instructions:")
    print("=" * 60)
    
    for api_key, info in instructions.items():
        print(f"\\n{info['title']}")
        print("-" * 40)
        print(f"Rate Limit: {info['rate_limit']}")
        print(f"Free Tier: {'Yes' if info['free'] else 'No'}")
        print("\\nSetup Steps:")
        for step in info['steps']:
            print(f"  {step}")
        print()

def validate_env_file():
    """Validate that the .env file is properly formatted"""
    env_path = Path(".env")
    
    if not env_path.exists():
        print("❌ .env file not found. Run this script first to create it.")
        return False
    
    with open(env_path, 'r') as f:
        content = f.read()
    
    # Check for required keys
    required_keys = [
        "REDDIT_CLIENT_ID",
        "REDDIT_CLIENT_SECRET",
        "REDDIT_USER_AGENT"
    ]
    
    missing_keys = []
    placeholder_keys = []
    
    for key in required_keys:
        if key not in content:
            missing_keys.append(key)
        elif f"{key}=your_" in content or f"{key}=" in content and content.split(f"{key}=")[1].split("\\n")[0].strip() == "":
            placeholder_keys.append(key)
    
    if missing_keys:
        print(f"❌ Missing required keys: {', '.join(missing_keys)}")
        return False
    
    if placeholder_keys:
        print(f"⚠️  Still have placeholder values for: {', '.join(placeholder_keys)}")
        print("   Please replace with your actual API keys")
        return False
    
    print("✅ .env file looks good!")
    return True

def main():
    """Main setup function"""
    print("🚀 AI Hype Detection System - API Key Setup")
    print("=" * 50)
    
    # Create .env file if it doesn't exist
    if create_env_file():
        print("\\n📝 Next steps:")
        print("1. Edit the .env file with your API keys")
        print("2. Run this script again to validate")
        print("3. Start the application")
    
    # Show requirements
    check_api_key_requirements()
    
    # Show detailed instructions
    get_api_setup_instructions()
    
    # Test connectivity
    try:
        test_api_endpoints()
    except Exception as e:
        print(f"\\n⚠️  Could not test endpoints: {e}")
    
    # Validate if .env exists
    validate_env_file()
    
    print("\\n🎯 Priority API Keys to Get:")
    print("1. Reddit API (required for social data)")
    print("2. GitHub API (for development activity)")
    print("\\n💡 The system will work without API keys but with rate limits")
    print("   You can always add them later!")

if __name__ == "__main__":
    main()