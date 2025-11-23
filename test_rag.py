"""
Test script to verify RAG system functionality
"""
import asyncio
import sys
from agent_sdk import ask_agent_sdk


async def test_rag():
    """Test the RAG system with sample queries"""
    
    print("=" * 60)
    print("Testing RAG System - INFO TAX SQUARE ACADEMY")
    print("=" * 60)
    
    # Test cases
    test_queries = [
        {
            "name": "Greeting Test",
            "messages": [{"role": "user", "content": "Hello"}]
        },
        {
            "name": "Tax Question Test",
            "messages": [{"role": "user", "content": "What is income tax?"}]
        },
        {
            "name": "Document Search Test",
            "messages": [{"role": "user", "content": "Tell me about tax deductions"}]
        },
        {
            "name": "General Tax Info Test",
            "messages": [{"role": "user", "content": "What services does INFO TAX SQUARE ACADEMY provide?"}]
        }
    ]
    
    results = []
    
    for i, test in enumerate(test_queries, 1):
        print(f"\n{'=' * 60}")
        print(f"Test {i}/{len(test_queries)}: {test['name']}")
        print(f"{'=' * 60}")
        print(f"Query: {test['messages'][0]['content']}")
        print(f"\nProcessing...")
        
        try:
            response = await ask_agent_sdk(test['messages'])
            print(f"\n✓ SUCCESS")
            print(f"\nResponse ({len(response)} chars):")
            print("-" * 60)
            print(response)
            print("-" * 60)
            results.append({
                "test": test['name'],
                "status": "PASS",
                "response_length": len(response),
                "query": test['messages'][0]['content']
            })
        except Exception as e:
            print(f"\n✗ FAILED")
            print(f"Error: {str(e)}")
            results.append({
                "test": test['name'],
                "status": "FAIL",
                "error": str(e),
                "query": test['messages'][0]['content']
            })
    
    # Summary
    print(f"\n\n{'=' * 60}")
    print("TEST SUMMARY")
    print(f"{'=' * 60}")
    
    passed = sum(1 for r in results if r['status'] == 'PASS')
    failed = sum(1 for r in results if r['status'] == 'FAIL')
    
    print(f"\nTotal Tests: {len(results)}")
    print(f"Passed: {passed} ✓")
    print(f"Failed: {failed} ✗")
    print(f"Success Rate: {(passed/len(results)*100):.1f}%")
    
    print(f"\n{'=' * 60}")
    print("DETAILED RESULTS")
    print(f"{'=' * 60}")
    
    for i, result in enumerate(results, 1):
        status_icon = "✓" if result['status'] == 'PASS' else "✗"
        print(f"\n{i}. {status_icon} {result['test']}")
        print(f"   Query: {result['query']}")
        if result['status'] == 'PASS':
            print(f"   Response Length: {result['response_length']} characters")
        else:
            print(f"   Error: {result.get('error', 'Unknown error')}")
    
    print(f"\n{'=' * 60}")
    
    # Final verdict
    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Your RAG system is working correctly.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please review the errors above.")
    
    print(f"{'=' * 60}\n")
    
    return passed == len(results)


if __name__ == "__main__":
    try:
        success = asyncio.run(test_rag())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
