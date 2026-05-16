import torchaudio as ta
import torch
import os
import re
import time

from chatterbox.tts_turbo import ChatterboxTurboTTS
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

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

def parse_multivoice_text(text, default_speaker="Default"):
    blocks = []
    # Pattern: Line starts with [, has characters not ], then ], optionally followed by whitespace
    pattern = re.compile(r'^\[([^\]]+)\][ \t]*\n?', re.MULTILINE)
    
    matches = list(pattern.finditer(text))
    
    if not matches:
        return [{'speaker': default_speaker, 'text': text.strip()}]
        
    if matches[0].start() > 0:
        first_text = text[:matches[0].start()].strip()
        if first_text:
            blocks.append({'speaker': default_speaker, 'text': first_text})
            
    for i, match in enumerate(matches):
        speaker = match.group(1).strip()
        start_idx = match.end()
        end_idx = matches[i+1].start() if i + 1 < len(matches) else len(text)
        
        block_text = text[start_idx:end_idx].strip()
        if block_text:
            blocks.append({'speaker': speaker, 'text': block_text})
            
    return blocks

if __name__ == "__main__":
    import argparse
    import sys
    import json

    parser = argparse.ArgumentParser(description="Automate audiobook generation using ChatterboxTurboTTS.")
    parser.add_argument("markdown_file", help="Path to the markdown or text file to process")
    parser.add_argument("--voice_sample", help="Path to the default voice sample audio file", default="voice_sample.wav")
    parser.add_argument("--voice_map_file", help="Path to JSON file mapping speaker names to voice sample paths", default="")
    parser.add_argument("--output_dir", help="Directory to save the generated audio parts", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "audiobook_parts"))
    parser.add_argument("--language_id", help="Language ID (e.g., 'en', 'fr')", default='en')
    
    args = parser.parse_args()

    markdown_file_path = args.markdown_file
    
    if not os.path.exists(markdown_file_path):
        print(f"Error: Markdown file not found at {markdown_file_path}")
        sys.exit(1)

    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    # Extract chapter name from filename (e.g., "CHAPTER 1_ SHA'VESH'NAAK.md" -> "CHAPTER_1_SHA_VESH_NAAK")
    chapter_name = os.path.basename(markdown_file_path).replace('.md', '').replace('.txt', '').replace(' ', '_').replace("'", "")

    print(f"Reading chapter from: {markdown_file_path}")
    with open(markdown_file_path, "r", encoding="utf-8") as f:
        full_text = f.read()

    print("Parsing text for multiple speakers...")
    voice_map = {}
    if args.voice_map_file and os.path.exists(args.voice_map_file):
        with open(args.voice_map_file, 'r', encoding='utf-8') as f:
            voice_map = json.load(f)
            
    default_voice = args.voice_sample
    
    speaker_blocks = parse_multivoice_text(full_text, default_speaker="Default")
    
    print("Splitting text blocks into manageable chunks...")
    final_chunks = []
    for block in speaker_blocks:
        chunks = split_text_into_chunks(block['text'], MAX_CHUNK_LENGTH)
        for chunk in chunks:
            final_chunks.append({'speaker': block['speaker'], 'text': chunk})
            
    print(f"Divided into {len(final_chunks)} total parts across {len(speaker_blocks)} speaker blocks.")

    # Load appropriate Chatterbox model once
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.language_id == 'en':
        print(f"Loading ChatterboxTurboTTS model...")
        model = ChatterboxTurboTTS.from_pretrained(device=device)
    else:
        print(f"Loading ChatterboxMultilingualTTS model for language: {args.language_id}...")
        model = ChatterboxMultilingualTTS.from_pretrained(device=device)
    print(f"Model loaded successfully on device: {device}")

    for i, chunk_info in enumerate(final_chunks):
        speaker = chunk_info['speaker']
        chunk = chunk_info['text']
        part_number = i + 1
        output_filename = f"{chapter_name}_part_{part_number:03d}_{speaker.replace(' ', '_')}.wav"
        absolute_output_path = os.path.join(output_dir, output_filename)
        
        # Determine the voice sample to use
        if speaker in voice_map:
            current_voice_sample = voice_map[speaker]
        else:
            current_voice_sample = default_voice
            
        absolute_voice_sample_path = os.path.abspath(current_voice_sample)

        print(f"Generating audio for part {part_number}/{len(final_chunks)} (Speaker: {speaker})...")
        print(f"  Text (first 100 chars): {chunk[:100]}...")
        print(f"  Voice sample: {absolute_voice_sample_path}")
        print(f"  Output file: {output_filename}")

        try:
            if args.language_id == 'en':
                wav = model.generate(chunk, audio_prompt_path=absolute_voice_sample_path)
            else:
                wav = model.generate(chunk, audio_prompt_path=absolute_voice_sample_path, language_id=args.language_id)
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

        if i < len(final_chunks) - 1:
            print(f"Waiting 3 seconds before next part...")
            time.sleep(3)

    print("Audiobook generation process complete!")
