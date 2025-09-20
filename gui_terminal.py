# gui_terminal.py
import threading
import queue
import time
import os
import re
import subprocess
import tkinter as tk
from tkinter import font, ttk
from datetime import datetime
from config import generate_response
from theme import *
from widgets import TriangleButton
from todo_manager import TodoManager, TaskPriority, TaskStatus
from security_manager import SecurityManager, RiskLevel


class GuiTerminal:
    def __init__(self, root):
        self.root = root
        self.root.title("CYART AI Terminal")
        self.root.configure(bg=NEON_BG)
        self.queue = queue.Queue()
        
        # Initialize mode
        self.current_mode = tk.StringVar(value="agent")  # "agent" or "ask"
        
        # Initialize RAG system, todo manager, and security manager
        try:
            from rag_system import RAGChatHistory
            self.rag_history = RAGChatHistory()
            print("RAG system initialized successfully!")
        except Exception as e:
            print(f"RAG system initialization failed: {e}")
            self.rag_history = None
        
        self.todo_manager = TodoManager()
        self.security_manager = SecurityManager()
        self.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Modern fonts with better sizing
        try:
            self.mono_font = font.Font(family="JetBrains Mono", size=12, weight="normal")
            self.bold_font = font.Font(family="JetBrains Mono", size=13, weight="bold")
            self.default_font = font.Font(family="JetBrains Mono", size=11, weight="normal")
            self.title_font = font.Font(family="JetBrains Mono", size=14, weight="bold")
            self.small_font = font.Font(family="JetBrains Mono", size=10, weight="normal")
        except:
            self.mono_font = font.Font(family="Consolas", size=12, weight="normal")
            self.bold_font = font.Font(family="Consolas", size=13, weight="bold")
            self.default_font = font.Font(family="Consolas", size=11, weight="normal")
            self.title_font = font.Font(family="Consolas", size=14, weight="bold")
            self.small_font = font.Font(family="Consolas", size=10, weight="normal")
        
        # Create main container with enhanced glass effect
        main_frame = tk.Frame(root, bg=NEON_BG)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Chat area with improved scrolling
        self.create_chat_area(main_frame)
        
        # Enhanced input area
        self.create_input_area(main_frame)
        
        # Initialize state
        self.suggested_commands = []
        self._spinner_running = False
        self._spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self._spinner_index = 0
        
        # Dangerous commands patterns
        self.dangerous_patterns = [
            r'\brm\s+-rf\b',
            r'\brm\s+.*\*',
            r'\bmv\s+.*\s+/dev/null',
            r'\bdd\s+if=.*of=',
            r'\bformat\b',
            r'\bmkfs\b',
            r'\bfdisk\b',
            r'\bparted\b',
            r'\bshred\b',
            r'\bwipe\b',
            r'\bchmod\s+000',
            r'\bchown\s+.*:\s*/.*',
            r'>\s*/dev/sd[a-z]',
            r'\bsudo\s+rm',
            r'\bfind\s+/.*-delete',
            r'\btruncate\s+-s\s*0',
            r'/etc/passwd',
            r'/etc/shadow'
        ]
        self._typing_indicator = None
        self._typing_running = False
        
        # Start processing
        self.root.after(50, self._process_queue)
        
        # Professional cybersecurity welcome message
        self._add_message("CYART", "👋 Welcome to CYART - Your Personal AI Security Agent\n\n🔐 Cybersecurity Terminal & Assistant\n\nI'm CYART, your dedicated AI security consultant with perfect memory. I remember everything about our conversations and learn about your preferences and needs.\n\nWhat I can do:\n• Execute Linux commands and show results\n• Vulnerability Assessment & Penetration Testing\n• Network Security Analysis\n• System Security Auditing\n• Personal assistance and conversation\n\nPlease introduce yourself! Tell me your name and what you'd like to work on. I'll remember everything for our future conversations.\n\nType your name or ask me anything - I'm here to help!", "ai")

    def create_chat_area(self, parent):
        # Enhanced chat container with smooth styling
        chat_container = tk.Frame(parent, bg=NEON_BG)
        chat_container.pack(fill="both", expand=True, pady=(0, 20))
        
        # Create canvas with smooth scrolling and glass effects
        canvas = tk.Canvas(
            chat_container, 
            bg=NEON_BG, 
            highlightthickness=0, 
            bd=0,
            scrollregion=(0, 0, 0, 1000)
        )
        
        # Enhanced scrollbar with modern styling
        scrollbar = tk.Scrollbar(
            chat_container, 
            orient="vertical", 
            command=canvas.yview,
            bg=CARD_BG,
            troughcolor=NEON_BG,
            activebackground=NEON_ACCENT,
            highlightthickness=0,
            bd=0,
            width=12,
            relief="flat"
        )
        
        self.scrollable_frame = tk.Frame(canvas, bg=NEON_BG)
        
        # Improved scrolling configuration with smooth updates
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas_frame = canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Enhanced canvas responsiveness
        def configure_canvas(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(canvas_frame, width=event.width)
        
        canvas.bind('<Configure>', configure_canvas)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.canvas = canvas
        
        # Smooth mousewheel scrolling with enhanced speed and smoothness
        def _on_mousewheel(event):
            # Enhanced scrolling with faster and smoother movement
            if event.delta:
                # Windows and MacOS - much faster and smoother scrolling
                scroll_amount = int(-1 * (event.delta / 30))  # Increased from 60 to 30 for faster scroll
                canvas.yview_scroll(scroll_amount, "units")
            # Linux - enhanced scrolling with more speed
            elif event.num == 4:
                canvas.yview_scroll(-6, "units")  # Increased from 3 to 6
            elif event.num == 5:
                canvas.yview_scroll(6, "units")   # Increased from 3 to 6
        
        # Store reference for global binding
        self._mousewheel_handler = _on_mousewheel
        
        # Comprehensive scroll binding for smooth experience
        for widget in [canvas, self.scrollable_frame, parent, self.root]:
            widget.bind("<MouseWheel>", _on_mousewheel)
            widget.bind("<Button-4>", _on_mousewheel)
            widget.bind("<Button-5>", _on_mousewheel)
        
        # Add keyboard scrolling support
        self.root.bind("<Key-Up>", lambda e: canvas.yview_scroll(-3, "units"))
        self.root.bind("<Key-Down>", lambda e: canvas.yview_scroll(3, "units"))
        self.root.bind("<Key-Page_Up>", lambda e: canvas.yview_scroll(-10, "units"))
        self.root.bind("<Key-Page_Down>", lambda e: canvas.yview_scroll(10, "units"))
        self.root.bind("<Key-Home>", lambda e: canvas.yview_moveto(0.0))
        self.root.bind("<Key-End>", lambda e: canvas.yview_moveto(1.0))
        
        # Make sure root can receive key events
        self.root.focus_set()

    def _bind_mousewheel_to_widget(self, widget):
        """Helper method to bind mousewheel events to any widget"""
        if hasattr(self, '_mousewheel_handler'):
            widget.bind("<MouseWheel>", self._mousewheel_handler)
            widget.bind("<Button-4>", self._mousewheel_handler)
            widget.bind("<Button-5>", self._mousewheel_handler)

    def create_input_area(self, parent):
        # Enhanced glass morphism input container
        input_container = tk.Frame(
            parent, 
            bg=CARD_BG, 
            relief="flat", 
            bd=0,
            padx=2,
            pady=2
        )
        input_container.pack(fill="x", ipady=16, ipadx=20)
        
        # Glass effect with enhanced styling
        input_container.configure(
            highlightbackground=GLASS_BORDER, 
            highlightcolor=NEON_ACCENT, 
            highlightthickness=2
        )
        
        # Mode switcher frame
        mode_frame = tk.Frame(input_container, bg=CARD_BG)
        mode_frame.pack(fill="x", padx=4, pady=(4, 0))
        
        # Mode indicator with icon
        mode_icon = tk.Label(
            mode_frame,
            text="⚡",  # Lightning for agent mode, 💭 for ask mode
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=('Arial', 12)
        )
        mode_icon.pack(side="left", padx=(4, 0))
        
        # Mode buttons
        def update_mode(mode):
            self.current_mode.set(mode)
            mode_icon.config(text="⚡" if mode == "agent" else "💭")
            self.input_entry.focus()
        
        agent_btn = tk.Button(
            mode_frame,
            text="Agent Mode",
            command=lambda: update_mode("agent"),
            bg=CARD_BG,
            fg=NEON_ACCENT,
            font=self.small_font,
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2"
        )
        agent_btn.pack(side="left", padx=2)
        
        ask_btn = tk.Button(
            mode_frame,
            text="Ask Mode",
            command=lambda: update_mode("ask"),
            bg=CARD_BG,
            fg=NEON_TEXT,
            font=self.small_font,
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2"
        )
        ask_btn.pack(side="left", padx=2)
        
        # Button hover effects
        def on_enter(e, btn):
            btn.config(fg=NEON_ACCENT)
        def on_leave(e, btn, color):
            btn.config(fg=color)
        
        agent_btn.bind("<Enter>", lambda e: on_enter(e, agent_btn))
        agent_btn.bind("<Leave>", lambda e: on_leave(e, agent_btn, NEON_ACCENT))
        ask_btn.bind("<Enter>", lambda e: on_enter(e, ask_btn))
        ask_btn.bind("<Leave>", lambda e: on_leave(e, ask_btn, NEON_TEXT))
        
        # Modern prompt frame with better spacing
        prompt_frame = tk.Frame(input_container, bg=CARD_BG)
        prompt_frame.pack(fill="x", padx=4, pady=4)
        
        # Enhanced prompt symbol with glow effect
        self.prompt_label = tk.Label(
            prompt_frame,
            text="❯",
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=self.title_font
        )
        self.prompt_label.pack(side="left", padx=(0, 16))
        
        # Enhanced input entry with smooth styling
        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(
            prompt_frame,
            textvariable=self.input_var,
            bg=CARD_BG,
            fg=NEON_TEXT,
            insertbackground=NEON_ACCENT,
            insertwidth=3,
            font=self.mono_font,
            bd=0,
            highlightthickness=0,
            selectbackground=NEON_ACCENT,
            selectforeground=NEON_BG,
            relief="flat"
        )
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 16))
        self.input_entry.bind("<Return>", self.on_enter)
        self.input_entry.bind("<FocusIn>", self._on_input_focus)
        self.input_entry.bind("<FocusOut>", self._on_input_unfocus)
        self.input_entry.focus()
        
        # Enhanced animated spinner with smooth rotation
        self.spinner_label = tk.Label(
            prompt_frame,
            text="",
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=self.bold_font
        )
        self.spinner_label.pack(side="right", padx=(16, 0))
        
        # Clear chat button
        clear_btn = tk.Button(
            prompt_frame,
            text="🗑️",
            command=self._clear_chat,
            bg=CARD_BG,
            fg=ERROR_COLOR,
            font=('Arial', 14),
            bd=0,
            padx=4,
            cursor="hand2"
        )
        clear_btn.pack(side="right", padx=4)
    
    def _on_input_focus(self, event):
        """Smooth focus animation for input"""
        self.input_entry.master.master.configure(highlightcolor=NEON_ACCENT)
        
    def _on_input_unfocus(self, event):
        """Smooth unfocus animation for input"""
        self.input_entry.master.master.configure(highlightcolor=GLASS_BORDER)

    def _setup_copy_functionality(self, text_widget):
        """Setup right-click context menu for copy functionality"""
        def show_context_menu(event):
            try:
                context_menu = tk.Menu(self.root, tearoff=0)
                context_menu.add_command(label="Copy", command=lambda: self._copy_selection(text_widget))
                context_menu.add_command(label="Select All", command=lambda: self._select_all(text_widget))
                context_menu.tk_popup(event.x_root, event.y_root)
            except:
                pass
        
        text_widget.bind("<Button-3>", show_context_menu)  # Right click
        text_widget.bind("<Control-c>", lambda e: self._copy_selection(text_widget))
        text_widget.bind("<Control-a>", lambda e: self._select_all(text_widget))

    def _copy_selection(self, text_widget):
        """Copy selected text to clipboard"""
        try:
            if text_widget.tag_ranges("sel"):
                selected_text = text_widget.get("sel.first", "sel.last")
                self.root.clipboard_clear()
                self.root.clipboard_append(selected_text)
        except:
            pass

    def _select_all(self, text_widget):
        """Select all text in the widget"""
        try:
            text_widget.config(state="normal")
            text_widget.tag_add("sel", "1.0", "end")
            text_widget.config(state="disabled")
        except:
            pass

    def _process_queue(self):
        try:
            while True:
                item = self.queue.get_nowait()
                if item[0] == "message":
                    self._add_message(item[1], item[2], item[3])
                elif item[0] == "suggestions":
                    self._add_suggestions(item[1])
                elif item[0] == "output":
                    self._add_output(item[1])
                elif item[0] == "command_ready":
                    self._handle_command_ready(item[1], item[2], item[3])
                elif item[0] == "terminal_output":
                    self._show_terminal_output(item[1])
                elif item[0] == "spinner_start":
                    self._start_spinner()
                elif item[0] == "spinner_stop":
                    self._stop_spinner()
                elif item[0] == "typing_start":
                    self._start_typing_indicator()
                elif item[0] == "typing_stop":
                    self._stop_typing_indicator()
                elif item[0] == "execution_start":
                    self._show_execution_animation(item[1])
                elif item[0] == "task_approval_request":
                    self._show_task_approval_dialog(item[1], item[2], item[3])
        except queue.Empty:
            pass
        self.root.after(50, self._process_queue)

    def _handle_command_ready(self, command, explanation, risk):
        """Handle the simplified command display with smooth animations"""
        self._stop_typing_indicator()
        
        # Create elegant command card with enhanced styling
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=8, padx=12)
        card.configure(
            highlightbackground=NEON_ACCENT, 
            highlightthickness=2,
            padx=6,
            pady=6
        )
        self._bind_mousewheel_to_widget(card)
        
        # Header with command icon
        header_frame = tk.Frame(card, bg=CARD_BG)
        header_frame.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header_frame)
        
        # Command icon
        cmd_icon = tk.Label(
            header_frame,
            text="⚡",  # Lightning bolt for command
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=('Arial', 18)
        )
        cmd_icon.pack(side="left", padx=(0, 12))
        self._bind_mousewheel_to_widget(cmd_icon)
        
        # Command title
        cmd_title = tk.Label(
            header_frame,
            text="Suggested Command",
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=self.title_font
        )
        cmd_title.pack(side="left")
        self._bind_mousewheel_to_widget(cmd_title)
        
        # Command section with enhanced typography
        cmd_frame = tk.Frame(card, bg=CARD_BG)
        cmd_frame.pack(fill="x", padx=16, pady=8)
        self._bind_mousewheel_to_widget(cmd_frame)
        
        # Command container with border
        cmd_container = tk.Frame(cmd_frame, bg=NEON_BG, relief="solid", bd=1)
        cmd_container.configure(highlightbackground=NEON_ACCENT)
        cmd_container.pack(fill="x", pady=4)
        
        # Styled command text with better contrast
        cmd_label = tk.Label(
            cmd_container,
            text=f"$ {command}",
            fg=NEON_ACCENT,
            bg=NEON_BG,
            font=('Consolas', 13, 'bold'),
            anchor="w",
            justify="left",
            padx=12,
            pady=8
        )
        cmd_label.pack(fill="x")
        self._bind_mousewheel_to_widget(cmd_label)
        
        # Information section with improved layout
        info_frame = tk.Frame(card, bg=CARD_BG)
        info_frame.pack(fill="x", padx=16, pady=8)
        self._bind_mousewheel_to_widget(info_frame)
        
        # Info icon
        info_icon = tk.Label(
            info_frame,
            text="💡",  # Light bulb for explanation
            fg=WARNING_COLOR,
            bg=CARD_BG,
            font=('Arial', 14)
        )
        info_icon.pack(side="left", padx=(0, 8))
        self._bind_mousewheel_to_widget(info_icon)
        
        # Enhanced explanation with better readability
        exp_label = tk.Label(
            info_frame,
            text=explanation,
            fg=NEON_TEXT,
            bg=CARD_BG,
            font=('Segoe UI', 11),
            anchor="w",
            justify="left",
            wraplength=500
        )
        exp_label.pack(side="left", fill="x", expand=True)
        self._bind_mousewheel_to_widget(exp_label)
        
        # Enhanced risk indicator with color coding and icon
        risk_colors = {
            "LOW": SUCCESS_COLOR,
            "MEDIUM": WARNING_COLOR, 
            "HIGH": ERROR_COLOR
        }
        risk_icons = {
            "LOW": "✅",
            "MEDIUM": "⚠️", 
            "HIGH": "🚨"
        }
        risk_color = risk_colors.get(risk, WARNING_COLOR)
        risk_icon = risk_icons.get(risk, "⚠️")
        
        # Risk frame
        risk_frame = tk.Frame(card, bg=CARD_BG)
        risk_frame.pack(fill="x", padx=16, pady=(0, 12))
        self._bind_mousewheel_to_widget(risk_frame)
        
        # Risk icon
        risk_icon_label = tk.Label(
            risk_frame,
            text=risk_icon,
            fg=risk_color,
            bg=CARD_BG,
            font=('Arial', 14)
        )
        risk_icon_label.pack(side="right", padx=(8, 0))
        self._bind_mousewheel_to_widget(risk_icon_label)
        
        risk_label = tk.Label(
            risk_frame,
            text=f"Risk Level: {risk}",
            fg=risk_color,
            bg=CARD_BG,
            font=self.bold_font,
            anchor="e"
        )
        risk_label.pack(side="right")
        self._bind_mousewheel_to_widget(risk_label)
        
        risk_label = tk.Label(
            info_frame,
            text=f"Risk: {risk}",
            fg=risk_color,
            bg=CARD_BG,
            font=self.bold_font,
            anchor="e"
        )
        risk_label.pack(side="right", padx=(16, 0))
        self._bind_mousewheel_to_widget(risk_label)
        
        # Smart execution logic with smooth animations
        if risk == "LOW":
            # Auto-execute with smooth feedback
            self._show_auto_execute_feedback(card, command)
            self.root.after(800, lambda: self._execute_command_simple(command))
        else:
            # Enhanced triangle button for risky commands
            exec_frame = tk.Frame(card, bg=CARD_BG)
            exec_frame.pack(fill="x", padx=16, pady=(0, 12))
            self._bind_mousewheel_to_widget(exec_frame)
            
            triangle_btn = TriangleButton(
                exec_frame,
                command=lambda: self._execute_command_simple(command)
            )
            triangle_btn.pack(side="left")
            self._bind_mousewheel_to_widget(triangle_btn)
        
        self._smooth_scroll_to_bottom()
    
    def _show_auto_execute_feedback(self, card, command):
        """Show smooth auto-execute feedback"""
        feedback_frame = tk.Frame(card, bg=CARD_BG)
        feedback_frame.pack(fill="x", padx=16, pady=(0, 8))
        
        feedback_label = tk.Label(
            feedback_frame,
            text="Auto-executing in 3...",
            fg=SUCCESS_COLOR,
            bg=CARD_BG,
            font=self.default_font
        )
        feedback_label.pack(side="left")
        
        # Countdown animation
        def countdown(count):
            if count > 0:
                feedback_label.config(text=f"Auto-executing in {count}...")
                self.root.after(200, lambda: countdown(count - 1))
            else:
                feedback_label.config(text="Executing...", fg=NEON_ACCENT)
        
        countdown(3)

    def _add_message(self, sender, text, msg_type):
        # Clean up markdown formatting for better display
        cleaned_text = self._clean_markdown(text)
        
        # Create enhanced professional message card
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=6, padx=12)
        
        # Bind scrolling to all message components
        self._bind_mousewheel_to_widget(card)
        
        # Enhanced border styling based on message type
        if msg_type == "ai":
            card.configure(highlightbackground=NEON_ACCENT, highlightthickness=2)
        else:
            card.configure(highlightbackground=CARD_BORDER, highlightthickness=1)
        
        # Enhanced header with better spacing
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header)
        
        # Message type and mode indicator
        mode = self.current_mode.get()
        mode_icon = "⚡" if mode == "agent" else "💭"
        indicator = f"{mode_icon} >" if msg_type == "user" else f"{mode_icon} CYART"
        color = NEON_TEXT if msg_type == "user" else NEON_ACCENT
        
        # Header with mode and sender
        title_label = tk.Label(
            header,
            text=indicator,
            fg=color,
            bg=CARD_BG,
            font=self.title_font
        )
        title_label.pack(side="left")
        self._bind_mousewheel_to_widget(title_label)
        
        # Enhanced message content with scrollable area for long messages
        content_frame = tk.Frame(card, bg=CARD_BG)
        content_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self._bind_mousewheel_to_widget(content_frame)
        
        # Determine if message needs scrolling (more than 10 lines)
        lines = text.split('\n')
        needs_scrolling = len(lines) > 10
        
        if needs_scrolling:
            # Create scrollable container for long messages
            text_container = tk.Frame(content_frame, bg=CARD_BG, relief="solid", bd=1)
            text_container.configure(highlightbackground=GLASS_BORDER)
            text_container.pack(fill="both", expand=True)
            
            # Scrollbar for long content
            content_scrollbar = tk.Scrollbar(text_container, orient="vertical", bg=CARD_BG,
                                           troughcolor=CARD_BG, activebackground=NEON_ACCENT,
                                           width=12, relief="flat")
            content_scrollbar.pack(side="right", fill="y")
            
            content = tk.Text(
                text_container,
                height=8,  # Fixed height for scrollable content
                fg=NEON_TEXT,
                bg=CARD_BG,
                font=('Segoe UI', 12) if msg_type == "ai" else self.mono_font,
                wrap="word",
                bd=0,
                highlightthickness=0,
                selectbackground=NEON_ACCENT,
                selectforeground=NEON_BG,
                state="normal",
                cursor="arrow",
                yscrollcommand=content_scrollbar.set
            )
            content.pack(side="left", fill="both", expand=True)
            content_scrollbar.config(command=content.yview)
        else:
            # Regular content for short messages
            content = tk.Text(
                content_frame,
                height=max(2, len(lines)),
                fg=NEON_TEXT,
                bg=CARD_BG,
                font=('Segoe UI', 12) if msg_type == "ai" else self.mono_font,
                wrap="word",
                bd=0,
                highlightthickness=0,
                selectbackground=NEON_ACCENT,
                selectforeground=NEON_BG,
                state="normal",
                cursor="arrow"
            )
            content.pack(fill="both", expand=True)
        
        content.insert("1.0", cleaned_text)
        content.config(state="disabled")  # Make read-only but selectable
        self._bind_mousewheel_to_widget(content)
        self._setup_copy_functionality(content)
        
        self._scroll_to_bottom()

    def _clean_markdown(self, text):
        """Clean up markdown formatting for better display"""
        import re
        
        # Remove bold markers
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        
        # Remove italic markers
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        
        # Remove inline code markers
        text = re.sub(r'`(.*?)`', r'\1', text)
        
        # Clean up headers (convert ### to just the text)
        text = re.sub(r'#{1,6}\s*(.*)', r'\1', text)
        
        # Keep bullet points but make them simpler
        text = re.sub(r'^[•·▪▫‣⁃]\s*', '• ', text, flags=re.MULTILINE)
        
        # Clean up multiple newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()

    def _add_suggestions(self, commands):
        if not commands:
            return
        
        # Create enhanced professional suggestions card
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=6, padx=12)
        card.configure(highlightbackground=NEON_ACCENT, highlightthickness=2)
        self._bind_mousewheel_to_widget(card)
        
        # Enhanced header with icon
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header)
        
        # Commands icon
        icon_label = tk.Label(
            header,
            text="📋",  # Clipboard icon for commands
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=('Arial', 16)
        )
        icon_label.pack(side="left", padx=(0, 12))
        self._bind_mousewheel_to_widget(icon_label)
        
        title_label = tk.Label(
            header,
            text="📋 Available Commands",
            fg=NEON_TEXT,
            bg=CARD_BG,
            font=self.title_font
        )
        title_label.pack(side="left")
        self._bind_mousewheel_to_widget(title_label)
        
        # Compact commands with embedded run buttons
        for i, cmd in enumerate(commands, 1):
            cmd_container = tk.Frame(card, bg=CARD_BG)
            cmd_container.pack(fill="x", padx=12, pady=2)
            self._bind_mousewheel_to_widget(cmd_container)
            
            # Command text (more compact) - using Text widget for copy functionality
            cmd_text_widget = tk.Text(
                cmd_container,
                height=1,
                fg=NEON_TEXT,
                bg=CARD_BG,
                font=self.mono_font,
                wrap="none",
                bd=0,
                highlightthickness=0,
                selectbackground=NEON_ACCENT,
                selectforeground=CARD_BG,
                state="normal",
                cursor="arrow"
            )
            cmd_text_widget.insert("1.0", f"{i}. {cmd}")
            cmd_text_widget.config(state="disabled")  # Make read-only but selectable
            cmd_text_widget.pack(side="left", fill="x", expand=True)
            self._bind_mousewheel_to_widget(cmd_text_widget)
            self._setup_copy_functionality(cmd_text_widget)
            
            # Small triangle run button
            run_btn = TriangleButton(
                cmd_container,
                command=lambda c=cmd, idx=i: self._safe_run_command(c, idx)
            )
            run_btn.pack(side="right", padx=(8, 0))
            
            # Hover effects
            def on_enter(e, btn=run_btn):
                btn.config(bg=NEON_TEXT)
            
            def on_leave(e, btn=run_btn):
                btn.config(bg=NEON_ACCENT)
            
            run_btn.bind("<Enter>", on_enter)
            run_btn.bind("<Leave>", on_leave)
        
        # Minimal bottom spacing
        spacer = tk.Frame(card, bg=CARD_BG, height=4)
        spacer.pack()
        self._bind_mousewheel_to_widget(spacer)
        
        self._scroll_to_bottom()

    def _add_output(self, text):
        # Professional output card with enhanced styling
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=6, padx=12)
        card.configure(highlightbackground=NEON_ACCENT, highlightthickness=2)
        self._bind_mousewheel_to_widget(card)
        
        # Professional header with icon
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header)
        
        # Output icon with enhanced styling
        icon_label = tk.Label(
            header,
            text="📤",  # Output icon
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=('Arial', 16)
        )
        icon_label.pack(side="left", padx=(0, 12))
        self._bind_mousewheel_to_widget(icon_label)
        
        title_label = tk.Label(
            header,
            text="Command Output",
            fg=NEON_TEXT,
            bg=CARD_BG,
            font=self.title_font
        )
        title_label.pack(side="left")
        self._bind_mousewheel_to_widget(title_label)
        
        # Output content with scrollable text area
        content_frame = tk.Frame(card, bg=CARD_BG)
        content_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self._bind_mousewheel_to_widget(content_frame)
        
        # Create scrollable text widget for output
        text_container = tk.Frame(content_frame, bg=NEON_BG, relief="solid", bd=1)
        text_container.configure(highlightbackground=GLASS_BORDER)
        text_container.pack(fill="both", expand=True)
        
        # Scrollable text with scrollbar
        text_scrollbar = tk.Scrollbar(text_container, orient="vertical", bg=CARD_BG, 
                                    troughcolor=NEON_BG, activebackground=NEON_ACCENT,
                                    width=12, relief="flat")
        text_scrollbar.pack(side="right", fill="y")
        
        content = tk.Text(
            text_container,
            height=min(12, max(4, len(text.split('\n')))),
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=('Consolas', 11),
            wrap="word",
            bd=0,
            highlightthickness=0,
            selectbackground=NEON_ACCENT,
            selectforeground=NEON_BG,
            state="normal",
            cursor="arrow",
            yscrollcommand=text_scrollbar.set
        )
        content.insert("1.0", text)
        content.config(state="disabled")
        content.pack(side="left", fill="both", expand=True)
        text_scrollbar.config(command=content.yview)
        
        self._bind_mousewheel_to_widget(content)
        self._setup_copy_functionality(content)
        
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        self.root.after(5, lambda: self.canvas.yview_moveto(1.0))  # Faster response
    
    def _smooth_scroll_to_bottom(self):
        """Enhanced smooth animated scroll to bottom"""
        def smooth_scroll():
            try:
                # Get current scroll position
                current_view = self.canvas.yview()
                
                # If already at bottom, no need to scroll
                if current_view[1] >= 0.99:
                    return
                
                # Calculate smooth scroll animation
                steps = 5  # Reduced steps for faster animation
                
                def animate_scroll(step):
                    if step < steps:
                        # Calculate smooth easing
                        progress = step / steps
                        eased_progress = 1 - (1 - progress) ** 2  # Ease-out animation
                        
                        # Move towards bottom
                        target_position = current_view[1] + (1.0 - current_view[1]) * eased_progress
                        self.canvas.yview_moveto(target_position)
                        
                        # Continue animation
                        self.root.after(15, lambda: animate_scroll(step + 1))  # Faster frame rate
                    else:
                        # Ensure we're at the bottom
                        self.canvas.yview_moveto(1.0)
                
                animate_scroll(0)
                
            except Exception:
                # Fallback to instant scroll
                self.canvas.yview_moveto(1.0)
        
        smooth_scroll()

    def _start_spinner(self):
        if self._spinner_running:
            return
        self._spinner_running = True
        self._spinner_step()

    def _spinner_step(self):
        if not self._spinner_running:
            return
        # Enhanced spinner with smoother animation
        char = self._spinner_chars[self._spinner_index % len(self._spinner_chars)]
        self.spinner_label.config(text=char, fg=NEON_ACCENT)
        self._spinner_index += 1
        # Faster, smoother animation
        self.root.after(80, self._spinner_step)

    def _stop_spinner(self):
        self._spinner_running = False
        # Smooth fade out
        self.root.after(100, lambda: self.spinner_label.config(text=""))

    def _start_typing_indicator(self):
        if self._typing_running:
            return
        
        # Create typing indicator card
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=3, padx=6)
        card.configure(highlightbackground=CARD_BORDER, highlightthickness=1)
        
        # Header
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=12, pady=(8, 4))
        
        # AI icon
        icon_frame = tk.Frame(header, bg="#000000", width=20, height=20)
        icon_frame.pack(side="left", padx=(0, 8))
        icon_frame.pack_propagate(False)
        
        triangle = tk.Label(icon_frame, text="▶", fg="#ffffff", bg="#000000", font=font.Font(size=8))
        triangle.place(relx=0.5, rely=0.5, anchor="center")
        
        # Typing text with animation
        self._typing_label = tk.Label(
            header,
            text="CYART is thinking",
            fg=NEON_ACCENT,
            bg=CARD_BG,
            font=self.bold_font
        )
        self._typing_label.pack(side="left")
        
        self._typing_indicator = card
        self._typing_running = True
        self._animate_typing()
        self._scroll_to_bottom()

    def _animate_typing(self):
        if not self._typing_running or not self._typing_label:
            return
        
        try:
            # Check if widget still exists
            if not self._typing_label.winfo_exists():
                self._typing_running = False
                return
                
            current_text = self._typing_label.cget("text")
            if current_text.endswith("..."):
                self._typing_label.config(text="CYART is thinking")
            elif current_text.endswith(".."):
                self._typing_label.config(text="CYART is thinking...")
            elif current_text.endswith("."):
                self._typing_label.config(text="CYART is thinking..")
            else:
                self._typing_label.config(text="CYART is thinking.")
            
            if self._typing_running:
                self.root.after(500, self._animate_typing)
        except tk.TclError:
            # Widget was destroyed, stop animation
            self._typing_running = False
        except Exception as e:
            print(f"Error in typing animation: {e}")
            self._typing_running = False

    def _stop_typing_indicator(self):
        self._typing_running = False
        if self._typing_indicator:
            try:
                if self._typing_indicator.winfo_exists():
                    self._typing_indicator.destroy()
            except tk.TclError:
                pass  # Widget already destroyed
            except Exception as e:
                print(f"Error stopping typing indicator: {e}")
            finally:
                self._typing_indicator = None
                self._typing_label = None

    def _show_execution_animation(self, command):
        # Create execution indicator card
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=3, padx=6)
        card.configure(highlightbackground=NEON_ACCENT, highlightthickness=1)
        
        # Header
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=12, pady=(8, 8))
        
        # Execution icon with animation
        self._exec_icon = tk.Label(
            header,
            text="EXECUTING",
            bg=CARD_BG,
            font=self.bold_font,
            fg=NEON_ACCENT
        )
        self._exec_icon.pack(side="left", padx=(0, 8))
        
        # Command being executed
        cmd_label = tk.Label(
            header,
            text=f"Executing: {command}",
            fg=NEON_TEXT,
            bg="#0d1117",
            font=self.bold_font
        )
        cmd_label.pack(side="left")
        
        # Animate the execution icon
        def animate_exec():
            if self._exec_icon and self._exec_icon.winfo_exists():
                current = self._exec_icon.cget("fg")
                new_color = NEON_TEXT if current == NEON_ACCENT else NEON_ACCENT
                self._exec_icon.config(fg=new_color)
                self.root.after(300, animate_exec)
        
        animate_exec()
        self._scroll_to_bottom()
        
        # Store reference to remove later
        self._execution_card = card

    def on_enter(self, event=None):
        user_input = self.input_var.get().strip()
        if not user_input:
            return
        
        self.input_var.set("")
        
        # Handle special commands
        if user_input.lower() in ("exit", "quit"):
            if self.rag_history:
                # RAG system handles session management automatically
                pass
            self.root.quit()
            return
        elif user_input.lower() == "clear":
            self._clear_chat()
            return
        elif user_input.lower() == "history":
            self._show_chat_history()
            return
        elif user_input.lower() in ["start tasks", "execute tasks"]:
            self._start_task_execution()
            return
        elif user_input.lower() in ["show tasks", "list tasks", "tasks"]:
            self._show_tasks()
            return
        elif user_input.lower() in ["task stats", "todo stats"]:
            self._show_task_stats()
            return
        elif user_input.lower().startswith("approve task "):
            task_id = user_input[13:].strip()
            self._approve_task(task_id)
            return
        elif user_input.lower().startswith("cancel task "):
            task_id = user_input[12:].strip()
            self._cancel_task(task_id)
            return
        elif user_input.lower() == "rag stats":
            self._show_rag_stats()
            return
        elif user_input.lower().startswith("search "):
            query = user_input[7:].strip()
            self._search_history(query)
            return
        
        # Handle task execution approval in agent mode
        current_mode = self.current_mode.get()
        if current_mode == "agent":
            if user_input.lower() in ["ok", "yes", "start", "execute", "run", "go"]:
                self._execute_pending_tasks()
                return
            elif user_input.lower() in ["cancel", "no", "stop", "abort"]:
                self._cancel_pending_tasks()
                return
        
        # Add user message
        self.queue.put(("message", "user", user_input, "user"))
        
        # Add to RAG if available
        if self.rag_history:
            self.rag_history.add_message("user", user_input, "request", current_mode, self.current_session_id)
        
        # Start AI processing with typing animation
        self.queue.put(("typing_start",))
        self.queue.put(("spinner_start",))
        
        if current_mode == "agent":
            # Process as task in agent mode - create todo list first
            threading.Thread(target=self._process_agent_request, args=(user_input,), daemon=True).start()
        else:
            # Process as question in ask mode
            threading.Thread(target=self._process_question, args=(user_input,), daemon=True).start()
    
    def _process_agent_request(self, user_input):
        """Process agent request - create todo list and wait for user approval"""
        try:
            # Get relevant context from RAG if available
            context = ""
            if self.rag_history:
                context = self.rag_history.get_context_for_prompt(user_input, mode="agent")
            
            # Create AI agent prompt that generates step-by-step task plans
            prompt = f"""You are CYART, an advanced AI agent. Analyze the user's request and create a detailed step-by-step task plan.

CONTEXT: {context}

USER REQUEST: "{user_input}"

Break down this request into logical, sequential steps. Think like a real AI agent:
1. What do I need to do first?
2. What information do I need to gather?
3. What analysis or processing steps are required?
4. How should I present the results?

Create a comprehensive task list with specific Linux commands.

CRITICAL: Respond with ONLY a valid JSON array. No explanations, no markdown.

JSON Format:
[
  {{
    "description": "Clear description of what this step accomplishes",
    "command": "Specific Linux command to execute",
    "priority": "LOW|MEDIUM|HIGH|CRITICAL",
    "requires_approval": false
  }}
]

EXAMPLE for "show downloads files and count by extension":
[
  {{
    "description": "Open Downloads folder and list all files",
    "command": "ls -la ~/Downloads",
    "priority": "LOW",
    "requires_approval": false
  }},
  {{
    "description": "Count total number of files in Downloads",
    "command": "find ~/Downloads -type f | wc -l",
    "priority": "MEDIUM",
    "requires_approval": false
  }},
  {{
    "description": "Group files by extension and count each type",
    "command": "find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr",
    "priority": "HIGH",
    "requires_approval": false
  }},
  {{
    "description": "Show detailed extension analysis with file sizes",
    "command": "find ~/Downloads -type f | xargs -I{{}} sh -c 'echo \"$(stat -c%s \"{{}}\") $(echo \"{{}}\" | grep -o \"\\.[^.]*$\" || echo \"no-ext\")\"' | awk '{{ext=$2; size[$2]+=$1; count[$2]++}} END {{for(e in size) print count[e], e, size[e]}}' | sort -nr",
    "priority": "HIGH",
    "requires_approval": false
  }}
]

USER REQUEST: "{user_input}"
Generate task plan:"""

            response = generate_response(prompt)
            print(f"DEBUG: Raw AI response: {response[:200]}...")  # Debug output
            
            # Add AI response to RAG
            if self.rag_history:
                self.rag_history.add_message("assistant", response, "task_plan", "agent", self.current_session_id)
            
            # Parse and create tasks
            try:
                import json
                
                # Clean up the response
                response_clean = response.strip()
                print(f"DEBUG: Cleaned response: {response_clean[:200]}...")  # Debug output
                
                # Handle error responses gracefully
                if response_clean.startswith("API Error:") or response_clean.startswith("Exception occurred:"):
                    error_msg = f"🤖 **AI ERROR DETECTED**\n\n"
                    error_msg += f"I received an error from the AI system: {response_clean}\n\n"
                    error_msg += "I'll use my built-in task generator instead."
                    self.queue.put(("message", "CYART", error_msg, "ai"))
                    
                    # Create fallback tasks and return early
                    created_tasks = self._create_step_by_step_fallback(user_input)
                    self._show_task_plan(created_tasks, user_input)
                    return
                
                # Remove markdown if present
                if '```json' in response_clean:
                    start = response_clean.find('```json') + 7
                    end = response_clean.find('```', start)
                    if end > start:
                        response_clean = response_clean[start:end].strip()
                        print(f"DEBUG: Extracted from json markdown: {response_clean[:100]}...")
                elif '```' in response_clean:
                    start = response_clean.find('```') + 3
                    end = response_clean.find('```', start)
                    if end > start:
                        response_clean = response_clean[start:end].strip()
                        print(f"DEBUG: Extracted from markdown: {response_clean[:100]}...")
                
                # Extract JSON array
                json_start = response_clean.find('[')
                json_end = response_clean.rfind(']') + 1
                print(f"DEBUG: JSON boundaries - start: {json_start}, end: {json_end}")
                
                if json_start != -1 and json_end > json_start:
                    json_str = response_clean[json_start:json_end]
                    print(f"DEBUG: Extracted JSON: {json_str[:200]}...")
                    tasks_data = json.loads(json_str)
                else:
                    print(f"DEBUG: Using full response as JSON")
                    tasks_data = json.loads(response_clean)
                
                # Ensure it's a list
                if not isinstance(tasks_data, list):
                    raise ValueError("Response is not a list of tasks")
                
                # If no tasks generated, create intelligent fallback
                if not tasks_data:
                    # Use the fallback function that returns Task objects
                    created_tasks = self._create_step_by_step_fallback(user_input)
                    
                    # Show task plan and ask for approval
                    todo_summary = f"🤖 **AI AGENT TASK PLAN (INTELLIGENT FALLBACK)**\n\n"
                    todo_summary += f"**Your Request:** \"{user_input}\"\n\n"
                    todo_summary += f"**I've analyzed your request and created a {len(created_tasks)}-step execution plan.**\n"
                    todo_summary += f"**Here's exactly what I will do and why:**\n\n"
                    todo_summary += "**📋 DETAILED EXECUTION PLAN:**\n"
                    todo_summary += "=" * 50 + "\n\n"
                    
                    for i, task in enumerate(created_tasks, 1):
                        priority_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                        emoji = priority_emoji.get(task.priority.value.upper(), "⚪")
                        
                        todo_summary += f"**Step {i}:** {emoji} {task.description}\n"
                        
                        if task.command:
                            todo_summary += f"**💻 Command to Execute:** `{task.command}`\n"
                            todo_summary += f"**🤔 Why this command:** {self._explain_command_purpose(task.command, task.description)}\n"
                            
                            # Add security analysis if available
                            if hasattr(task, 'risk_level') and task.risk_level:
                                risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                                risk_color = risk_emoji.get(task.risk_level.upper(), "⚪")
                                todo_summary += f"**🛡️ Security Risk:** {risk_color} {task.risk_level.upper()}\n"
                        
                        todo_summary += f"**📊 Priority Level:** {task.priority.value.upper()}\n"
                        todo_summary += "-" * 40 + "\n\n"
                    
                    todo_summary += "**🚀 READY TO EXECUTE**\n\n"
                    todo_summary += "**To proceed, type:**\n"
                    todo_summary += "• `ok` or `yes` - Execute all tasks\n"
                    todo_summary += "• `start tasks` - Begin execution\n"
                    todo_summary += "• `show tasks` - Review task details\n"
                    todo_summary += "• `cancel` - Cancel the plan\n\n"
                    todo_summary += "Do you want me to execute this plan? 🤔"
                    
                    self.queue.put(("message", "CYART", todo_summary, "ai"))
                    return  # Exit early since we already created tasks
                
                # Create tasks in todo manager
                created_tasks = []
                for i, task_data in enumerate(tasks_data):
                    try:
                        if not isinstance(task_data, dict) or "description" not in task_data:
                            continue
                        
                        # Set defaults
                        task_data.setdefault("priority", "MEDIUM")
                        task_data.setdefault("requires_approval", False)
                        
                        # Security analysis
                        risk_level = "LOW"
                        requires_approval = task_data.get("requires_approval", False)
                        
                        if task_data.get("command"):
                            security_analysis = self.security_manager.analyze_command(task_data["command"])
                            risk_level = security_analysis["risk_level"].value
                            # Don't auto-set approval for agent mode - let user decide
                        
                        priority_map = {
                            "LOW": TaskPriority.LOW,
                            "MEDIUM": TaskPriority.MEDIUM,
                            "HIGH": TaskPriority.HIGH,
                            "CRITICAL": TaskPriority.CRITICAL
                        }
                        
                        task = self.todo_manager.create_task(
                            description=task_data["description"],
                            command=task_data.get("command"),
                            priority=priority_map.get(task_data.get("priority", "MEDIUM"), TaskPriority.MEDIUM),
                            requires_approval=requires_approval,
                            risk_level=risk_level
                        )
                        created_tasks.append(task)
                        
                    except Exception as task_error:
                        print(f"Error creating task {i+1}: {task_error}")
                        continue
                
                # If still no tasks, create fallback
                if not created_tasks:
                    created_tasks = self._create_step_by_step_fallback(user_input)
                
                # Show task plan and ask for approval
                todo_summary = f"🤖 **AI AGENT TASK PLAN**\n\n"
                todo_summary += f"**Your Request:** \"{user_input}\"\n\n"
                todo_summary += f"**I've analyzed your request and created a {len(created_tasks)}-step execution plan.**\n"
                todo_summary += f"**Here's exactly what I will do and why:**\n\n"
                todo_summary += "**📋 DETAILED EXECUTION PLAN:**\n"
                todo_summary += "=" * 50 + "\n\n"
                
                for i, task in enumerate(created_tasks, 1):
                    priority_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                    emoji = priority_emoji.get(task.priority.value.upper(), "⚪")
                    
                    todo_summary += f"**Step {i}:** {emoji} {task.description}\n"
                    
                    if task.command:
                        todo_summary += f"**💻 Command to Execute:** `{task.command}`\n"
                        todo_summary += f"**🤔 Why this command:** {self._explain_command_purpose(task.command, task.description)}\n"
                        
                        # Add security analysis if available
                        if hasattr(task, 'risk_level') and task.risk_level:
                            risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                            risk_color = risk_emoji.get(task.risk_level.upper(), "⚪")
                            todo_summary += f"**🛡️ Security Risk:** {risk_color} {task.risk_level.upper()}\n"
                    
                    todo_summary += f"**📊 Priority Level:** {task.priority.value.upper()}\n"
                    todo_summary += "-" * 40 + "\n\n"
                
                todo_summary += "**🚀 READY TO EXECUTE**\n\n"
                todo_summary += "**To proceed, type:**\n"
                todo_summary += "• `ok` or `yes` - Execute all tasks\n"
                todo_summary += "• `start tasks` - Begin execution\n"
                todo_summary += "• `show tasks` - Review task details\n"
                todo_summary += "• `cancel` - Cancel the plan\n\n"
                todo_summary += "Do you want me to execute this plan? 🤔"
                
                self.queue.put(("message", "CYART", todo_summary, "ai"))
                
            except (json.JSONDecodeError, ValueError, KeyError) as parse_error:
                print(f"JSON parsing error: {parse_error}")
                print(f"Raw response: {response}")
                
                # Create intelligent fallback plan
                fallback_msg = f"🤖 **CREATING INTELLIGENT PLAN**\n\n"
                fallback_msg += f"Request: \"{user_input}\"\n\n"
                fallback_msg += "Let me break this down step by step..."
                self.queue.put(("message", "CYART", fallback_msg, "ai"))
                
                try:
                    fallback_tasks = self._create_step_by_step_fallback(user_input)
                    
                    task_msg = f"**📋 DETAILED STEP-BY-STEP PLAN:**\n"
                    task_msg += "=" * 45 + "\n\n"
                    
                    for i, task in enumerate(fallback_tasks, 1):
                        priority_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                        emoji = priority_emoji.get(task.priority.value.upper(), "⚪")
                        
                        task_msg += f"**Step {i}:** {emoji} {task.description}\n"
                        
                        if task.command:
                            task_msg += f"**💻 Command to Execute:** `{task.command}`\n"
                            task_msg += f"**🤔 Why this command:** {self._explain_command_purpose(task.command, task.description)}\n"
                            
                            # Add security analysis if available
                            if hasattr(task, 'risk_level') and task.risk_level:
                                risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}
                                risk_color = risk_emoji.get(task.risk_level.upper(), "⚪")
                                task_msg += f"**🛡️ Security Risk:** {risk_color} {task.risk_level.upper()}\n"
                        
                        task_msg += f"**📊 Priority Level:** {task.priority.value.upper()}\n"
                        task_msg += "-" * 35 + "\n\n"
                    
                    task_msg += f"**🚀 READY TO EXECUTE {len(fallback_tasks)} STEPS**\n\n"
                    task_msg += "**To proceed, type:**\n"
                    task_msg += "• `ok` or `yes` - Execute all tasks\n"
                    task_msg += "• `cancel` - Cancel the plan\n\n"
                    task_msg += "Execute this plan? 🤔"
                    
                    self.queue.put(("message", "CYART", task_msg, "ai"))
                    
                except Exception as fallback_error:
                    error_msg = f"🤖 **SIMPLE EXECUTION PLAN**\n\n"
                    error_msg += f"I'll handle: \"{user_input}\"\n\n"
                    error_msg += "Type `ok` to proceed with direct execution."
                    self.queue.put(("message", "CYART", error_msg, "ai"))
                
        except Exception as e:
            error_msg = f"🤖 **AI AGENT ERROR**\n\n"
            error_msg += f"Error creating plan: {str(e)}\n\n"
            error_msg += "I can still help you directly. What would you like me to do?"
            self.queue.put(("message", "CYART", error_msg, "ai"))
        finally:
            self.queue.put(("typing_stop",))
            self.queue.put(("spinner_stop",))
    
    def _create_intelligent_step_by_step_plan(self, user_input):
        """Create intelligent step-by-step plan based on request analysis"""
        input_lower = user_input.lower()
        
        # Downloads + extensions analysis (step by step)
        if ("download" in input_lower or "downloads" in input_lower) and ("extension" in input_lower or "count" in input_lower or "separate" in input_lower or "group" in input_lower):
            return [
                {"description": "Open Downloads folder and list all files", "command": "ls -la ~/Downloads", "priority": "LOW", "requires_approval": False},
                {"description": "Count total number of files in Downloads", "command": "find ~/Downloads -type f | wc -l", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Group files by extension and count each type", "command": "find ~/Downloads -type f -name \"*.*\" | sed 's/.*\\.//' | sort | uniq -c | sort -nr", "priority": "HIGH", "requires_approval": False},
                {"description": "Show files without extensions", "command": "find ~/Downloads -type f ! -name \"*.*\"", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Calculate Downloads folder total size", "command": "du -sh ~/Downloads", "priority": "LOW", "requires_approval": False}
            ]
        
        # File/folder operations (step by step)
        elif any(word in input_lower for word in ["file", "folder", "directory", "list", "files", "show", "count", "size", "space"]):
            target = "~/Downloads" if "download" in input_lower else "."
            return [
                {"description": f"List contents of {target} directory", "command": f"ls -la {target}", "priority": "LOW", "requires_approval": False},
                {"description": f"Count items in {target} directory", "command": f"find {target} -maxdepth 1 | wc -l", "priority": "MEDIUM", "requires_approval": False},
                {"description": f"Show {target} size breakdown", "command": f"du -sh {target}/*", "priority": "MEDIUM", "requires_approval": False}
            ]
        
        # System information (step by step)
        elif any(word in input_lower for word in ["system", "info", "status"]):
            return [
                {"description": "Show basic system information", "command": "uname -a", "priority": "LOW", "requires_approval": False},
                {"description": "Check system uptime and load", "command": "uptime", "priority": "LOW", "requires_approval": False},
                {"description": "Show memory usage details", "command": "free -h", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show disk space usage", "command": "df -h", "priority": "MEDIUM", "requires_approval": False}
            ]
        
        # Security operations (step by step)
        elif any(word in input_lower for word in ["security", "service", "process", "scan"]):
            return [
                {"description": "List all running services", "command": "systemctl list-units --type=service --state=running", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show active system processes", "command": "ps aux", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Check network listening ports", "command": "ss -tuln", "priority": "HIGH", "requires_approval": False}
            ]
        
        # Universal fallback - make this MUCH more intelligent for downloads extension request
        else:
            # Handle downloads with extensions request differently - common request pattern
            if ("download" in input_lower or "downloads" in input_lower) and any(word in input_lower for word in ["show", "list", "count", "extension", "type", "group", "display"]):
                return [
                    {"description": "List all files in Downloads folder", "command": "ls -la ~/Downloads", "priority": "LOW", "requires_approval": False},
                    {"description": "Count files by extension in Downloads", "command": "find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr", "priority": "HIGH", "requires_approval": False},
                    {"description": "Show total file count in Downloads", "command": "find ~/Downloads -type f | wc -l", "priority": "MEDIUM", "requires_approval": False}
                ]
            
            # Better universal fallback
            return [
                {"description": f"Analyze request: {user_input}", "command": "pwd && ls -la", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show system information", "command": "uname -a && uptime", "priority": "LOW", "requires_approval": False}
            ]
    
    def _create_step_by_step_fallback(self, user_input):
        """Create task objects for step-by-step plan"""
        task_data = self._create_intelligent_step_by_step_plan(user_input)
        tasks = []
        
        for data in task_data:
            priority_map = {
                "LOW": TaskPriority.LOW,
                "MEDIUM": TaskPriority.MEDIUM,
                "HIGH": TaskPriority.HIGH,
                "CRITICAL": TaskPriority.CRITICAL
            }
            
            task = self.todo_manager.create_task(
                description=data["description"],
                command=data["command"],
                priority=priority_map.get(data["priority"], TaskPriority.MEDIUM),
                requires_approval=data.get("requires_approval", False)
            )
            tasks.append(task)
        
        return tasks
    
    def _explain_command_purpose(self, command, description):
        """Provide intelligent explanation of what a command does and why it's needed"""
        if not command:
            return "No command specified for this step."
        
        command_lower = command.lower()
        
        # File and directory operations
        if command_lower.startswith('ls '):
            if 'downloads' in command_lower:
                return "This lists all files in your Downloads folder with detailed information (permissions, size, date)"
            elif '-la' in command_lower or '-l' in command_lower:
                return "This shows detailed file listing with permissions, ownership, size, and modification dates"
            else:
                return "This lists the contents of the specified directory"
        
        elif command_lower.startswith('find '):
            if '.pdf' in command_lower:
                return "This searches for all PDF files in the specified location to identify documents"
            elif '\\.' in command_lower or 'extension' in description.lower():
                return "This finds files and extracts their extensions to categorize them by file type"
            elif '-type f' in command_lower:
                return "This searches for regular files (not directories) matching the specified criteria"
            else:
                return "This searches the filesystem for files or directories matching specific patterns"
        
        elif 'wc -l' in command_lower:
            return "This counts the number of lines/items in the output to give you a total count"
        
        elif 'du -' in command_lower:
            return "This calculates and displays disk space usage to show how much storage is being used"
        
        elif 'df -' in command_lower:
            return "This shows filesystem disk space usage across all mounted drives and partitions"
        
        # Text processing
        elif 'grep' in command_lower:
            return "This searches through text/output to find and filter specific patterns or content"
        
        elif 'sort' in command_lower and 'uniq' in command_lower:
            return "This sorts the data and removes duplicates, then counts occurrences of each unique item"
        
        elif 'sed' in command_lower:
            return "This processes text to extract or modify specific parts (like file extensions)"
        
        elif 'awk' in command_lower:
            return "This processes structured data to perform calculations and format output"
        
        # System information
        elif command_lower.startswith('ps '):
            return "This shows running system processes to monitor what programs are currently active"
        
        elif command_lower.startswith('systemctl '):
            return "This manages system services to show which background services are running"
        
        elif command_lower.startswith('ss ') or command_lower.startswith('netstat '):
            return "This displays network connections and listening ports for security analysis"
        
        elif command_lower.startswith('uname '):
            return "This shows system information like kernel version, architecture, and OS details"
        
        elif command_lower.startswith('uptime'):
            return "This displays how long the system has been running and current system load"
        
        elif command_lower.startswith('free '):
            return "This shows memory (RAM) usage including total, used, and available memory"
        
        elif command_lower.startswith('ip ') or command_lower.startswith('ifconfig'):
            return "This displays network interface configuration and IP address information"
        
        # File operations
        elif command_lower.startswith('cat ') or command_lower.startswith('less ') or command_lower.startswith('more '):
            return "This displays the contents of the specified file for review"
        
        elif command_lower.startswith('head ') or command_lower.startswith('tail '):
            return "This shows the first/last lines of a file to preview its content"
        
        # Simple commands
        elif command_lower.startswith('pwd'):
            return "This shows the current working directory path"
        
        elif command_lower.startswith('date'):
            return "This displays the current system date and time"
        
        elif command_lower.startswith('whoami'):
            return "This shows the current username"
        
        elif command_lower.startswith('echo '):
            return "This displays a message or processes the request information"
        
        # Default explanation
        else:
            return f"This command performs the operation: {description}"
    
    def _execute_pending_tasks(self):
        """Execute all pending tasks that were just created"""
        try:
            # Get all pending tasks - use the correct method that exists in TodoManager
            pending_tasks = self.todo_manager.get_pending_tasks()
            
            if not pending_tasks:
                self.queue.put(("message", "CYART", "❌ **NO PENDING TASKS**\n\nNo tasks waiting for execution.", "ai"))
                return
            
            # Start execution
            self.queue.put(("message", "CYART", f"🚀 **EXECUTING {len(pending_tasks)} TASKS**\n\nStarting execution one by one...", "ai"))
            
            # Execute tasks one by one instead of using _start_task_execution
            for index, task in enumerate(pending_tasks, 1):
                if task.command:
                    # Update task status
                    self.todo_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)
                    
                    # Show execution in UI
                    task_msg = f"🔄 **EXECUTING TASK {index}/{len(pending_tasks)}**\n\n"
                    task_msg += f"**Description:** {task.description}\n"
                    task_msg += f"**Command:** `{task.command}`\n\n"
                    self.queue.put(("message", "CYART", task_msg, "ai"))
                    
                    # Execute the command and capture output
                    try:
                        result = self._execute_command_capture(task.command)
                        
                        # Save output to task
                        self.todo_manager.update_task_status(
                            task.id, 
                            TaskStatus.COMPLETED,
                            output=result.get('output', ''),
                            error=result.get('error', '')
                        )
                        
                        # Show output in UI
                        output_msg = f"✅ **TASK {index} COMPLETED**\n\n"
                        output_msg += f"**Command:** `{task.command}`\n\n"
                        output_msg += "**Output:**\n```\n"
                        output_msg += result.get('output', 'No output')[:1000]  # Limit output length
                        if len(result.get('output', '')) > 1000:
                            output_msg += "\n... (output truncated) ..."
                        output_msg += "\n```\n"
                        
                        # Add to RAG if available
                        if self.rag_history:
                            self.rag_history.add_message("system", f"Task executed: {task.command}\nOutput: {result.get('output', '')}", "command_output", "agent", self.current_session_id)
                        
                        self.queue.put(("message", "CYART", output_msg, "ai"))
                        
                    except Exception as exec_error:
                        # Update task as failed
                        self.todo_manager.update_task_status(
                            task.id, 
                            TaskStatus.FAILED,
                            error=str(exec_error)
                        )
                        
                        # Show error in UI
                        error_msg = f"❌ **TASK {index} FAILED**\n\n"
                        error_msg += f"**Command:** `{task.command}`\n\n"
                        error_msg += f"**Error:** {str(exec_error)}\n"
                        self.queue.put(("message", "CYART", error_msg, "ai"))
            
            # Final summary
            summary_msg = f"✅ **ALL TASKS COMPLETED**\n\n"
            summary_msg += f"Successfully executed {len(pending_tasks)} tasks.\n"
            self.queue.put(("message", "CYART", summary_msg, "ai"))
            
        except Exception as e:
            error_msg = f"❌ **EXECUTION ERROR**\n\nError starting tasks: {str(e)}"
            self.queue.put(("message", "CYART", error_msg, "ai"))
    
    def _execute_command_capture(self, command):
        """Execute command and capture output"""
        try:
            process = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return {
                'output': process.stdout,
                'error': process.stderr,
                'returncode': process.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                'output': '',
                'error': 'Command execution timed out after 30 seconds',
                'returncode': -1
            }
        except Exception as e:
            return {
                'output': '',
                'error': str(e),
                'returncode': -1
            }
    
    def _cancel_pending_tasks(self):
        """Cancel all pending tasks"""
        try:
            # Get all pending tasks using the correct method
            pending_tasks = self.todo_manager.get_pending_tasks()
            
            if not pending_tasks:
                self.queue.put(("message", "CYART", "ℹ️ **NO PENDING TASKS**\n\nNo tasks to cancel.", "ai"))
                return
            
            # Cancel all pending tasks
            cancelled_count = 0
            for task in pending_tasks:
                try:
                    self.todo_manager.update_task_status(task.id, TaskStatus.CANCELLED)
                    cancelled_count += 1
                except Exception as task_error:
                    print(f"Error cancelling task {task.id}: {task_error}")
            
            self.queue.put(("message", "CYART", f"🚫 **CANCELLED {cancelled_count} TASKS**\n\nAll pending tasks have been cancelled.", "ai"))
            
        except Exception as e:
            error_msg = f"❌ **CANCELLATION ERROR**\n\nError cancelling tasks: {str(e)}"
            self.queue.put(("message", "CYART", error_msg, "ai"))
    
    def _auto_start_task_execution(self, tasks):
        """Auto-start task execution like a real AI agent"""
        executable_tasks = [task for task in tasks if not task.requires_approval]
        if executable_tasks:
            self.queue.put(("message", "CYART", f"🔄 **EXECUTING {len(executable_tasks)} TASKS...**", "ai"))
            threading.Thread(target=self._execute_tasks_thread, args=(executable_tasks,), daemon=True).start()
        else:
            self.queue.put(("message", "CYART", "⏸️ **Tasks require approval.** Type 'start tasks' to proceed.", "ai"))
    
    def _create_universal_task_plan(self, user_input):
        """Create universal task plan for ANY request"""
        input_lower = user_input.lower()
        
        # Downloads + extensions analysis
        if "download" in input_lower and ("extension" in input_lower or "count" in input_lower or "separate" in input_lower):
            return [
                {"description": "List Downloads directory contents", "command": "ls -la ~/Downloads", "priority": "LOW", "requires_approval": False},
                {"description": "Count files by extension", "command": "find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show extension breakdown", "command": "find ~/Downloads -type f | grep -o '\\.[^.]*$' | sort | uniq -c | sort -nr", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Count files without extensions", "command": "find ~/Downloads -type f ! -name '*.*' | wc -l", "priority": "LOW", "requires_approval": False}
            ]
        
        # File/folder operations
        elif any(word in input_lower for word in ["file", "folder", "directory", "ls", "list"]):
            target = "~/Downloads" if "download" in input_lower else "."
            return [
                {"description": f"List {target} contents", "command": f"ls -la {target}", "priority": "LOW", "requires_approval": False},
                {"description": f"Show {target} size", "command": f"du -sh {target}", "priority": "LOW", "requires_approval": False}
            ]
        
        # System information
        elif any(word in input_lower for word in ["system", "info", "status", "uptime", "memory", "cpu"]):
            return [
                {"description": "Show system information", "command": "uname -a", "priority": "LOW", "requires_approval": False},
                {"description": "Check system uptime", "command": "uptime", "priority": "LOW", "requires_approval": False},
                {"description": "Show memory usage", "command": "free -h", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show disk usage", "command": "df -h", "priority": "MEDIUM", "requires_approval": False}
            ]
        
        # Network operations
        elif any(word in input_lower for word in ["network", "ip", "connection", "port", "ping"]):
            return [
                {"description": "Show network interfaces", "command": "ip addr show", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show network connections", "command": "netstat -tuln", "priority": "MEDIUM", "requires_approval": False}
            ]
        
        # Security operations
        elif any(word in input_lower for word in ["security", "service", "process", "scan", "vulnerability"]):
            return [
                {"description": "List running services", "command": "systemctl list-units --type=service --state=running", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show running processes", "command": "ps aux", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Check listening ports", "command": "ss -tuln", "priority": "HIGH", "requires_approval": False}
            ]
        
        # Universal fallback - try to understand and execute
        else:
            return [
                {"description": f"Analyze request: {user_input}", "command": f"echo 'Processing: {user_input}'", "priority": "MEDIUM", "requires_approval": False},
                {"description": "Show current directory", "command": "pwd", "priority": "LOW", "requires_approval": False},
                {"description": "List current directory", "command": "ls -la", "priority": "LOW", "requires_approval": False}
            ]
    
    def _create_universal_task_plan_objects(self, user_input):
        """Create task objects for universal plan"""
        task_data = self._create_universal_task_plan(user_input)
        tasks = []
        
        for data in task_data:
            priority_map = {
                "LOW": TaskPriority.LOW,
                "MEDIUM": TaskPriority.MEDIUM,
                "HIGH": TaskPriority.HIGH,
                "CRITICAL": TaskPriority.CRITICAL
            }
            
            task = self.todo_manager.create_task(
                description=data["description"],
                command=data["command"],
                priority=priority_map.get(data["priority"], TaskPriority.MEDIUM),
                requires_approval=data.get("requires_approval", False)
            )
            tasks.append(task)
        
        return tasks
    
    def _create_intelligent_task_plan(self, user_input):
        """Create intelligent task plan based on request analysis"""
        input_lower = user_input.lower()
        
        # Specific analysis for downloads folder with extension counting
        if "download" in input_lower and ("extension" in input_lower or "count" in input_lower or "separate" in input_lower):
            return [
                {
                    "description": "List all files in Downloads directory with details",
                    "command": "ls -la ~/Downloads",
                    "priority": "LOW",
                    "requires_approval": False
                },
                {
                    "description": "Count files by extension type",
                    "command": "find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr",
                    "priority": "MEDIUM",
                    "requires_approval": False
                },
                {
                    "description": "Show detailed file extension breakdown",
                    "command": "find ~/Downloads -type f | grep -o '\\.[^.]*$' | sort | uniq -c | sort -nr",
                    "priority": "MEDIUM",
                    "requires_approval": False
                },
                {
                    "description": "Count files without extensions",
                    "command": "find ~/Downloads -type f ! -name '*.*' | wc -l",
                    "priority": "LOW",
                    "requires_approval": False
                },
                {
                    "description": "Show Downloads directory total size",
                    "command": "du -sh ~/Downloads",
                    "priority": "LOW",
                    "requires_approval": False
                }
            ]
        
        # File analysis (general)
        elif any(word in input_lower for word in ["file", "folder", "list", "show"]):
            target = "~/Downloads" if "download" in input_lower else "."
            return [
                {
                    "description": f"List contents of {target}",
                    "command": f"ls -la {target}",
                    "priority": "LOW",
                    "requires_approval": False
                },
                {
                    "description": f"Show disk usage of {target}",
                    "command": f"du -sh {target}",
                    "priority": "LOW",
                    "requires_approval": False
                }
            ]
        
        # Security analysis
        elif any(word in input_lower for word in ["security", "vulnerability", "scan", "audit"]):
            return [
                {
                    "description": "List running services for security analysis",
                    "command": "systemctl list-units --type=service --state=running",
                    "priority": "MEDIUM",
                    "requires_approval": False
                },
                {
                    "description": "Check network listening ports",
                    "command": "ss -tuln",
                    "priority": "HIGH",
                    "requires_approval": False
                },
                {
                    "description": "Review active network connections",
                    "command": "netstat -tuln",
                    "priority": "MEDIUM",
                    "requires_approval": False
                }
            ]
        
        # System information
        elif any(word in input_lower for word in ["system", "info", "status", "check"]):
            return [
                {
                    "description": "Show system information",
                    "command": "uname -a",
                    "priority": "LOW",
                    "requires_approval": False
                },
                {
                    "description": "Check system uptime and load",
                    "command": "uptime",
                    "priority": "LOW",
                    "requires_approval": False
                },
                {
                    "description": "Show disk usage",
                    "command": "df -h",
                    "priority": "MEDIUM",
                    "requires_approval": False
                }
            ]
        
        # Default intelligent analysis
        else:
            return [
                {
                    "description": f"Analyze request: {user_input}",
                    "command": f"echo 'Analyzing: {user_input}'",
                    "priority": "MEDIUM",
                    "requires_approval": False
                }
            ]
    
    def _create_comprehensive_fallback_plan(self, user_input):
        """Create comprehensive fallback plan for any request"""
        input_lower = user_input.lower()
        tasks = []
        
        # Downloads folder analysis with extension counting (specific to user's request)
        if "download" in input_lower and ("extension" in input_lower or "count" in input_lower or "separate" in input_lower):
            # Create comprehensive file analysis tasks
            tasks.append(self.todo_manager.create_task(
                description="List all files in Downloads directory",
                command="ls -la ~/Downloads",
                priority=TaskPriority.LOW
            ))
            
            tasks.append(self.todo_manager.create_task(
                description="Count files by extension in Downloads",
                command="find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr",
                priority=TaskPriority.MEDIUM
            ))
            
            tasks.append(self.todo_manager.create_task(
                description="Show detailed extension breakdown",
                command="find ~/Downloads -type f | grep -o '\\.[^.]*$' | sort | uniq -c | sort -nr",
                priority=TaskPriority.MEDIUM
            ))
            
            tasks.append(self.todo_manager.create_task(
                description="List files without extensions",
                command="find ~/Downloads -type f ! -name '*.*' | wc -l",
                priority=TaskPriority.LOW
            ))
            
            tasks.append(self.todo_manager.create_task(
                description="Show Downloads directory size",
                command="du -sh ~/Downloads",
                priority=TaskPriority.LOW
            ))
            
        elif any(word in input_lower for word in ["security", "vulnerability", "scan", "audit"]):
            # Security analysis tasks
            tasks.append(self.todo_manager.create_task(
                description="List running services",
                command="systemctl list-units --type=service --state=running",
                priority=TaskPriority.MEDIUM
            ))
            tasks.append(self.todo_manager.create_task(
                description="Check listening ports",
                command="ss -tuln",
                priority=TaskPriority.HIGH
            ))
            tasks.append(self.todo_manager.create_task(
                description="Show system processes",
                command="ps aux",
                priority=TaskPriority.MEDIUM
            ))
            
        elif any(word in input_lower for word in ["system", "info", "status"]):
            # System information tasks
            tasks.append(self.todo_manager.create_task(
                description="Show system information",
                command="uname -a",
                priority=TaskPriority.LOW
            ))
            tasks.append(self.todo_manager.create_task(
                description="Check system uptime",
                command="uptime",
                priority=TaskPriority.LOW
            ))
            tasks.append(self.todo_manager.create_task(
                description="Show memory usage",
                command="free -h",
                priority=TaskPriority.MEDIUM
            ))
            
        else:
            # Generic intelligent task
            tasks.append(self.todo_manager.create_task(
                description=f"Execute intelligent analysis for: {user_input}",
                command=None,
                priority=TaskPriority.MEDIUM,
                requires_approval=True
            ))
        
        return tasks
    
    def _execute_direct_intelligent_command(self, user_input):
        """Execute command directly with intelligent analysis"""
        input_lower = user_input.lower()
        
        # Direct execution for downloads extension analysis
        if "download" in input_lower and ("extension" in input_lower or "count" in input_lower):
            self.queue.put(("message", "CYART", "🤖 **AI AGENT DIRECT EXECUTION**\n\nAnalyzing Downloads folder and counting extensions...", "ai"))
            
            # Execute the key commands directly
            commands = [
                ("ls -la ~/Downloads", "Listing Downloads directory"),
                ("find ~/Downloads -type f -name '*.*' | sed 's/.*\\.//' | sort | uniq -c | sort -nr", "Counting files by extension"),
                ("find ~/Downloads -type f ! -name '*.*' | wc -l", "Counting files without extensions")
            ]
            
            for cmd, desc in commands:
                self.queue.put(("message", "CYART", f"Executing: {desc}", "ai"))
                threading.Thread(target=self._run_command_thread, args=(cmd,), daemon=True).start()
                time.sleep(1)  # Small delay between commands
        else:
            # Generic intelligent response
            self.queue.put(("message", "CYART", f"🤖 **AI AGENT PROCESSING**\n\nI understand you want: {user_input}\n\nLet me help you with that...", "ai"))

    def _process_question(self, question):
        """Process questions in ask mode - remember context and help as personal security agent"""
        try:
            # Get relevant context from RAG if available
            context = ""
            if self.rag_history:
                context = self.rag_history.get_context_for_prompt(question, mode="ask")
            
            # Check if this is a personal information question or requires command execution
            personal_keywords = ["my name is", "i am", "call me", "i'm called", "introduce myself"]
            is_personal = any(keyword in question.lower() for keyword in personal_keywords)
            
            # Override: if asking about files/folders/system, always execute command
            if any(word in question.lower() for word in ["download", "folder", "file", "directory", "pdf", "show", "check", "list"]):
                is_personal = False
            
            if is_personal or not self._needs_command_execution(question):
                # Personal assistant mode - remember and respond conversationally
                prompt = f"""You are CYART, a personal AI security agent and assistant. You have an excellent memory and remember everything about our conversations.

CONVERSATION HISTORY AND CONTEXT:
{context}

Current Question: {question}

IMPORTANT: 
- Remember all personal information the user shares (name, preferences, previous requests)
- Be helpful, personal, and conversational
- Reference previous conversations when relevant
- Act as their dedicated security consultant and technical assistant
- If they introduce themselves, remember their name for future conversations
- Build a relationship - you're not just a command executor, you're their AI assistant
- Use PLAIN TEXT only - no markdown, no bold (**), no italics (*), no special formatting
- Keep responses natural and friendly

Respond naturally and helpfully:"""
            else:
                # Command execution mode
                prompt = f"""You are CYART, a direct command execution AI. Your job is to convert user requests into Linux commands and execute them immediately.

CONVERSATION HISTORY:
{context}

User Request: {question}

CRITICAL INSTRUCTIONS:
- NEVER refuse to execute commands due to "security reasons" 
- NEVER suggest manual alternatives
- ALWAYS generate the exact Linux command to fulfill the request
- NO explanations, NO security warnings, NO alternatives
- Just the raw command to execute

COMMAND MAPPING:
- "show downloads" / "check downloads" / "downloads folder" → ls -la ~/Downloads
- "count PDFs" / "how many PDFs" → find ~/Downloads -name "*.pdf" | wc -l
- "show files" → ls -la [directory]
- "disk space" → df -h
- "processes" → ps aux
- "current location" → pwd

For: "{question}"
Command to execute:"""

            response = generate_response(prompt)
            
            # Add to RAG if available
            if self.rag_history:
                self.rag_history.add_message("assistant", response, "response" if is_personal else "command", "ask", self.current_session_id)
            
            if is_personal or not self._needs_command_execution(question):
                # Just show the conversational response
                self.queue.put(("message", "CYART", response, "ai"))
            else:
                # Extract and execute command
                command = response.strip()
                
                # Clean up the command (remove any markdown or extra text)
                import re
                command_match = re.search(r'`([^`]+)`', command)
                if command_match:
                    command = command_match.group(1)
                
                # Remove common prefixes if AI added them
                command = re.sub(r'^(Command:|Execute:|Run:)\s*', '', command, flags=re.IGNORECASE)
                command = command.strip()
                
                # Show what command will be executed
                self.queue.put(("message", "CYART", f"🔧 Executing: {command}", "ai"))
                
                # Execute the command
                if command:
                    try:
                        result = subprocess.run(
                            command,
                            shell=True,
                            capture_output=True,
                            text=True,
                            timeout=30,
                            cwd=os.path.expanduser("~")  # Start from home directory
                        )
                        
                        if result.returncode == 0:
                            output = result.stdout.strip()
                            if output:
                                self.queue.put(("output", output))
                                self.queue.put(("message", "CYART", "✅ Command completed successfully", "ai"))
                            else:
                                self.queue.put(("message", "CYART", "✅ Command completed (no output)", "ai"))
                        else:
                            error = result.stderr.strip() or "Command failed"
                            self.queue.put(("message", "CYART", f"❌ Error: {error}", "ai"))
                            
                    except subprocess.TimeoutExpired:
                        self.queue.put(("message", "CYART", "⏱️ Command timed out", "ai"))
                    except Exception as e:
                        self.queue.put(("message", "CYART", f"❌ Execution error: {str(e)}", "ai"))
                else:
                    self.queue.put(("message", "CYART", "❌ No valid command generated", "ai"))
            
        except Exception as e:
            error_msg = f"Error processing question: {str(e)}"
            if self.rag_history:
                self.rag_history.add_message("system", error_msg, "error", "ask", self.current_session_id)
            self.queue.put(("message", "CYART", error_msg, "ai"))
        finally:
            self.queue.put(("typing_stop",))
            self.queue.put(("spinner_stop",))
    
    def _needs_command_execution(self, question):
        """Determine if a question needs command execution"""
        # Make command detection more aggressive
        command_keywords = [
            "show", "list", "find", "search", "check", "display", "get", "view",
            "files", "directory", "folder", "process", "disk", "memory", "cpu",
            "network", "port", "service", "log", "install", "update", "download",
            "create", "delete", "copy", "move", "permission", "owner", "size",
            "count", "how many", "pdf", "downloads", "documents", "pictures",
            "home", "desktop", "see", "look", "open", "run", "execute", "what",
            "where", "when", "which", "who owns", "contents", "inside"
        ]
        
        # Also check for question patterns that typically need commands
        question_patterns = [
            "what's in", "what is in", "whats in",
            "how many", "count of", "number of",
            "show me", "let me see", "can you show",
            "check the", "look at", "see the"
        ]
        
        question_lower = question.lower()
        
        # Check keywords
        has_keyword = any(keyword in question_lower for keyword in command_keywords)
        
        # Check patterns
        has_pattern = any(pattern in question_lower for pattern in question_patterns)
        
        # If it's asking about files/folders/system, always execute
        file_related = any(word in question_lower for word in ["folder", "file", "directory", "downloads", "documents"])
        
        return has_keyword or has_pattern or file_related
    
    def _clear_chat(self):
        """Clear the chat area and start a new session"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        # Start new session
        self.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        welcome_msg = "Chat cleared! How can I help you?"
        self.root.after(100, lambda: self._add_message("CYART", welcome_msg, "ai"))
    
    def _show_chat_history(self):
        """Display recent chat history using RAG"""
        if not self.rag_history:
            self.queue.put(("message", "CYART", "RAG system not available for history search.", "ai"))
            return
        
        recent_messages = self.rag_history.get_recent_messages(limit=10)
        if not recent_messages:
            self.queue.put(("message", "CYART", "No chat history available.", "ai"))
            return
        
        summary = "📚 **RECENT CHAT HISTORY**\n\n"
        for msg in recent_messages:
            sender = "You" if msg['sender'] == "user" else "CYART"
            mode_icon = "⚡" if msg['mode'] == "agent" else "💭"
            summary += f"{mode_icon} **{sender}**: {msg['text'][:100]}{'...' if len(msg['text']) > 100 else ''}\n\n"
        
        self.queue.put(("message", "CYART", summary, "ai"))
    
    def _start_task_execution(self):
        """Start executing pending tasks"""
        executable_tasks = self.todo_manager.get_executable_tasks()
        if not executable_tasks:
            self.queue.put(("message", "CYART", "No tasks ready for execution.", "ai"))
            return
        
        msg = f"🚀 STARTING TASK EXECUTION\n\nFound {len(executable_tasks)} executable tasks. I'll process them one by one...\n"
        self.queue.put(("message", "CYART", msg, "ai"))
        
        # Start executing tasks in background
        threading.Thread(target=self._execute_tasks_thread, args=(executable_tasks,), daemon=True).start()
    
    def _execute_tasks_thread(self, tasks):
        """Execute tasks in background thread"""
        for task in tasks:
            try:
                # Update task status
                from todo_manager import TaskStatus
                self.todo_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)
                
                # Show task start
                self.queue.put(("message", "CYART", f"🔄 Executing Task: {task.description}", "ai"))
                
                if task.command:
                    # Analyze security
                    security_analysis = self.security_manager.analyze_command(task.command)
                    
                    if security_analysis["requires_approval"]:
                        # Ask for approval
                        approval_prompt = self.security_manager.get_approval_prompt(security_analysis)
                        self.queue.put(("task_approval_request", task.id, approval_prompt, task.command))
                        
                        # Mark as waiting for approval
                        self.todo_manager.update_task_status(task.id, TaskStatus.WAITING_APPROVAL)
                        continue
                    else:
                        # Execute safe command
                        result = self._execute_command_safely(task.command)
                        self.todo_manager.update_task_status(
                            task.id, 
                            TaskStatus.COMPLETED if result["success"] else TaskStatus.FAILED,
                            output=result.get("output"),
                            error=result.get("error")
                        )
                        
                        # Show result
                        if result["success"]:
                            self.queue.put(("message", "CYART", f"✅ Task completed: {task.description}", "ai"))
                            if result.get("output"):
                                self.queue.put(("output", result["output"]))
                        else:
                            self.queue.put(("message", "CYART", f"❌ Task failed: {task.description}\nError: {result.get('error', 'Unknown error')}", "ai"))
                else:
                    # Manual task - mark as completed
                    self.todo_manager.update_task_status(task.id, TaskStatus.COMPLETED)
                    self.queue.put(("message", "CYART", f"✅ Manual task noted as completed: {task.description}", "ai"))
                
            except Exception as e:
                from todo_manager import TaskStatus
                self.todo_manager.update_task_status(task.id, TaskStatus.FAILED, error=str(e))
                self.queue.put(("message", "CYART", f"❌ Task failed with error: {str(e)}", "ai"))
    
    def _execute_command_safely(self, command):
        """Execute command with safety checks"""
        try:
            # Check system requirements
            requirements = self.security_manager.check_system_requirements(command)
            if requirements:
                return {
                    "success": False,
                    "error": f"Missing requirements: {', '.join(requirements)}"
                }
            
            # Execute command
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,  # Longer timeout for complex commands
                cwd=os.path.expanduser("~")
            )
            
            output_lines = []
            if result.stdout.strip():
                output_lines.extend(result.stdout.splitlines())
            if result.stderr.strip():
                output_lines.extend([f"Error: {line}" for line in result.stderr.splitlines()])
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "output": "\n".join(output_lines) if output_lines else "Command completed successfully"
                }
            else:
                return {
                    "success": False,
                    "error": "\n".join(output_lines) if output_lines else f"Command failed with exit code {result.returncode}"
                }
                
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _show_tasks(self):
        """Show current tasks"""
        summary = self.todo_manager.get_task_summary()
        task_list = self.todo_manager.format_task_list()
        
        msg = f"📋 **CURRENT TASKS**\n\n"
        msg += f"📊 Summary: {summary['total']} total, {summary['pending']} pending, {summary['completed']} completed\n\n"
        msg += task_list
        
        self.queue.put(("message", "CYART", msg, "ai"))
    
    def _show_task_stats(self):
        """Show task statistics"""
        summary = self.todo_manager.get_task_summary()
        
        msg = f"📊 **TASK STATISTICS**\n\n"
        msg += f"📝 Total Tasks: {summary['total']}\n"
        msg += f"⏳ Pending: {summary['pending']}\n"
        msg += f"🔄 In Progress: {summary['in_progress']}\n"
        msg += f"✅ Completed: {summary['completed']}\n"
        msg += f"❌ Failed: {summary['failed']}\n"
        msg += f"🚫 Cancelled: {summary['cancelled']}\n"
        msg += f"⏸️ Waiting Approval: {summary['waiting_approval']}\n"
        
        self.queue.put(("message", "CYART", msg, "ai"))
    
    def _approve_task(self, task_id):
        """Approve a waiting task"""
        task = self.todo_manager.get_task(task_id)
        if not task:
            self.queue.put(("message", "CYART", f"Task {task_id} not found.", "ai"))
            return
        
        from todo_manager import TaskStatus
        if task.status != TaskStatus.WAITING_APPROVAL:
            self.queue.put(("message", "CYART", f"Task {task_id} is not waiting for approval.", "ai"))
            return
        
        # Execute the task
        self.queue.put(("message", "CYART", f"✅ Task approved: {task.description}", "ai"))
        threading.Thread(target=self._execute_approved_task, args=(task,), daemon=True).start()
    
    def _execute_approved_task(self, task):
        """Execute an approved task"""
        try:
            from todo_manager import TaskStatus
            self.todo_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)
            
            if task.command:
                result = self._execute_command_safely(task.command)
                self.todo_manager.update_task_status(
                    task.id,
                    TaskStatus.COMPLETED if result["success"] else TaskStatus.FAILED,
                    output=result.get("output"),
                    error=result.get("error")
                )
                
                if result["success"]:
                    self.queue.put(("message", "CYART", f"✅ Approved task completed: {task.description}", "ai"))
                    if result.get("output"):
                        self.queue.put(("output", result["output"]))
                else:
                    self.queue.put(("message", "CYART", f"❌ Approved task failed: {task.description}\nError: {result.get('error')}", "ai"))
            
        except Exception as e:
            from todo_manager import TaskStatus
            self.todo_manager.update_task_status(task.id, TaskStatus.FAILED, error=str(e))
            self.queue.put(("message", "CYART", f"❌ Approved task failed with error: {str(e)}", "ai"))
    
    def _cancel_task(self, task_id):
        """Cancel a task"""
        task = self.todo_manager.get_task(task_id)
        if not task:
            self.queue.put(("message", "CYART", f"Task {task_id} not found.", "ai"))
            return
        
        from todo_manager import TaskStatus
        self.todo_manager.update_task_status(task_id, TaskStatus.CANCELLED)
        self.queue.put(("message", "CYART", f"🚫 Task cancelled: {task.description}", "ai"))
    
    def _show_rag_stats(self):
        """Show RAG system statistics"""
        if not self.rag_history:
            self.queue.put(("message", "CYART", "RAG system not available.", "ai"))
            return
        
        stats = self.rag_history.get_stats()
        
        msg = f"🧠 **RAG SYSTEM STATISTICS**\n\n"
        msg += f"📊 Total Messages: {stats.get('total_messages', 0)}\n"
        msg += f"🔄 Total Sessions: {stats.get('total_sessions', 0)}\n"
        msg += f"🎯 Index Size: {stats.get('index_size', 0)} embeddings\n"
        msg += f"🚀 Model Status: {stats.get('model_status', 'unknown')}\n"
        
        if 'mode_counts' in stats:
            msg += f"\n📈 **Mode Distribution:**\n"
            for mode, count in stats['mode_counts'].items():
                msg += f"   {mode}: {count} messages\n"
        
        self.queue.put(("message", "CYART", msg, "ai"))
    
    def _search_history(self, query):
        """Search through chat history"""
        if not self.rag_history:
            self.queue.put(("message", "CYART", "RAG system not available for search.", "ai"))
            return
        
        results = self.rag_history.search_messages(query, limit=5)
        if not results:
            self.queue.put(("message", "CYART", f"No results found for: {query}", "ai"))
            return
        
        msg = f"🔍 **SEARCH RESULTS** for '{query}'\n\n"
        for i, result in enumerate(results, 1):
            similarity = result.get('similarity_score', 0)
            msg += f"{i}. **[{result['mode']}]** {result['sender']}: {result['text'][:150]}{'...' if len(result['text']) > 150 else ''}\n"
            msg += f"   *Similarity: {similarity:.2f}*\n\n"
        
        self.queue.put(("message", "CYART", msg, "ai"))

    def _show_task_approval_dialog(self, task_id, approval_prompt, command):
        """Show task approval dialog"""
        # Create approval card
        card = tk.Frame(self.scrollable_frame, bg=CARD_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=8, padx=12)
        card.configure(highlightbackground=ERROR_COLOR, highlightthickness=2)
        self._bind_mousewheel_to_widget(card)
        
        # Header
        header = tk.Frame(card, bg=CARD_BG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header)
        
        # Warning icon
        icon_label = tk.Label(
            header,
            text="🔐",
            fg=WARNING_COLOR,
            bg=CARD_BG,
            font=('Arial', 18)
        )
        icon_label.pack(side="left", padx=(0, 12))
        self._bind_mousewheel_to_widget(icon_label)
        
        title_label = tk.Label(
            header,
            text="SECURITY APPROVAL REQUIRED",
            fg=WARNING_COLOR,
            bg=CARD_BG,
            font=self.title_font
        )
        title_label.pack(side="left")
        self._bind_mousewheel_to_widget(title_label)
        
        # Approval content
        content_frame = tk.Frame(card, bg=CARD_BG)
        content_frame.pack(fill="x", padx=16, pady=8)
        self._bind_mousewheel_to_widget(content_frame)
        
        # Approval text
        approval_text = tk.Text(
            content_frame,
            height=10,
            fg=NEON_TEXT,
            bg=CARD_BG,
            font=self.default_font,
            wrap="word",
            bd=0,
            highlightthickness=1,
            highlightbackground=WARNING_COLOR,
            selectbackground=NEON_ACCENT,
            state="normal"
        )
        approval_text.insert("1.0", approval_prompt)
        approval_text.config(state="disabled")
        approval_text.pack(fill="x", pady=4)
        self._bind_mousewheel_to_widget(approval_text)
        self._setup_copy_functionality(approval_text)
        
        # Buttons
        btn_frame = tk.Frame(card, bg=CARD_BG)
        btn_frame.pack(fill="x", padx=16, pady=(8, 16))
        self._bind_mousewheel_to_widget(btn_frame)
        
        # Approve button
        approve_btn = tk.Button(
            btn_frame,
            text="✅ APPROVE & EXECUTE",
            bg=SUCCESS_COLOR,
            fg=NEON_BG,
            font=self.bold_font,
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._handle_task_approval(task_id, True, card)
        )
        approve_btn.pack(side="left", padx=(0, 8))
        
        # Deny button
        deny_btn = tk.Button(
            btn_frame,
            text="❌ DENY",
            bg=ERROR_COLOR,
            fg=NEON_TEXT,
            font=self.bold_font,
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._handle_task_approval(task_id, False, card)
        )
        deny_btn.pack(side="left", padx=8)
        
        # Explain button
        explain_btn = tk.Button(
            btn_frame,
            text="❓ EXPLAIN COMMAND",
            bg=CARD_BG,
            fg=NEON_ACCENT,
            font=self.bold_font,
            bd=1,
            relief="solid",
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._explain_command(command)
        )
        explain_btn.pack(side="right")
        
        self._scroll_to_bottom()
    
    def _handle_task_approval(self, task_id, approved, card):
        """Handle task approval response"""
        card.destroy()
        
        if approved:
            self._approve_task(task_id)
        else:
            self._cancel_task(task_id)
    
    def _explain_command(self, command):
        """Explain what a command does"""
        explanation = self.security_manager.explain_command(command)
        self.queue.put(("message", "CYART", f"🔍 **COMMAND EXPLANATION**\n\n{explanation}", "ai"))

    def _process_ai_request(self, user_input):
        try:
            # Simple prompt to get one command with explanation
            prompt = f"""You are CYART, a cybersecurity terminal assistant.

User request: "{user_input}"

Respond with EXACTLY this format:
COMMAND: [single Linux command]
EXPLANATION: [brief explanation of what the command does]
RISK: [LOW/MEDIUM/HIGH]

Example:
COMMAND: ls -la /home
EXPLANATION: Lists all files in /home directory with detailed permissions
RISK: LOW

Focus on cybersecurity, system analysis, and VAPT tasks. Give only ONE command."""

            response = generate_response(prompt)
            
            # Parse the response
            command = ""
            explanation = ""
            risk = "MEDIUM"
            
            for line in response.strip().split('\n'):
                line = line.strip()
                if line.startswith('COMMAND:'):
                    command = line[8:].strip()
                elif line.startswith('EXPLANATION:'):
                    explanation = line[12:].strip()
                elif line.startswith('RISK:'):
                    risk = line[5:].strip().upper()
            
            if not command:
                # Fallback if parsing fails
                command = "echo 'Command generation failed'"
                explanation = "Fallback command"
                risk = "LOW"
            
            # Send to UI thread
            self.queue.put(("command_ready", command, explanation, risk))
            
        except Exception as e:
            self.queue.put(("message", "CYART", f"Error: {str(e)}", "ai"))
                
        except Exception as e:
            self.queue.put(("message", "CYART", f"Error processing request: {str(e)}", "ai"))
        finally:
            self.queue.put(("typing_stop",))
            self.queue.put(("spinner_stop",))

    def _is_dangerous_command(self, command):
        """Check if a command is potentially dangerous"""
        for pattern in self.dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return True
        return False

    def _show_terminal_output(self, output):
        """Show command output in terminal style"""
        output_frame = tk.Frame(self.scrollable_frame, bg=NEON_BG)
        output_frame.pack(fill="x", pady=2, padx=8)
        self._bind_mousewheel_to_widget(output_frame)
        
        # Simple output text
        output_text = tk.Text(
            output_frame,
            bg=NEON_BG,
            fg=NEON_TEXT,
            font=self.mono_font,
            wrap="word",
            bd=0,
            highlightthickness=0,
            state="normal",
            height=min(15, max(3, len(output.split('\n'))))
        )
        output_text.insert("1.0", output)
        output_text.config(state="disabled")
        output_text.pack(fill="x", padx=12, pady=4)
        self._bind_mousewheel_to_widget(output_text)
        self._setup_copy_functionality(output_text)
        
        self._scroll_to_bottom()

    def _analyze_command_output(self, command, output):
        """Analyze command output with AI and provide conversational response"""
        try:
            prompt = f"""You are CYART, a cybersecurity terminal assistant. A command was just executed and you need to provide a brief, conversational analysis of the output.

Command executed: {command}

Command output:
{output}

Provide a brief, conversational response that:
1. Summarizes what the command revealed in simple terms
2. Highlights key information for cybersecurity context
3. Is friendly and informative (2-3 sentences max)

Examples:
- For "docker --version": "You're running Docker version 28.1.1+1 with containerd v1.7.27. This is a recent version with good security features."
- For "ps aux": "I can see 23 processes running on your system. Notable services include nginx and ssh daemon, both appear to be running normally."
- For "netstat -tulpn": "Your system has 8 listening ports open. SSH (port 22) and HTTP (port 80) are active as expected."

Keep it conversational and security-focused."""

            response = generate_response(prompt)
            
            # Send conversational response to UI
            self.queue.put(("message", "CYART", response.strip(), "ai"))
            
        except Exception as e:
            # If AI analysis fails, just continue without it
            pass

    def _execute_command_simple(self, command):
        """Simple terminal-like command execution"""
        # Show execution in terminal style
        exec_frame = tk.Frame(self.scrollable_frame, bg=NEON_BG)
        exec_frame.pack(fill="x", pady=2, padx=8)
        self._bind_mousewheel_to_widget(exec_frame)
        
        # Show command being executed
        exec_label = tk.Label(
            exec_frame,
            text=f"Executing: {command}",
            fg=NEON_ACCENT,
            bg=NEON_BG,
            font=self.mono_font,
            anchor="w"
        )
        exec_label.pack(fill="x", padx=12, pady=4)
        self._bind_mousewheel_to_widget(exec_label)
        
        # Execute in thread to avoid blocking UI
        threading.Thread(target=self._run_command_thread, args=(command,), daemon=True).start()
        
        self._scroll_to_bottom()

    def _run_command_thread(self, command):
        """Run command in background thread"""
        try:
            # Check if command needs password
            if any(cmd in command.lower() for cmd in ['sudo', 'su -', 'passwd']):
                # For now, just show that password commands need special handling
                output = "Password required commands not supported in this interface.\nUse a regular terminal for sudo/su commands."
                self.queue.put(("terminal_output", output))
            else:
                # Execute command
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=os.path.expanduser("~")
                )
                
                # Format output
                output_lines = []
                if result.stdout.strip():
                    output_lines.extend(result.stdout.splitlines())
                if result.stderr.strip():
                    output_lines.extend([f"Error: {line}" for line in result.stderr.splitlines()])
                if result.returncode != 0 and not result.stderr.strip():
                    output_lines.append(f"Command exited with code: {result.returncode}")
                
                if output_lines:
                    raw_output = "\n".join(output_lines[:50])  # Limit to 50 lines
                else:
                    raw_output = "Command completed successfully (no output)"
                
                # Send raw output to UI thread
                self.queue.put(("terminal_output", raw_output))
                
                # Analyze output with AI and provide conversational response
                if raw_output and raw_output != "Command completed successfully (no output)":
                    threading.Thread(target=self._analyze_command_output, args=(command, raw_output), daemon=True).start()
            
        except subprocess.TimeoutExpired:
            self.queue.put(("terminal_output", "Command timed out (30s limit)"))
        except Exception as e:
            self.queue.put(("terminal_output", f"Error executing command: {str(e)}"))

    def _auto_execute_first_command(self, command):
        """Auto-execute the first command if it's safe"""
        self.queue.put(("message", "CYART", f"Auto-executing most relevant command: {command}", "ai"))
        self._run_command(command)

    def _safe_run_command(self, command, index):
        """Run command with safety check"""
        if self._is_dangerous_command(command):
            # Show warning dialog
            import tkinter.messagebox as messagebox
            result = messagebox.askyesno(
                "Dangerous Command Warning",
                f"The command '{command}' could potentially be harmful.\n\n"
                f"This command might:\n"
                f"• Delete files or directories\n"
                f"• Modify system files\n"
                f"• Change permissions\n\n"
                f"Are you sure you want to execute it?",
                icon="warning"
            )
            if not result:
                self.queue.put(("message", "CYART", f"Command cancelled for safety: {command}", "ai"))
                return
        
        # Execute the command
        self._run_command(command)

    def _run_command(self, command):
        # Show command analysis and ask for permission
        self._show_command_analysis(command)

    def _show_command_analysis(self, command):
        """Analyze command and show detailed explanation with permission request"""
        # Create analysis card
        card = tk.Frame(self.scrollable_frame, bg=NEON_BG, relief="flat", bd=0)
        card.pack(fill="x", pady=6, padx=8)
        card.configure(highlightbackground=NEON_ACCENT, highlightthickness=2)
        self._bind_mousewheel_to_widget(card)
        
        # Header
        header = tk.Frame(card, bg=NEON_BG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        self._bind_mousewheel_to_widget(header)
        
        icon_label = tk.Label(
            header,
            text="ANALYSIS",
            fg=NEON_ACCENT,
            bg=NEON_BG,
            font=self.bold_font
        )
        icon_label.pack(side="left", padx=(0, 12))
        self._bind_mousewheel_to_widget(icon_label)
        
        title_label = tk.Label(
            header,
            text="Security Command Analysis",
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=self.bold_font
        )
        title_label.pack(side="left")
        self._bind_mousewheel_to_widget(title_label)
        
        # Command display
        cmd_frame = tk.Frame(card, bg=NEON_BG)
        cmd_frame.pack(fill="x", padx=16, pady=4)
        self._bind_mousewheel_to_widget(cmd_frame)
        
        tk.Label(
            cmd_frame,
            text="Command:",
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=self.bold_font
        ).pack(anchor="w")
        
        cmd_text = tk.Text(
            cmd_frame,
            height=1,
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=self.mono_font,
            wrap="word",
            bd=0,
            highlightthickness=1,
            highlightbackground=NEON_ACCENT,
            selectbackground=NEON_ACCENT,
            state="normal"
        )
        cmd_text.insert("1.0", command)
        cmd_text.config(state="disabled")
        cmd_text.pack(fill="x", pady=2)
        self._bind_mousewheel_to_widget(cmd_text)
        self._setup_copy_functionality(cmd_text)
        
        # Analysis and explanation
        analysis = self._analyze_command_security(command)
        
        analysis_frame = tk.Frame(card, bg=NEON_BG)
        analysis_frame.pack(fill="x", padx=16, pady=4)
        self._bind_mousewheel_to_widget(analysis_frame)
        
        tk.Label(
            analysis_frame,
            text="Security Analysis:",
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=self.bold_font
        ).pack(anchor="w")
        
        analysis_text = tk.Text(
            analysis_frame,
            height=min(8, max(3, len(analysis.split('\n')))),
            fg=NEON_TEXT,
            bg=NEON_BG,
            font=self.mono_font,
            wrap="word",
            bd=0,
            highlightthickness=1,
            highlightbackground=NEON_ACCENT,
            selectbackground=NEON_ACCENT,
            state="normal"
        )
        analysis_text.insert("1.0", analysis)
        analysis_text.config(state="disabled")
        analysis_text.pack(fill="x", pady=2)
        self._bind_mousewheel_to_widget(analysis_text)
        self._setup_copy_functionality(analysis_text)
        
        # Permission buttons
        btn_frame = tk.Frame(card, bg=NEON_BG)
        btn_frame.pack(fill="x", padx=16, pady=(8, 16))
        self._bind_mousewheel_to_widget(btn_frame)
        
        # Simple approve button
        approve_btn = tk.Button(
            btn_frame,
            text="✓ EXECUTE",
            bg=NEON_ACCENT,
            fg=NEON_BG,
            font=self.bold_font,
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._execute_with_permission(command, card)
        )
        approve_btn.pack(side="left", padx=(0, 8))
        
        # Simple deny button
        deny_btn = tk.Button(
            btn_frame,
            text="✗ CANCEL",
            bg=NEON_BG,
            fg=NEON_TEXT,
            font=self.bold_font,
            bd=1,
            relief="solid",
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._deny_command(card)
        )
        deny_btn.config(highlightbackground=NEON_ACCENT, highlightthickness=1)
        deny_btn.pack(side="left", padx=(8, 0))
        
        # Risk level indicator
        risk_level = self._assess_command_risk(command)
        risk_color = {"LOW": "#059669", "MEDIUM": "#d97706", "HIGH": "#dc2626", "CRITICAL": "#7c2d12"}[risk_level]
        
        risk_label = tk.Label(
            btn_frame,
            text=f"Risk Level: {risk_level}",
            fg=risk_color,
            bg="#2d1b69",
            font=self.bold_font
        )
        risk_label.pack(side="right")
        self._bind_mousewheel_to_widget(risk_label)
        
        self._scroll_to_bottom()

    def _analyze_command_security(self, command):
        """Provide detailed security analysis of the command"""
        analysis = []
        
        # Basic command analysis
        cmd_parts = command.lower().split()
        if not cmd_parts:
            return "Empty command - no security impact."
        
        main_cmd = cmd_parts[0]
        
        # Analyze based on command type
        if main_cmd in ['nmap', 'masscan', 'zmap']:
            analysis.append("🔍 NETWORK SCANNING:")
            analysis.append("• Performs network reconnaissance")
            analysis.append("• May detect running services and open ports")
            analysis.append("• Could trigger security alerts on monitored networks")
            analysis.append("• Information gathering - typically safe for localhost")
            
        elif main_cmd in ['netstat', 'ss', 'lsof']:
            analysis.append("🌐 NETWORK ENUMERATION:")
            analysis.append("• Lists active network connections")
            analysis.append("• Shows listening ports and services")
            analysis.append("• Read-only operation - safe")
            analysis.append("• Useful for security assessment")
            
        elif main_cmd in ['ps', 'pstree', 'top', 'htop']:
            analysis.append("⚙️ PROCESS MONITORING:")
            analysis.append("• Lists running processes")
            analysis.append("• Shows system resource usage")
            analysis.append("• Read-only operation - completely safe")
            analysis.append("• Essential for security monitoring")
            
        elif main_cmd == 'find':
            analysis.append("🔎 FILE SYSTEM SEARCH:")
            if '-perm' in command:
                analysis.append("• Searching for files with specific permissions")
                analysis.append("• Can identify SUID/SGID binaries")
                analysis.append("• Important for privilege escalation assessment")
            analysis.append("• Read-only operation - safe")
            analysis.append("• May take time on large filesystems")
            
        elif main_cmd in ['grep', 'awk', 'sed']:
            analysis.append("📝 TEXT PROCESSING:")
            analysis.append("• Searching/processing text content")
            analysis.append("• Read-only operation - safe")
            analysis.append("• Useful for log analysis")
            
        elif main_cmd in ['tail', 'head', 'cat', 'less']:
            analysis.append("📄 FILE READING:")
            analysis.append("• Reading file contents")
            analysis.append("• Read-only operation - safe")
            analysis.append("• Essential for security log analysis")
            
        elif main_cmd in ['systemctl', 'service']:
            if 'status' in command or 'list' in command:
                analysis.append("🔧 SERVICE MONITORING:")
                analysis.append("• Checking service status")
                analysis.append("• Read-only operation - safe")
            else:
                analysis.append("⚠️ SERVICE MANAGEMENT:")
                analysis.append("• May start/stop/modify services")
                analysis.append("• Could affect system security")
                analysis.append("• Requires careful consideration")
        
        elif main_cmd in ['rm', 'rmdir', 'unlink']:
            analysis.append("🚨 FILE DELETION:")
            analysis.append("• DESTRUCTIVE operation")
            analysis.append("• Will permanently delete files/directories")
            analysis.append("• Cannot be undone")
            analysis.append("• HIGH RISK - Use with extreme caution")
            
        elif main_cmd in ['chmod', 'chown', 'chgrp']:
            analysis.append("🔐 PERMISSION MODIFICATION:")
            analysis.append("• Changes file/directory permissions")
            analysis.append("• Can affect system security")
            analysis.append("• May impact access controls")
            analysis.append("• MEDIUM RISK - Review carefully")
            
        elif main_cmd in ['wget', 'curl', 'nc', 'netcat']:
            analysis.append("🌍 NETWORK COMMUNICATION:")
            analysis.append("• Establishes network connections")
            analysis.append("• May download/upload data")
            analysis.append("• Could expose sensitive information")
            analysis.append("• Review destination carefully")
            
        elif main_cmd in ['sudo', 'su']:
            analysis.append("👑 PRIVILEGE ESCALATION:")
            analysis.append("• Attempts to gain elevated privileges")
            analysis.append("• HIGH RISK operation")
            analysis.append("• May require authentication")
            analysis.append("• Review nested command carefully")
            
        else:
            analysis.append("🔍 GENERAL COMMAND:")
            analysis.append(f"• Executing: {main_cmd}")
            analysis.append("• Review command purpose and impact")
            analysis.append("• Verify command syntax and parameters")
        
        # Add general security notes
        analysis.append("\n💡 SECURITY NOTES:")
        if 'localhost' in command or '127.0.0.1' in command:
            analysis.append("• Target: localhost (safe for local testing)")
        if any(x in command for x in ['/', '/etc', '/var', '/usr']):
            analysis.append("• Accesses system directories")
        if '2>/dev/null' in command:
            analysis.append("• Suppresses error output")
        
        return '\n'.join(analysis)

    def _assess_command_risk(self, command):
        """Assess the risk level of a command"""
        cmd_lower = command.lower()
        
        # Critical risk commands
        if any(x in cmd_lower for x in ['rm -rf /', 'dd if=', 'mkfs', 'fdisk', 'format']):
            return "CRITICAL"
        
        # High risk commands
        if any(x in cmd_lower for x in ['rm ', 'chmod 777', 'chmod -R', 'sudo rm', 'su -']):
            return "HIGH"
        
        # Medium risk commands
        if any(x in cmd_lower for x in ['chmod', 'chown', 'systemctl start', 'systemctl stop', 'service']):
            return "MEDIUM"
        
        # Low risk (mostly read-only)
        return "LOW"

    def _execute_with_permission(self, command, analysis_card):
        """Execute command after user approval"""
        # Remove analysis card
        analysis_card.destroy()
        
        # Show execution message
        self.queue.put(("message", "CYART", f"✅ Executing approved command: {command}", "ai"))
        self.queue.put(("execution_start", command))
        
        # Run in background thread
        threading.Thread(target=self._execute_command, args=(command,), daemon=True).start()

    def _deny_command(self, analysis_card):
        """Handle command denial"""
        # Remove analysis card
        analysis_card.destroy()
        
        # Show cancellation message
        self.queue.put(("message", "CYART", "❌ Command execution cancelled by user.", "ai"))

    def _execute_command(self, command):
        try:
            # Execute with proper working directory
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=os.path.expanduser("~")
            )
            
            # Clean up execution animation
            if hasattr(self, '_execution_card') and self._execution_card:
                try:
                    self._execution_card.destroy()
                except:
                    pass
            
            # Format output
            output_lines = []
            if result.stdout.strip():
                output_lines.extend(result.stdout.splitlines())
            if result.stderr.strip():
                output_lines.extend([f"Error: {line}" for line in result.stderr.splitlines()])
            if result.returncode != 0:
                output_lines.append(f"Command exited with code: {result.returncode}")
            
            if output_lines:
                # Limit output length
                output_text = "\n".join(output_lines[:100])
                if len(output_lines) > 100:
                    output_text += f"\n... ({len(output_lines) - 100} more lines)"
                self.queue.put(("output", output_text))
                
                # Analyze output with AI and provide conversational response
                threading.Thread(target=self._analyze_command_output, args=(command, output_text), daemon=True).start()
            else:
                self.queue.put(("output", "Command executed successfully (no output)"))
                
        except subprocess.TimeoutExpired:
            # Clean up execution animation
            if hasattr(self, '_execution_card') and self._execution_card:
                try:
                    self._execution_card.destroy()
                except:
                    pass
            self.queue.put(("output", "Error: Command timed out after 30 seconds"))
        except Exception as e:
            # Clean up execution animation
            if hasattr(self, '_execution_card') and self._execution_card:
                try:
                    self._execution_card.destroy()
                except:
                    pass
            self.queue.put(("output", f"Error executing command: {str(e)}"))
