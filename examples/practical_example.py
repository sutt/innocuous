#!/usr/bin/env python3
"""
Practical Example: Encoding a Nostr Public Key

This example demonstrates a real-world use case for Innocuous:
encoding a Nostr pubkey into an innocuous story for censorship-resistant
communication.

Use case: In censored environments, you can share your Nostr identity
by embedding the pubkey in a seemingly innocent story that can be
posted on social media, forums, or messaging platforms.

The recipient can then decode the story to recover your Nostr pubkey
and follow you on Nostr without ever revealing the pubkey directly.

References:
- Nostr protocol: https://github.com/nostr-protocol/nostr
- Nostr pubkeys are 32-byte hex strings (npub1... bech32 format)
"""

import logging
import os
from stego_llm import main_encode, main_decode

# Setup logging
DEBUG = True
logger = logging.getLogger(__name__)
log_level = logging.DEBUG if DEBUG else logging.INFO
logging.basicConfig(level=log_level, format="")

def encode_nostr_pubkey():
    """
    Example: Encode a Nostr public key into a generated story.
    
    A Nostr pubkey is 32 bytes (256 bits). With chunk_size=2,
    we need 128 tokens to encode it. With chunk_size=3, ~86 tokens.
    """
    
    # Example Nostr pubkey (32 bytes = 64 hex chars)
    # This is a sample key - in practice you'd use your actual npub
    # npub1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq (dummy)
    # The raw 32-byte pubkey for the above npub:
    nostr_pubkey_hex = "0000000000000000000000000000000000000000000000000000000000000001"
    nostr_pubkey_bytes = bytes.fromhex(nostr_pubkey_hex)
    
    print(f"Original Nostr pubkey (hex): {nostr_pubkey_hex}")
    print(f"Original Nostr pubkey (bytes): {nostr_pubkey_bytes}")
    print(f"Length: {len(nostr_pubkey_bytes)} bytes ({len(nostr_pubkey_bytes)*8} bits)")
    
    # Parameters
    chunk_size = 2  # 2 bits per token = more natural text
    num_logprobs = 100  # Consider top 100 tokens for better quality
    
    # Creative initial prompt - a story about a traveler
    initial_prompt = (
        "An old wanderer sat by the fire, his cloak worn from countless journeys. "
        "He began to speak of a place beyond the mountains, where the air sings "
        "and the stars whisper secrets to those who listen:\n"
    )
    
    print(f"\nInitial prompt:\n{initial_prompt}")
    print(f"\nEncoding with chunk_size={chunk_size}, num_logprobs={num_logprobs}")
    print("Note: This requires a local LLM model (set INNOCUOUS_LLM_PATH env var)")
    print("See README for model setup instructions.\n")
    
    # Check if model path is set
    llm_path = os.getenv("INNOCUOUS_LLM_PATH")
    if not llm_path:
        print("⚠️  INNOCUOUS_LLM_PATH not set. Skipping actual encoding.")
        print("   Set it to your .gguf model path to run the example:")
        print("   export INNOCUOUS_LLM_PATH=/path/to/mistral-7b-instruct-v0.2.Q4_K_M.gguf")
        return
    
    try:
        # Encode the pubkey
        print("Encoding... (this may take a minute)")
        encoded_text = main_encode(
            initial_prompt=initial_prompt,
            msg=nostr_pubkey_bytes,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
            llm_path=llm_path,
        )
        
        print(f"\nEncoded text (first 500 chars):\n{encoded_text[:500]}...")
        print(f"\nFull encoded text length: {len(encoded_text)} characters")
        
        # Save to file for sharing
        with open("nostr_pubkey_story.txt", "w") as f:
            f.write(encoded_text)
        print("\nSaved encoded story to 'nostr_pubkey_story.txt'")
        
        # Decode to verify
        print("\nDecoding to verify...")
        decoded_bytes = main_decode(
            encoded_prompt=encoded_text,
            initial_prompt=initial_prompt,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
            llm_path=llm_path,
        )
        
        if decoded_bytes == nostr_pubkey_bytes:
            print("✅ Success! Decoded pubkey matches original.")
            print(f"Decoded (hex): {decoded_bytes.hex()}")
        else:
            print("❌ Decode failed - mismatch!")
            print(f"Expected: {nostr_pubkey_bytes.hex()}")
            print(f"Got:      {decoded_bytes.hex() if decoded_bytes else 'None'}")
            
    except Exception as e:
        logger.error(f"Error during encode/decode: {e}")
        print(f"Error: {e}")

def encode_url_example():
    """
    Example: Encode a URL for censorship-resistant sharing.
    
    Use case: Share a blocked website URL by hiding it in a poem.
    """
    # Example URL to encode
    url = "https://example.com/freedom-manifesto"
    url_bytes = url.encode('utf-8')
    
    print(f"\nOriginal URL: {url}")
    print(f"URL bytes: {url_bytes}")
    print(f"Length: {len(url_bytes)} bytes")
    
    chunk_size = 2
    num_logprobs = 100
    
    initial_prompt = (
        "In the garden of forgotten words, a single rose bloomed "
        "where no gardener tended. Its petals held a message:\n"
    )
    
    llm_path = os.getenv("INNOCUOUS_LLM_PATH")
    if not llm_path:
        print("⚠️  INNOCUOUS_LLM_PATH not set. Skipping actual encoding.")
        return
    
    try:
        print("Encoding URL...")
        encoded_text = main_encode(
            initial_prompt=initial_prompt,
            msg=url_bytes,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
            llm_path=llm_path,
        )
        
        print(f"\nEncoded poem (first 500 chars):\n{encoded_text[:500]}...")
        
        # Decode to verify
        print("\nDecoding to verify...")
        decoded_bytes = main_decode(
            encoded_prompt=encoded_text,
            initial_prompt=initial_prompt,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
            llm_path=llm_path,
        )
        
        if decoded_bytes == url_bytes:
            print("✅ Success! Decoded URL matches original.")
            print(f"Decoded URL: {decoded_bytes.decode('utf-8')}")
        else:
            print("❌ Decode failed!")
            
    except Exception as e:
        logger.error(f"Error during URL encode/decode: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("Innocuous Practical Examples")
    print("=" * 60)
    
    print("\n--- Example 1: Nostr Pubkey ---")
    encode_nostr_pubkey()
    
    print("\n--- Example 2: URL for Censorship Resistance ---")
    encode_url_example()
    
    print("\n" + "=" * 60)
    print("Examples complete!")
    print("=" * 60)