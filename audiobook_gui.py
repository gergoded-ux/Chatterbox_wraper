import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import os
import json

SCRIPT_PATH = r"C:\Users\gergo\.openclaw\workspace\chatterbox\automate_audiobook_generation.py"

class AudiobookGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Audiobook Generator GUI")
        # Allow dynamic resizing vertically
        self.root.geometry("650x500")
        
        self.text_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.language_var = tk.StringVar(value="English")
        self.multi_vocal_var = tk.BooleanVar(value=False)
        
        self.voice_entries = [] # List of tuples: (speaker_name_var, voice_path_var, row_frame, name_entry)
        
        self.setup_ui()
        
    def setup_ui(self):
        padding = {'padx': 10, 'pady': 5}
        
        # -- Top Frame: General Settings --
        top_frame = tk.Frame(self.root)
        top_frame.pack(fill=tk.X, pady=10)
        
        # Text File
        tk.Label(top_frame, text="Text File (.txt/.md):").grid(row=0, column=0, sticky="e", **padding)
        tk.Entry(top_frame, textvariable=self.text_var, width=50, state="readonly").grid(row=0, column=1, **padding)
        tk.Button(top_frame, text="Browse...", command=self.select_text_file).grid(row=0, column=2, **padding)
        
        # Output Location
        tk.Label(top_frame, text="Output Folder:").grid(row=1, column=0, sticky="e", **padding)
        tk.Entry(top_frame, textvariable=self.output_var, width=50, state="readonly").grid(row=1, column=1, **padding)
        tk.Button(top_frame, text="Browse...", command=self.select_output_dir).grid(row=1, column=2, **padding)
        
        # Language
        tk.Label(top_frame, text="Language:").grid(row=2, column=0, sticky="e", **padding)
        self.languages = {"English": "en", "French": "fr", "Spanish": "es", "German": "de", "Japanese": "ja", "Chinese": "zh"}
        language_menu = tk.OptionMenu(top_frame, self.language_var, *self.languages.keys())
        language_menu.config(width=15)
        language_menu.grid(row=2, column=1, sticky="w", **padding)
        
        # Multi-vocal Checkbox
        tk.Checkbutton(top_frame, text="Enable Multi-vocal Mode", variable=self.multi_vocal_var, command=self.toggle_multi_vocal).grid(row=3, column=1, sticky="w", **padding)
        
        # -- Middle Frame: Voices --
        self.voices_container = tk.LabelFrame(self.root, text="Voice Configuration")
        self.voices_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Inner frame to hold rows
        self.voices_frame = tk.Frame(self.voices_container)
        self.voices_frame.pack(fill=tk.X)
        
        # Initial voice (Default / Speaker 1)
        self.add_voice_row("Default")
        
        # Add Voice Button (only useful in multi-vocal mode)
        self.add_voice_btn = tk.Button(self.voices_container, text="+ Add Speaker", command=lambda: self.add_voice_row(""))
        
        # Initialize UI state
        self.toggle_multi_vocal()
        
        # -- Bottom Frame: Run Button --
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(bottom_frame, text="Generate Audiobook", command=self.run_script, bg="green", fg="white", font=("Arial", 11, "bold")).pack(pady=10)

    def select_text_file(self):
        filename = filedialog.askopenfilename(
            title="Select Text/Markdown File",
            filetypes=[("Text/Markdown Files", "*.txt *.md"), ("All Files", "*.*")]
        )
        if filename:
            self.text_var.set(filename)

    def select_output_dir(self):
        dirname = filedialog.askdirectory(title="Select Output Directory")
        if dirname:
            self.output_var.set(dirname)
            
    def select_voice_file(self, string_var):
        filename = filedialog.askopenfilename(
            title="Select Voice Sample",
            filetypes=[("Audio Files", "*.wav *.mp3 *.flac *.ogg"), ("All Files", "*.*")]
        )
        if filename:
            string_var.set(filename)

    def add_voice_row(self, initial_name):
        row_frame = tk.Frame(self.voices_frame)
        row_frame.pack(fill=tk.X, pady=2)
        
        name_var = tk.StringVar(value=initial_name)
        path_var = tk.StringVar()
        
        # If not multi-vocal, the name entry is disabled and just says "Default"
        name_entry = tk.Entry(row_frame, textvariable=name_var, width=15)
        name_entry.pack(side=tk.LEFT, padx=(5, 5))
        
        if not self.multi_vocal_var.get():
            name_entry.config(state="disabled")
            
        tk.Entry(row_frame, textvariable=path_var, width=45, state="readonly").pack(side=tk.LEFT, padx=5)
        tk.Button(row_frame, text="Browse...", command=lambda: self.select_voice_file(path_var)).pack(side=tk.LEFT, padx=5)
        
        # Don't allow deleting the first default row
        if len(self.voice_entries) > 0:
            tk.Button(row_frame, text="X", fg="red", command=lambda rf=row_frame, nv=name_var, pv=path_var: self.remove_voice_row(rf)).pack(side=tk.LEFT, padx=5)
            
        self.voice_entries.append((name_var, path_var, row_frame, name_entry))
        
    def remove_voice_row(self, row_frame):
        row_frame.destroy()
        self.voice_entries = [e for e in self.voice_entries if e[2] != row_frame]
        
    def toggle_multi_vocal(self):
        is_multi = self.multi_vocal_var.get()
        
        # Update the first row's entry state
        if len(self.voice_entries) > 0:
            first_name_var, first_path_var, first_row_frame, first_name_entry = self.voice_entries[0]
            if is_multi:
                first_name_entry.config(state="normal")
                if first_name_var.get() == "Default":
                    first_name_var.set("Narrator") # A sensible default for multivocal
            else:
                first_name_var.set("Default")
                first_name_entry.config(state="disabled")
                
                # Remove all other rows
                for entry in self.voice_entries[1:]:
                    entry[2].destroy()
                self.voice_entries = [self.voice_entries[0]]
                
        if is_multi:
            self.add_voice_btn.pack(pady=5)
        else:
            self.add_voice_btn.pack_forget()

    def run_script(self):
        text_file = self.text_var.get().strip()
        output_dir = self.output_var.get().strip()
        language_id = self.languages[self.language_var.get()]
        
        if not text_file or not output_dir:
            messagebox.showerror("Error", "Please select a text file and an output directory.")
            return
            
        # Validate voices
        voice_map = {}
        default_voice = ""
        
        for name_var, path_var, _, _ in self.voice_entries:
            name = name_var.get().strip()
            path = path_var.get().strip()
            
            if not path:
                messagebox.showerror("Error", f"Please select a voice sample for '{name}'.")
                return
                
            if name == "Default" or (len(self.voice_entries) == 1 and not default_voice):
                default_voice = path
            
            voice_map[name] = path
            
        if not os.path.exists(SCRIPT_PATH):
            messagebox.showerror("Error", f"Could not find the generation script at:\n{SCRIPT_PATH}")
            return

        # Prepare arguments
        args = [
            f'"{SCRIPT_PATH}"',
            f'"{text_file}"',
            "--output_dir", f'"{output_dir}"',
            "--language_id", f'"{language_id}"'
        ]
        
        if default_voice:
            args.extend(["--voice_sample", f'"{default_voice}"'])
            
        if self.multi_vocal_var.get():
            voice_map_path = os.path.join(output_dir, "voice_map.json")
            with open(voice_map_path, "w", encoding="utf-8") as f:
                json.dump(voice_map, f, indent=4)
            args.extend(["--voice_map_file", f'"{voice_map_path}"'])

        # Create a batch file to keep the window open so we can see errors
        bat_path = os.path.join(output_dir, "run_generation.bat")
        # Use full path to python inside the conda environment directly to bypass activation issues
        python_exe = r"C:\Users\gergo\miniconda3\envs\chatterbox\python.exe"
        with open(bat_path, "w", encoding="utf-8") as f:
            f.write("@echo off\n")
            f.write("echo Starting Audiobook Generation...\n")
            f.write(f'"{python_exe}" {" ".join(args)}\n')
            f.write("echo.\n")
            f.write("echo Finished running generation script.\n")
            f.write("pause\n")

        try:
            # Start the batch file in a new console window
            subprocess.Popen(["cmd.exe", "/c", "start", '""', bat_path])
            messagebox.showinfo("Success", "Audiobook generation started! A new console window has opened.\n\nIt will stay open when finished so you can see any errors if it fails.")
        except Exception as e:
            messagebox.showerror("Execution Error", f"An error occurred:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = AudiobookGUI(root)
    root.mainloop()
