#!/usr/bin/env python3
"""
Test script for the docs.py functionality.
This demonstrates how to use the create_notion_doc function.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.search.search import WebSearchResult
from tools.docs import create_notion_doc

def test_create_filmmaker_doc():
    """Test the filmmaker document creation functionality."""
    
    # Create a sample filmmaker for testing
    sample_filmmaker = WebSearchResult(
        name="Sarah Chen",
        role="Director",
        website="https://sarahchenfilms.com",
        email="sarah@sarahchenfilms.com",
        notable_works=["The Last Sunset", "Urban Stories", "Digital Dreams"]
    )
    
    print("Creating filmmaker overview document...")
    print(f"Filmmaker: {sample_filmmaker.name}")
    print(f"Role: {sample_filmmaker.role}")
    print(f"Website: {sample_filmmaker.website}")
    print("-" * 50)
    
    # Generate the document
    result = create_notion_doc(sample_filmmaker)
    
    if result['success']:
        print("✅ Document created successfully!")
        print(f"Filmmaker: {result['filmmaker_name']}")
        
        # Print the document content
        print("\n📄 Generated Document Content:")
        print("=" * 50)
        print(result['document_content'])
        print("=" * 50)
        
        # Print Notion page info
        notion_info = result['notion_page']
        if notion_info['success']:
            print(f"\n🔗 Notion Page Created:")
            print(f"Page ID: {notion_info['page_id']}")
            print(f"URL: {notion_info['page_url']}")
        else:
            print(f"\n⚠️ Notion Page Creation Failed:")
            print(f"Error: {notion_info['error']}")
            if 'suggestion' in notion_info:
                print(f"Suggestion: {notion_info['suggestion']}")
        
        # Print website analysis
        website_analysis = result['website_analysis']
        print(f"\n🌐 Website Analysis:")
        print(f"Has bio section: {website_analysis.get('has_bio_section', False)}")
        print(f"Has projects section: {website_analysis.get('has_projects_section', False)}")
        print(f"Has contact section: {website_analysis.get('has_contact_section', False)}")
        print(f"Content length: {website_analysis.get('content_length', 0)} characters")
        
    else:
        print("❌ Document creation failed!")
        print(f"Error: {result['error']}")
        print("\n📄 Fallback Document:")
        print("=" * 50)
        print(result['fallback_content'])
        print("=" * 50)

if __name__ == "__main__":
    test_create_filmmaker_doc()
