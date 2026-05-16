import torchaudio as ta
import torch
import os
import re
import time

from chatterbox.tts_turbo import ChatterboxTurboTTS

# Configuration
VOICE_SAMPLE_PATH = "voice_sample.wav"
MAX_CHUNK_LENGTH = 280 # Approximately 280 characters to stay well under 300 and ensure sentence breaks

def split_text_into_chunks(text, max_length):
    chunks = []
    current_start = 0
    while current_start < len(text):
        if len(text) - current_start <= max_length:
            chunks.append(text[current_start:])
            break

        # Find a good breaking point (punctuation) within the max_length limit
        potential_chunk = text[current_start : current_start + max_length]
        
        # Look for the last punctuation mark
        break_points = [m.start() for m in re.finditer(r'[.!?]', potential_chunk)]
        
        if break_points:
            # Use the last punctuation mark as the break point
            last_punctuation_index = break_points[-1]
            chunk = potential_chunk[:last_punctuation_index + 1]
            chunks.append(chunk.strip())
            current_start += len(chunk)
        else:
            # If no punctuation, try to find a space near the end to avoid breaking words
            last_space_index = potential_chunk.rfind(' ')
            if last_space_index != -1 and last_space_index > max_length * 0.7: # Prefer space towards the end
                chunk = potential_chunk[:last_space_index + 1]
                chunks.append(chunk.strip())
                current_start += len(chunk)
            else:
                # Fallback: force break at max_length if no good break found
                chunk = potential_chunk
                chunks.append(chunk.strip())
                current_start += len(chunk)
        
        # Clean up any leading/trailing whitespace after a break
        while current_start < len(text) and text[current_start].isspace():
            current_start += 1
            
    return [chunk for chunk in chunks if chunk] # Filter out empty chunks

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python automate_audiobook_generation.py <path_to_markdown_file>")
        sys.exit(1)

    markdown_file_path = sys.argv[1]
    
    if not os.path.exists(markdown_file_path):
        print(f"Error: Markdown file not found at {markdown_file_path}")
        sys.exit(1)

    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audiobook_parts")
    os.makedirs(output_dir, exist_ok=True)

    # Extract chapter name from filename (e.g., "CHAPTER 1_ SHA'VESH'NAAK.md" -> "CHAPTER_1_SHA_VESH_NAAK")
    chapter_name = os.path.basename(markdown_file_path).replace('.md', '').replace(' ', '_').replace("'", "")

    print(f"Reading chapter from: {markdown_file_path}")
    with open(markdown_file_path, "r", encoding="utf-8") as f:
        full_text = f.read()

    print("Splitting text into manageable chunks...")
    text_chunks = split_text_into_chunks(full_text, MAX_CHUNK_LENGTH)
    print(f"Divided into {len(text_chunks)} parts.")

    # Load Chatterbox model once
    print(f"Loading ChatterboxTurboTTS model...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxTurboTTS.from_pretrained(device=device)
    print(f"Model loaded successfully on device: {device}")

    # Ensure voice sample path is absolute or relative to the script's execution directory
    current_script_dir = os.path.dirname(os.path.abspath(__file__))
    absolute_voice_sample_path = os.path.join(current_script_dir, VOICE_SAMPLE_PATH)

    for i, chunk in enumerate(text_chunks):
        part_number = i + 1
        output_filename = f"{chapter_name}_part_{part_number:03d}.wav"
        absolute_output_path = os.path.join(output_dir, output_filename)

        print(f"Generating audio for part {part_number}/{len(text_chunks)}...")
        print(f"  Text (first 100 chars): {chunk[:100]}...")
        print(f"  Output file: {output_filename}")

        try:
            wav = model.generate(chunk, audio_prompt_path=absolute_voice_sample_path)
            ta.save(absolute_output_path, wav, model.sr)
            print(f"Successfully generated {output_filename}")
        except Exception as e:
            print(f"Error generating audio for part {part_number}: {e}")
            # Optionally, save the problematic chunk to a text file for debugging
            with open(os.path.join(output_dir, f"{chapter_name}_part_{part_number:03d}_error.txt"), "w", encoding="utf-8") as err_f:
                err_f.write(chunk)
            print(f"Problematic text saved to {chapter_name}_part_{part_number:03d}_error.txt")
            # Decide whether to continue or stop on error
            continue # Continue to the next part even if one fails
            # sys.exit(1) # Uncomment to stop on first error

        if i < len(text_chunks) - 1:
            print(f"Waiting 3 seconds before next part...")
            time.sleep(3)

    print("Audiobook generation process complete!")
