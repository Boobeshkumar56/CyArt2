#!/usr/bin/env python3
"""
CYART AI Terminal - Complete Working Version
Perfect AI Agent with No Dependencies Issues
"""

import sys
import os
import traceback

def check_and_install_basic_requirements():
    """Check for basic Python requirements"""
    try:
        import tkinter
        print("✅ Tkinter available")
    except ImportError:
        print("❌ Tkinter not available")
        print("Install with: sudo apt-get install python3-tk")
        return False
    
    try:
        import sqlite3
        print("✅ SQLite3 available")
    except ImportError:
        print("❌ SQLite3 not available")
        return False
    
    return True

def setup_environment():
    """Setup the application environment"""
    # Add current directory to path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    # Set environment variables for better error handling
    os.environ['PYTHONPATH'] = current_dir
    
    print("🚀 CYART AI Terminal - Starting...")
    print("=" * 50)

def main():
    """Main entry point with comprehensive error handling"""
    try:
        # Setup environment
        setup_environment()
        
        # Check basic requirements
        if not check_and_install_basic_requirements():
            print("\n❌ Basic requirements not met. Please install missing packages.")
            return 1
        
        # Import core modules
        print("📦 Loading core modules...")
        
        try:
            from theme import NEON_BG
            print("✅ Theme module loaded")
        except Exception as e:
            print(f"❌ Theme module error: {e}")
            return 1
        
        try:
            from config import generate_response, is_api_available
            print("✅ Config module loaded")
            if is_api_available():
                print("🔗 Gemini API available")
            else:
                print("⚠️  Gemini API not configured, using mock responses")
        except Exception as e:
            print(f"❌ Config module error: {e}")
            return 1
        
        try:
            from rag_system import RAGChatHistory, ADVANCED_RAG
            print(f"✅ RAG system loaded ({'Advanced' if ADVANCED_RAG else 'Simple'} mode)")
        except Exception as e:
            print(f"❌ RAG system error: {e}")
            return 1
        
        try:
            from security_manager import SecurityManager
            print("✅ Security manager loaded")
        except Exception as e:
            print(f"❌ Security manager error: {e}")
            return 1
        
        try:
            from todo_manager import TodoManager
            print("✅ Todo manager loaded")
        except Exception as e:
            print(f"❌ Todo manager error: {e}")
            return 1
        
        try:
            from gui_terminal import GuiTerminal
            print("✅ GUI terminal loaded")
        except Exception as e:
            print(f"❌ GUI terminal error: {e}")
            traceback.print_exc()
            return 1
        
        # Create main window
        print("🖥️  Creating main window...")
        import tkinter as tk
        
        root = tk.Tk()
        
        # Enhanced window styling with modern aesthetics
        root.geometry("1200x900")
        root.minsize(1000, 700)
        root.title("CYART AI Terminal - Professional Security Agent")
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
        print("🚀 Starting CYART AI Terminal...")
        print("=" * 50)
        
        app = GuiTerminal(root)
        
        # Smooth startup animation
        root.attributes('-alpha', 0)
        
        def fade_in_window(alpha):
            if alpha < 0.98:
                alpha += 0.05
                root.attributes('-alpha', alpha)
                root.after(30, lambda: fade_in_window(alpha))
            else:
                root.attributes('-alpha', 0.98)
        
        root.after(100, lambda: fade_in_window(0))
        
        # Start the GUI
        root.mainloop()
        
        return 0
        
    except KeyboardInterrupt:
        print("\n👋 CYART shutdown by user")
        return 0
    except Exception as e:
        print(f"\n💥 Fatal error: {e}")
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
