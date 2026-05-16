# Chatterbox Multi-vocal Script Formatting Guide

When using the **Multi-vocal Mode** in the Audiobook Generator GUI, you need a consistent way to tell the program which character is speaking. The script format is designed to be simple, human-readable, and easy to write.

## How It Works

The system uses **Speaker Tags** to assign different parts of the text to different voice samples. 

### Speaker Tags Syntax
To indicate a speaker change, type their name inside square brackets `[]` on a new line.

```markdown
[Narrator]
The sun was setting behind the digital mountains.

[Alice]
We need to hurry before the connection drops!
```

### The Rules
1. **Bracket Format:** The speaker tag must be on its own line, enclosed in square brackets (e.g., `[Character Name]`).
2. **Matching GUI Names:** The name inside the brackets **must exactly match** the name you type into the "Speaker Name" field in the GUI. 
   * *Example:* If your tag is `[Alice]`, you must have a speaker named "Alice" in the GUI.
3. **No Inline Tags:** Do not put tags in the middle of a paragraph. Always start a new line.
   * ❌ *Wrong:* `Hello there, [John] how are you?`
   * ✅ *Right:* 
     ```
     [John]
     Hello there, how are you?
     ```
4. **Default Voice:** Any text that appears *before* the very first speaker tag will be spoken by the first voice in your GUI list (often treated as the Narrator/Default). If the system finds a tag for a character that isn't mapped in your GUI, it will also fall back to the default voice.

## Workflow Example

1. Open the **Audiobook Generator GUI**.
2. Check the **"Enable Multi-vocal Mode"** box.
3. In the first voice row, change the name to `Narrator` and select your narrator voice sample.
4. Click **"+ Add Speaker"**.
5. In the second row, type `Alice` and select Alice's voice sample.
6. Click **"+ Add Speaker"** again.
7. In the third row, type `Bob` and select Bob's voice sample.
8. Select your formatted text file (see `example_multivoice_script.md` for a reference).
9. Click **Generate**.

The system will automatically slice your markdown file, generate the audio for each character using their assigned voice, and name the output files clearly (e.g., `Chapter_1_part_001_Narrator.wav`, `Chapter_1_part_002_Alice.wav`).
