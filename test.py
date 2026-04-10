import ollama
import time
import sys

model="mapler/gpt2"


prompt = input("Enter your prompt: ").strip()

print(f"\nGenerating response with {model}...\n")
print("-" * 50)

start_time = time.time()
token_count = 0

try:
    response = ollama.generate(
            model=model,
            prompt=prompt,
            stream=True
        )
    for chunk in response:
        text = chunk.get("response", "")
        sys.stdout.write(text)
        sys.stdout.flush()
        token_count += len(text.split())
    end_time = time.time()
    elapsed_time = end_time - start_time

    print("\n" + "-" * 50 + "\n\n")
    print("Generation Stats:")
    print(f"  Model: {model}")
    print(f"  Time elapsed: {elapsed_time:.2f}s")
    print(f"  Tokens: {token_count}")
    print(f"  Tokens/sec: {token_count / elapsed_time:.2f}")

except Exception as e:
    print(f"\nError: {e}")

