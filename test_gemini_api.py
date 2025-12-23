# -*- coding: utf-8 -*-
"""Test script to verify Gemini API key and model access."""
import asyncio
import sys

from agentscope.model import GeminiChatModel
from agentscope.formatter import GeminiChatFormatter
from agentscope.message import Msg


async def test_gemini_api():
    """Test Gemini API connection and model call."""
    api_key = "AIzaSyCdIEvA3gIcarZ5-T9WIE_olheD8Tez988"
    model_name = "gemini-2.5-flash"
    
    print("=" * 60)
    print("Testing Gemini API Connection")
    print("=" * 60)
    print(f"Model: {model_name}")
    print(f"API Key: {api_key[:20]}...{api_key[-10:]}")
    print()
    
    try:
        # Initialize the model and formatter
        print("1. Initializing Gemini model and formatter...")
        model = GeminiChatModel(
            model_name=model_name,
            api_key=api_key,
            stream=False,  # Use non-streaming for simpler test
        )
        formatter = GeminiChatFormatter()
        print("   ✓ Model and formatter initialized successfully")
        print()
        
        # Test a simple API call using Msg objects
        print("2. Testing API call with a simple message...")
        test_msg = Msg(
            name="user",
            role="user",
            content="Say 'Hello, this is a test!' in one sentence."
        )
        
        print(f"   Sending message: {test_msg.content}")
        
        # Format messages using the formatter
        formatted_messages = await formatter.format([test_msg])
        
        # Call the model
        response = await model(formatted_messages)
        
        print("   ✓ API call successful!")
        print()
        
        # Extract and display the response
        print("3. Response received:")
        print("-" * 60)
        if response.content:
            for block in response.content:
                if hasattr(block, 'text'):
                    print(f"   {block.text}")
                elif hasattr(block, 'thinking'):
                    print(f"   [Thinking]: {block.thinking}")
        
        if response.usage:
            print()
            print("4. Usage information:")
            print(f"   Input tokens: {response.usage.input_tokens}")
            print(f"   Output tokens: {response.usage.output_tokens}")
            print(f"   Time: {response.usage.time:.2f}s")
        
        print()
        print("=" * 60)
        print("✓ All tests passed! Gemini API is working correctly.")
        print("=" * 60)
        return True
        
    except ImportError as e:
        print("✗ Import Error:")
        print(f"   {str(e)}")
        print()
        print("   Please install the required package:")
        print("   pip install -q -U google-genai")
        return False
        
    except Exception as e:
        print("✗ Error occurred:")
        print(f"   Type: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        print()
        
        # Provide helpful error messages
        error_str = str(e).lower()
        if "api key" in error_str or "authentication" in error_str or "401" in error_str:
            print("   → This looks like an API key authentication error.")
            print("   → Please check if your API key is valid.")
        elif "quota" in error_str or "429" in error_str:
            print("   → This looks like a quota/rate limit error.")
            print("   → You may have exceeded your API quota.")
        elif "model" in error_str or "not found" in error_str:
            print("   → This looks like a model name error.")
            print("   → Please check if 'gemini-2.5-flash' is the correct model name.")
        elif "timeout" in error_str or "connection" in error_str:
            print("   → This looks like a network/connection error.")
            print("   → Please check your internet connection.")
        
        print()
        print("=" * 60)
        print("✗ Test failed!")
        print("=" * 60)
        return False


if __name__ == "__main__":
    success = asyncio.run(test_gemini_api())
    sys.exit(0 if success else 1)

