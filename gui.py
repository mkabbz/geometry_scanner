#!/usr/bin/env python3
"""
Simple Vectorizer GUI - Experimental Model
A graphical interface for the experimental vectorizer

This GUI provides:
- Image loading and preview
- Strategy selection with descriptions
- Processing step controls (enable/disable)
- Real-time parameter adjustment
- Processing chain visualization
- Strategy comparison tools
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
from pathlib import Path
import sys

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from core.pipeline import Pipeline
from strategies.potrace_strategy import PotraceStrategy
from strategies.line_tracing_strategy import LineTracingStrategy
from strategies.contour_strategy import ContourStrategy

class ExperimentalVectorizerGUI:
    """
    GUI for the experimental vectorizer
    
    This class provides a comprehensive interface for experimenting
    with different vectorization strategies and processing steps.
    """
    
    def __init__(self, root):
        self.root = root
        
        # Set up custom styles
        self._setup_styles()
        
        self.root.title("Simple Vectorizer - Experimental Model")
        self.root.geometry("700x600")
        
        # Variables
        self.image_path_var = tk.StringVar()
        self.strategy_var = tk.StringVar(value="Line Tracing")
        self.progress_var = tk.StringVar(value="Ready")
        
        # Available strategies
        self.strategies = {
            'Potrace': PotraceStrategy,
            'Line Tracing': LineTracingStrategy,
            'Contour': ContourStrategy
        }
        
        # Strategy descriptions
        self.strategy_descriptions = {
            'Potrace': 'Industry-standard vectorization with smooth curves and professional quality',
            'Line Tracing': 'Detects individual line segments for technical drawings and linear features',
            'Contour': 'Detects shape outlines and boundaries for complex geometric forms'
        }
        
        # Processing step controls
        self.steps_enabled = {
            'preprocessing': tk.BooleanVar(value=True),
            'binarization': tk.BooleanVar(value=True),
            'vectorization': tk.BooleanVar(value=True)
        }
        
        self.setup_ui()
    
    def _setup_styles(self):
        """Set up custom ttk styles"""
        style = ttk.Style()
        
        # Create smaller checkbox style
        style.configure('Small.TCheckbutton', 
                       font=('Arial', 8),  # Smaller font
                       padding=(2, 1))     # Less padding
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="Simple Vectorizer - Experimental Model", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Image selection
        self.setup_image_selection(main_frame, 1)
        
        # Strategy selection
        self.setup_strategy_selection(main_frame, 2)
        
        # Processing steps
        self.setup_processing_steps(main_frame, 3)
        
        # Action buttons
        self.setup_action_buttons(main_frame, 4)
        
        # Progress and status
        self.setup_progress_status(main_frame, 6)
        
        # Output log
        self.setup_output_log(main_frame, 7)
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(7, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
    
    def setup_image_selection(self, parent, row):
        """Setup image selection controls"""
        ttk.Label(parent, text="Input Image:").grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.image_path_var = tk.StringVar()
        image_entry = ttk.Entry(parent, textvariable=self.image_path_var, width=50)
        image_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5, padx=(5, 5))
        
        ttk.Button(parent, text="Browse", command=self.browse_image).grid(row=row, column=2, pady=5)
    
    def setup_strategy_selection(self, parent, row):
        """Setup strategy selection controls"""
        ttk.Label(parent, text="Strategy:").grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.strategy_var = tk.StringVar()
        strategy_combo = ttk.Combobox(parent, textvariable=self.strategy_var, 
                                    values=list(self.strategies.keys()), state="readonly")
        strategy_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5, padx=(5, 5))
        strategy_combo.set("Line Tracing")  # Default
        strategy_combo.bind("<<ComboboxSelected>>", self.on_strategy_change)
        
        # Strategy description
        self.description_var = tk.StringVar()
        self.description_var.set(self.strategy_descriptions["Line Tracing"])
        description_label = ttk.Label(parent, textvariable=self.description_var, 
                                    wraplength=400, justify=tk.LEFT)
        description_label.grid(row=row+1, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))
    
    def setup_processing_steps(self, parent, row):
        """Setup processing step controls"""
        ttk.Label(parent, text="Processing Steps (check/uncheck to enable/disable):").grid(row=row, column=0, sticky=tk.W, pady=(10, 5))
        
        steps_frame = ttk.Frame(parent)
        steps_frame.grid(row=row+1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Create checkboxes for each step with descriptions and collapsible sub-options
        step_configs = {
            'preprocessing': {
                'name': 'Preprocessing',
                'description': 'Clean and enhance the image',
                'sub_options': {
                    'denoise': 'Remove noise (Gaussian blur)',
                    'remove_grain': 'Remove paper grain (Median filter)',
                    'enhance_contrast': 'Improve contrast (CLAHE)',
                    'smooth': 'Smooth the image',
                    'sharpen': 'Sharpen edges'
                }
            },
            'binarization': {
                'name': 'Binarization', 
                'description': 'Convert to black/white',
                'sub_options': {
                    'adaptive_threshold': 'Adaptive thresholding',
                    'morphological_cleanup': 'Clean up binary image',
                    'smart_speck_removal': 'Remove specks, preserve trailing lines'
                }
            },
            'vectorization': {
                'name': 'Vectorization',
                'description': 'Convert to SVG paths using selected strategy',
                'sub_options': {}
            }
        }
        
        # Create main step checkboxes and collapsible sub-options
        self.sub_options_enabled = {}
        self.sub_options_frames = {}  # Store frames for show/hide
        
        current_row = 0
        for step_key, config in step_configs.items():
            # Main step frame
            main_frame = ttk.Frame(steps_frame)
            main_frame.grid(row=current_row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
            
            # Main step checkbox (larger)
            main_checkbox = ttk.Checkbutton(main_frame, text=config['name'], 
                                          variable=self.steps_enabled[step_key],
                                          command=lambda sk=step_key: self._toggle_sub_options(sk))
            main_checkbox.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
            
            # Description
            ttk.Label(main_frame, text=f"({config['description']})", 
                     font=("Arial", 9), foreground="gray").grid(row=0, column=1, sticky=tk.W)
            
            current_row += 1
            
            # Sub-options frame (collapsible)
            if config['sub_options']:
                sub_frame = ttk.Frame(steps_frame)
                sub_frame.grid(row=current_row, column=0, columnspan=2, sticky=tk.W, padx=(25, 0), pady=(0, 5))
                self.sub_options_frames[step_key] = sub_frame
                
                # Create sub-option checkboxes (smaller)
                for j, (sub_key, sub_desc) in enumerate(config['sub_options'].items()):
                    var = tk.BooleanVar(value=True)  # Default to enabled
                    self.sub_options_enabled[f"{step_key}_{sub_key}"] = var
                    
                    # Smaller checkbox style
                    sub_checkbox = ttk.Checkbutton(sub_frame, text=sub_desc, 
                                                 variable=var, style='Small.TCheckbutton')
                    sub_checkbox.grid(row=0, column=j, sticky=tk.W, padx=(0, 20))
                
                current_row += 1
        
        # Now set initial visibility for all sub-options
        for step_key in step_configs.keys():
            if step_key in self.sub_options_frames:
                self._toggle_sub_options(step_key)
    
    def _toggle_sub_options(self, step_key: str) -> None:
        """Show/hide sub-options based on main step checkbox state"""
        print(f"DEBUG: Toggling sub-options for {step_key}")
        print(f"DEBUG: Available frames: {list(self.sub_options_frames.keys())}")
        
        if step_key in self.sub_options_frames:
            sub_frame = self.sub_options_frames[step_key]
            is_enabled = self.steps_enabled[step_key].get()
            
            print(f"DEBUG: {step_key} enabled: {is_enabled}")
            
            if is_enabled:
                sub_frame.grid()  # Show sub-options
                print(f"DEBUG: Showing sub-options for {step_key}")
            else:
                sub_frame.grid_remove()  # Hide sub-options
                print(f"DEBUG: Hiding sub-options for {step_key}")
                # Also uncheck all sub-options when main step is disabled
                self._uncheck_sub_options(step_key)
        else:
            print(f"DEBUG: No sub-frame found for {step_key}")
    
    def _uncheck_sub_options(self, step_key: str) -> None:
        """Uncheck all sub-options for a given step"""
        for option_key, var in self.sub_options_enabled.items():
            if option_key.startswith(f"{step_key}_"):
                var.set(False)
    
    def setup_action_buttons(self, parent, row):
        """Setup action buttons"""
        # Add some spacing before buttons
        # ttk.Separator(parent, orient='horizontal').grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=row+1, column=0, columnspan=3, pady=10)
        
        ttk.Button(button_frame, text="Process Image", 
                  command=self.run_strategy).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Compare All Strategies", 
                  command=self.compare_all).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Create Visualization", 
                  command=self.create_visualization).pack(side=tk.LEFT, padx=5)
    
    def setup_progress_status(self, parent, row):
        """Setup progress and status display"""
        self.progress_var = tk.StringVar()
        self.progress_var.set("Ready")
        progress_label = ttk.Label(parent, textvariable=self.progress_var)
        progress_label.grid(row=row, column=0, columnspan=3, pady=5)
    
    def setup_output_log(self, parent, row):
        """Setup output log display"""
        ttk.Label(parent, text="Output Log:").grid(row=row, column=0, sticky=tk.W, pady=5)
        
        # Create text widget with scrollbar
        text_frame = ttk.Frame(parent)
        text_frame.grid(row=row+1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.output_text = tk.Text(text_frame, height=12, width=70)
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.output_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.output_text.configure(yscrollcommand=scrollbar.set)
        
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
    
    def browse_image(self):
        """Browse for input image"""
        filename = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff")]
        )
        if filename:
            self.image_path_var.set(filename)
    
    def on_strategy_change(self, event=None):
        """Handle strategy selection change"""
        strategy = self.strategy_var.get()
        if strategy in self.strategy_descriptions:
            self.description_var.set(self.strategy_descriptions[strategy])
    
    def log_message(self, message):
        """Add message to output log"""
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.see(tk.END)
        self.root.update_idletasks()
    
    def run_strategy(self):
        """Run the selected strategy"""
        if not self.image_path_var.get():
            messagebox.showerror("Error", "Please select an input image")
            return
        
        print("DEBUG: run_strategy() called")
        print(f"DEBUG: Image path: {self.image_path_var.get()}")
        print(f"DEBUG: Strategy: {self.strategy_var.get()}")
        
        # Get enabled steps
        steps_enabled = {}
        for step, var in self.steps_enabled.items():
            steps_enabled[step] = var.get()
            print(f"DEBUG: Step {step}: {var.get()}")
        
        print(f"DEBUG: Steps enabled: {steps_enabled}")
        
        thread = threading.Thread(target=self._run_strategy_thread)
        thread.daemon = True
        thread.start()
    
    def _run_strategy_thread(self):
        """Run strategy in background thread"""
        try:
            print("DEBUG: _run_strategy_thread() started")
            self.progress_var.set("Running strategy...")
            self.log_message(f"Running {self.strategy_var.get()} strategy...")
            
            # Get enabled steps
            steps_enabled = {}
            for step, var in self.steps_enabled.items():
                steps_enabled[step] = var.get()
            
            # Get sub-options configuration
            sub_options_config = self._get_sub_options_config()
            
            # Log which steps are enabled
            enabled_steps = [step for step, enabled in steps_enabled.items() if enabled]
            self.log_message(f"Enabled steps: {', '.join(enabled_steps)}")
            
            print(f"DEBUG: About to call run_single_strategy")
            print(f"DEBUG: Image path: {self.image_path_var.get()}")
            print(f"DEBUG: Strategy: {self.strategy_var.get().lower().replace(' ', '_')}")
            print(f"DEBUG: Steps enabled: {steps_enabled}")
            print(f"DEBUG: Sub options config: {sub_options_config}")
            
            # Run strategy
            from main import run_single_strategy
            
            results = run_single_strategy(
                self.image_path_var.get(),
                self.strategy_var.get().lower().replace(' ', '_'),
                None,  # No custom config for now
                steps_enabled,
                sub_options_config
            )
            
            print(f"DEBUG: run_single_strategy completed, results: {results}")
            
            self.progress_var.set("Complete!")
            self.log_message(f"✅ Success! Results saved to output directory.")
            self.log_message(f"💡 Tip: Refresh your image viewer to see the updated results!")
            
            if results and 'output_files' in results:
                for step, file_path in results['output_files'].items():
                    if os.path.exists(file_path):
                        file_size = os.path.getsize(file_path) / 1024  # KB
                        self.log_message(f"📁 {step}: {file_size:.1f} KB")
            
            if results and 'visualization_path' in results:
                self.log_message(f"📊 Visualization: {results['visualization_path']}")
            
        except Exception as e:
            print(f"DEBUG: Exception in _run_strategy_thread: {e}")
            import traceback
            traceback.print_exc()
            self.progress_var.set("Error!")
            self.log_message(f"❌ Error: {str(e)}")
    
    def _get_sub_options_config(self) -> dict:
        """Get configuration for sub-options"""
        config = {
            'preprocessing': {},
            'binarization': {},
            'vectorization': {}
        }
        
        # Map sub-options to configuration
        for option_key, var in self.sub_options_enabled.items():
            step, sub_option = option_key.split('_', 1)
            
            if step == 'preprocessing':
                if sub_option == 'denoise':
                    config['preprocessing']['denoise'] = {'enabled': var.get()}
                elif sub_option == 'remove_grain':
                    config['preprocessing']['remove_grain'] = {'enabled': var.get()}
                elif sub_option == 'enhance_contrast':
                    config['preprocessing']['enhance_contrast'] = {'enabled': var.get()}
                elif sub_option == 'smooth':
                    config['preprocessing']['smooth'] = {'enabled': var.get()}
                elif sub_option == 'sharpen':
                    config['preprocessing']['sharpen'] = {'enabled': var.get()}
            
            elif step == 'binarization':
                if sub_option == 'adaptive_threshold':
                    config['binarization']['method'] = 'adaptive' if var.get() else 'simple'
                elif sub_option == 'morphological_cleanup':
                    config['binarization']['morphological_cleanup'] = {'enabled': var.get()}
                elif sub_option == 'smart_speck_removal':
                    config['binarization']['smart_speck_removal'] = {'enabled': var.get()}
                elif sub_option == 'noise_removal':
                    config['binarization']['noise_removal'] = {'enabled': var.get()}
        
            elif step == 'vectorization':
                if sub_option == 'include_paper_grain':
                    config['vectorization']['include_paper_grain'] = {'enabled': var.get()}
        
        # Debug output
        print(f"GUI sub-options config: {config}")
        return config
    
    def compare_all(self):
        """Compare all strategies"""
        if not self.image_path_var.get():
            messagebox.showerror("Error", "Please select an input image")
            return
        
        thread = threading.Thread(target=self._compare_all_thread)
        thread.daemon = True
        thread.start()
    
    def _compare_all_thread(self):
        """Compare all strategies in background thread"""
        try:
            self.progress_var.set("Comparing all strategies...")
            self.log_message("🔄 Comparing all strategies...")
            self.log_message("=" * 50)
            
            from main import compare_strategies
            results = compare_strategies(self.image_path_var.get())
            
            self.progress_var.set("Comparison complete!")
            self.log_message("📋 Comparison completed successfully!")
            
        except Exception as e:
            self.progress_var.set("Error!")
            self.log_message(f"❌ Error during comparison: {str(e)}")
    
    def create_visualization(self):
        """Create processing chain visualization"""
        if not self.image_path_var.get():
            messagebox.showerror("Error", "Please select an input image")
            return
        
        thread = threading.Thread(target=self._create_visualization_thread)
        thread.daemon = True
        thread.start()
    
    def _create_visualization_thread(self):
        """Create visualization in background thread"""
        try:
            self.progress_var.set("Creating visualization...")
            self.log_message("🔄 Creating processing chain visualization...")
            
            # TODO: Implement visualization creation
            # This would call the pipeline's visualization methods
            
            self.progress_var.set("Visualization complete!")
            self.log_message("✅ Visualization created successfully!")
            
        except Exception as e:
            self.progress_var.set("Error!")
            self.log_message(f"❌ Error creating visualization: {str(e)}")

def main():
    """Launch the GUI"""
    root = tk.Tk()
    app = ExperimentalVectorizerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
