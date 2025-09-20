# main.py
import tkinter as tk
import os
from theme import NEON_BG
from gui_terminal import GuiTerminal
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Set API key explicitly if present in .env file
api_key = os.getenv('GENAI_API_KEY')
if api_key:
    os.environ['GENAI_API_KEY'] = api_key
    print(f"API key loaded successfully")
else:
    print("Warning: GENAI_API_KEY not found in environment variables")


def _fade_in_window(root, alpha):
    """Smooth window fade-in animation"""
    if alpha < 0.98:
        alpha += 0.05
        root.attributes('-alpha', alpha)
        root.after(30, lambda: _fade_in_window(root, alpha))
    else:
        root.attributes('-alpha', 0.98)


def main():
    root = tk.Tk()
    
    # Enhanced window styling with modern aesthetics
    root.geometry("1200x900")
    root.minsize(1000, 700)
    root.title("CYART AI Terminal")
    root.configure(bg=NEON_BG)
    
    # Modern window properties with glass effects
    try:
        root.wm_attributes('-alpha', 0.98)  # Subtle transparency
        # Add blur effect if supported
        if hasattr(root, 'wm_attributes'):
            try:
                root.wm_attributes('-transparentcolor', 'grey')
            except:
                pass
    except:
        pass
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    # Create and run the enhanced application
    app = GuiTerminal(root)
    
    # Smooth startup animation
    root.attributes('-alpha', 0)
    root.after(100, lambda: _fade_in_window(root, 0))
    
    root.mainloop()


if __name__ == '__main__':
    main()
