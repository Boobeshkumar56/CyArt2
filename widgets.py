# widgets.py
import tkinter as tk
from theme import CARD_BG, NEON_ACCENT, NEON_TEXT, NEON_BG


class TriangleButton(tk.Label):
    """Smooth animated triangle button for command execution"""
    
    def __init__(self, parent, command=None, **kwargs):
        # Default styling for smooth triangle button
        default_kwargs = {
            'text': '▶',
            'font': ('JetBrains Mono', 14, 'bold'),
            'bg': CARD_BG,
            'fg': NEON_ACCENT,
            'cursor': 'hand2',
            'padx': 8,
            'pady': 4,
            'relief': 'flat',
            'bd': 0,
            'width': 3,
            'height': 1
        }
        
        # Merge with user provided kwargs
        final_kwargs = {**default_kwargs, **kwargs}
        super().__init__(parent, **final_kwargs)
        
        # Store command and original colors
        self.command = command
        self.original_bg = final_kwargs['bg']
        self.original_fg = final_kwargs['fg']
        
        # Bind smooth hover animations
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        
    def _on_click(self, e):
        if self.command:
            self.command()
        
    def _on_enter(self, e):
        # Smooth hover animation
        self._animate_color_change(NEON_TEXT, NEON_ACCENT, 150)
        
    def _on_leave(self, e):
        # Smooth unhover animation
        self._animate_color_change(self.original_fg, self.original_bg, 150)
        
    def _on_press(self, e):
        # Quick press effect
        self.config(fg=NEON_BG, bg=NEON_TEXT)
        
    def _on_release(self, e):
        # Return to hover state
        self.config(fg=NEON_TEXT, bg=NEON_ACCENT)
        
    def _animate_color_change(self, target_fg, target_bg, duration_ms):
        """Smooth color transition animation"""
        self.config(fg=target_fg, bg=target_bg)
        # Add a subtle glow effect
        if target_bg == NEON_ACCENT:
            self.config(relief='solid', bd=1, highlightbackground=NEON_ACCENT)
