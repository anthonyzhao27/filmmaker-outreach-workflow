#!/usr/bin/env python3
"""
Main function for the filmmaker outreach workflow.
This demonstrates the complete process from searching for filmmakers to creating Notion documents.
"""

import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from tools.search.search import run_web_search, post_to_notion
from tools.docs import create_notion_doc

def main():
    """Main workflow function."""
    print("🎬 Filmmaker Outreach Workflow")
    print("=" * 50)
    
    # Step 1: Search for filmmakers
    print("🔍 Searching for filmmakers in Toronto...")
    try:
        results = run_web_search(city="Toronto", count=1)
        print(f"✅ Found {len(results.results)} filmmaker(s)")
        
        if not results.results:
            print("❌ No filmmakers found. Exiting.")
            return
            
        filmmaker = results.results[0]
        print(f"📋 Selected filmmaker: {filmmaker.name}")
        print(f"   Role: {filmmaker.role}")
        print(f"   Website: {filmmaker.website}")
        print(f"   Email: {filmmaker.email}")
        
    except Exception as e:
        print(f"❌ Search failed: {e}")
        return
    
    # Step 2: Create comprehensive document
    print("\n📄 Creating comprehensive filmmaker overview...")
    try:
        doc_result = create_notion_doc(filmmaker)
        
        if doc_result['success']:
            print("✅ Document created successfully!")
            print(f"📝 Generated overview for: {doc_result['filmmaker_name']}")
            
            # Print a preview of the document
            print("\n📋 Document Preview:")
            print("-" * 30)
            lines = doc_result['document_content'].split('\n')[:10]  # First 10 lines
            for line in lines:
                print(line)
            print("... (truncated)")
            print("-" * 30)
            
            # Check Notion page creation
            notion_info = doc_result['notion_page']
            if notion_info['success']:
                print(f"🔗 Notion page created: {notion_info['page_url']}")
            else:
                print(f"⚠️ Notion page creation failed: {notion_info['error']}")
                
        else:
            print(f"❌ Document creation failed: {doc_result['error']}")
            print("📄 Using fallback document...")
            print(doc_result['fallback_content'][:200] + "...")
            
    except Exception as e:
        print(f"❌ Document creation failed: {e}")
    
    # Step 3: Post to Notion database
    print("\n📊 Posting filmmaker to Notion database...")
    try:
        notion_id = post_to_notion(filmmaker)
        print(f"✅ Notion entry created with ID: {notion_id}")
        
    except Exception as e:
        print(f"❌ Notion posting failed: {e}")
    
    print("\n🎉 Workflow completed!")
    print("\nNext steps:")
    print("- Review the generated filmmaker overview")
    print("- Check the Notion database entry")
    print("- Prepare outreach email if contact info is available")
    print("- Schedule follow-up if needed")

if __name__ == "__main__":
    main()
