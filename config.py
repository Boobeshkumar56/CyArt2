# config.py
"""
Configuration file for CYART terminal with Gemini AI response generation using curl
"""

import os
import subprocess
import json
from typing import Optional

# Gemini API configuration
GEMINI_API_KEY = os.getenv('GENAI_API_KEY', '')
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent"

def generate_response(prompt: str, max_tokens: int = 1000, temperature: float = 0.7) -> str:
    """
    Generate AI response using Gemini API via curl
    
    Args:
        prompt: The input prompt for the AI
        max_tokens: Maximum tokens in response
        temperature: Response creativity (0.0 to 1.0)
        
    Returns:
        AI generated response string
    """
    
    # Check if Gemini API key is available
    if not GEMINI_API_KEY:
        return "ERROR: No API key found. Please set the GENAI_API_KEY environment variable."
    
    try:
        # Prepare the request payload for Gemini
        payload = {
            "contents": [{
                "role": "user",
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens
            }
        }
        
        # Use curl to make the API request
        curl_command = [
            'curl', '-s', '-X', 'POST',
            f'{GEMINI_API_URL}?key={GEMINI_API_KEY}',
            '-H', 'Content-Type: application/json',
            '-d', json.dumps(payload)
        ]
        
        # Execute curl command
        result = subprocess.run(
            curl_command,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Add error handling and automatic fallback to simpler JSON
        if result.returncode == 0:
            try:
                # Parse the JSON response
                response_data = json.loads(result.stdout)
                
                # Extract the generated text
                if 'candidates' in response_data and response_data['candidates']:
                    candidate = response_data['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        return candidate['content']['parts'][0]['text'].strip()
                
                # If there's an error in the response
                if 'error' in response_data:
                    error_msg = response_data.get('error', {}).get('message', 'Unknown error')
                    print(f"API Error: {error_msg}")
                    
                    # Try a simpler API call as fallback
                    return _execute_simple_api_call(prompt, max_tokens, temperature)
                
                # If we can't parse the response, return error message
                return "Sorry, I couldn't generate a proper response. Please try again."
            
            except json.JSONDecodeError:
                print(f"JSON decode error, trying simpler API call")
                return _execute_simple_api_call(prompt, max_tokens, temperature)
            
        else:
            # Curl command failed
            print(f"Curl error: {result.stderr}")
            return _execute_simple_api_call(prompt, max_tokens, temperature)
            
    except Exception as e:
        print(f"Error with Gemini API: {e}")
        return _execute_simple_api_call(prompt, max_tokens, temperature)

def _execute_simple_api_call(prompt: str, max_tokens: int = 1000, temperature: float = 0.7) -> str:
    """Simplified API call to Google Generative AI API"""
    try:
        # Simpler payload format for API v1
        payload = {
            "prompt": {"text": prompt},
            "temperature": temperature,
            "maxOutputTokens": max_tokens
        }
        
        # Use curl with simplified parameters
        curl_command = [
            'curl', '-s', '-X', 'POST',
            f'https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent?key={GEMINI_API_KEY}',
            '-H', 'Content-Type: application/json',
            '-d', json.dumps(payload)
        ]
        
        # Execute curl command
        result = subprocess.run(
            curl_command,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            # Try to parse the response
            try:
                response_data = json.loads(result.stdout)
                
                # Handle various response formats
                if 'candidates' in response_data:
                    return response_data['candidates'][0].get('content', {}).get('parts', [{}])[0].get('text', '')
                elif 'text' in response_data:
                    return response_data['text']
                else:
                    # Last resort: return the raw JSON as string for debugging
                    return f"API response format changed: {result.stdout[:200]}..."
            except:
                # If all parsing attempts fail, return the raw output
                return result.stdout
                
        # Curl command failed, provide the error
        return f"All API attempts failed. Last error: {result.stderr}"
        
    except Exception as e:
        # Last fallback: return a helpful message with intelligent responses for common queries
        return f"Unable to reach Google AI API: {str(e)}. Try setting your API key with 'export GENAI_API_KEY=your_key'."

# Configuration constants
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 1000

def set_api_key(api_key: str) -> None:
    """
    Set the Gemini API key
    
    Args:
        api_key: The Gemini API key to use
    """
    global GEMINI_API_KEY
    GEMINI_API_KEY = api_key
    os.environ['GENAI_API_KEY'] = api_key

def is_api_available() -> bool:
    """Check if Gemini API is available"""
    return bool(GEMINI_API_KEY)

def test_api_connection() -> bool:
    """Test if we can connect to Gemini API"""
    if not GEMINI_API_KEY:
        return False
    
    try:
        test_response = generate_response("Hello, this is a test.")
        return "API Error" not in test_response and "Exception occurred" not in test_response
    except:
        return False
