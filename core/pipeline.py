"""
Main Processing Pipeline
Orchestrates the entire vectorization process with experimental controls

This module provides:
- Main pipeline for processing images through the vectorization chain
- Experimental interface for selectively enabling/disabling processing steps
- Strategy comparison functionality
- Processing chain visualization
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any
from .image_loader import ImageLoader
from .svg_writer import SVGWriter
from processors.preprocessor import Preprocessor
from processors.binarizer import Binarizer
from strategies.base_strategy import BaseStrategy
from utils.visualization import ProcessingChainVisualizer

class Pipeline:
    """
    Main processing pipeline for image vectorization
    
    This class orchestrates the entire vectorization process, allowing
    experimental control over each processing step. It maintains the
    processing chain and provides visualization of intermediate results.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the processing pipeline
        
        Args:
            config: Configuration dictionary for processing steps
        """
        self.config = config or self._get_default_config()
        self.image_loader = ImageLoader()
        self.preprocessor = Preprocessor()
        self.binarizer = Binarizer()
        self.svg_writer = SVGWriter()
        self.visualizer = ProcessingChainVisualizer()
        
        # Store intermediate results for visualization
        self.intermediate_results = {}
        
        # Processing step controls
        self.steps_enabled = {
            'preprocessing': True,
            'binarization': True,
            'vectorization': True
        }
    
    def _get_default_config(self) -> Dict:
        """
        Get default configuration for processing steps
        
        Returns:
            dict: Default configuration
        """
        return {
            'preprocessing': {
                'denoise': {
                    'enabled': True,
                    'method': 'gaussian',
                    'kernel_size': [9, 9]  # Good for moderate grain
                    # For very grainy images, try [11, 11] or [13, 13]
                    # For paper grain specifically, try bilateral method
                },
                'remove_grain': {
                    'enabled': False,
                    'method': 'median',
                    'kernel_size': 5  # Good for paper grain removal
                },
                'enhance_contrast': {
                    'enabled': True,
                    'method': 'geometric_aware',  # Changed from 'clahe' to 'geometric_aware'
                    'clip_limit': 3.0,  # For CLAHE method
                    'tile_grid_size': [8, 8],  # For CLAHE method
                    'edge_threshold': 50.0,  # For geometric_aware method
                    'grain_suppression': 0.3  # For geometric_aware method
                },
                'smooth': {
                    'enabled': False,
                    'method': 'gaussian',
                    'kernel_size': [3, 3]
                },
                'sharpen': {
                    'enabled': False,
                    'method': 'unsharp_mask',
                    'kernel_size': [3, 3],
                    'strength': 1.0
                }
            },
            'binarization': {
                'thresholding': {
                    'method': 'adaptive',
                    'threshold_value': 128,
                    'max_value': 255,
                    'block_size': 11,
                    'constant': 2
                },
                'morphological_cleanup': {
                    'enabled': True,
                    'operation': 'close',
                    'kernel_size': [3, 3],
                    'iterations': 1
                },
                'noise_removal': {
                    'enabled': True,
                    'min_area': 10
                },
                'smart_speck_removal': {
                    'enabled': True,
                    'min_area': 5,
                    'aspect_ratio_threshold': 3.0
                }
            },
            'vectorization': {
                'strategy': 'line_tracing'
            }
        }
    
    def _update_config_with_sub_options(self, sub_options_config: dict) -> None:
        """
        Update pipeline configuration with sub-options from GUI
        
        Args:
            sub_options_config: Configuration for sub-options within each step
        """
        # Update preprocessing config
        if 'preprocessing' in sub_options_config:
            for option, value in sub_options_config['preprocessing'].items():
                if option in self.config['preprocessing']:
                    self.config['preprocessing'][option].update(value)
        
        # Update binarization config
        if 'binarization' in sub_options_config:
            for option, value in sub_options_config['binarization'].items():
                if option == 'method':
                    self.config['binarization']['thresholding']['method'] = value
                elif option in self.config['binarization']:
                    if isinstance(value, dict):
                        self.config['binarization'][option].update(value)
                    else:
                        self.config['binarization'][option] = value
    
    def set_step_enabled(self, step: str, enabled: bool) -> None:
        """
        Enable or disable a processing step
        
        Args:
            step: Step name ('preprocessing', 'binarization', 'vectorization')
            enabled: Whether to enable the step
        """
        if step in self.steps_enabled:
            self.steps_enabled[step] = enabled
    
    def process_image(self, image_path: str, strategy: Optional[BaseStrategy] = None) -> Dict[str, Any]:
        """
        Process an image through the vectorization pipeline
        
        This method:
        1. Loads the original image
        2. Applies enabled preprocessing steps
        3. Applies enabled binarization steps
        4. Runs the selected vectorization strategy (if enabled)
        5. Generates final SVG output
        6. Creates processing chain visualization
        
        Args:
            image_path: Path to the input image
            strategy: Vectorization strategy to use (optional if vectorization disabled)
            
        Returns:
            dict: Results including output paths and processing info
        """
        # Clear previous results
        self.intermediate_results = {}
        
        # Load original image
        print(f"Loading image: {image_path}")
        original_image = self.image_loader.load_image(image_path)
        self.intermediate_results['original'] = original_image
        
        # Get image info
        image_info = self.image_loader.get_image_info(original_image)
        print(f"Image loaded: {image_info['dimensions']} pixels, {image_info['size_mb']:.2f} MB")
        
        # Apply preprocessing if enabled
        if self.steps_enabled['preprocessing']:
            print("Applying preprocessing...")
            print(f"Preprocessing config: {self.config['preprocessing']}")
            
            # Debug: Show which sub-options are enabled
            enabled_options = []
            for option, config in self.config['preprocessing'].items():
                if config.get('enabled', False):
                    enabled_options.append(option)
            print(f"Enabled preprocessing options: {enabled_options}")
            
            preprocessed_image = self.preprocessor.process(original_image, self.config['preprocessing'])
            self.intermediate_results['preprocessed'] = preprocessed_image
            print("Preprocessing completed")
        else:
            print("Preprocessing disabled")
            preprocessed_image = original_image
        
        # Apply binarization if enabled
        if self.steps_enabled['binarization']:
            print("Applying binarization...")
            print(f"Binarization input: {'preprocessed image' if 'preprocessed' in self.intermediate_results else 'original image'}")
            print(f"Binarization config: {self.config['binarization']}")
            
            # Debug: Show which sub-options are enabled
            enabled_binarization_options = []
            for option, config in self.config['binarization'].items():
                if isinstance(config, dict) and config.get('enabled', False):
                    enabled_binarization_options.append(option)
            print(f"Enabled binarization options: {enabled_binarization_options}")
            
            binary_image = self.binarizer.binarize(preprocessed_image)
            self.intermediate_results['binary'] = binary_image
            print("Binarization completed")
        else:
            print("Binarization disabled")
            binary_image = preprocessed_image
        
        # Apply vectorization if enabled
        if self.steps_enabled['vectorization'] and strategy:
            print("Applying vectorization...")
            # TODO: Implement actual vectorization
            self.intermediate_results['vectorized'] = binary_image
            print("Vectorization completed (placeholder)")
        else:
            print("Vectorization disabled or no strategy provided")
            # Don't save vectorized result if step is disabled
            if 'vectorized' in self.intermediate_results:
                del self.intermediate_results['vectorized']
        
        # Apply Contour Strategy (hard-coded for now)
        if self.steps_enabled['vectorization']:
            print("Applying Contour Strategy...")
            from strategies.contour_strategy import ContourStrategy
            
            contour_strategy = ContourStrategy()
            svg_content = contour_strategy.vectorize(binary_image)
            
            base_name = Path(image_path).stem
            output_dir = Path("output")
            svg_path = output_dir / f"{base_name}_vectorized.svg"
            
            with open(svg_path, 'w') as f:
                f.write(svg_content)
            
            print(f"✓ SVG saved: {svg_path}")
            
            # Create a preview image from the SVG for visualization
            # For now, use the binary image as preview, but mark it as vectorized
            preview_image = binary_image.copy()
            # Add a small indicator that this is vectorized (optional)
            cv2.putText(preview_image, "VECTORIZED", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (128, 128, 128), 2)
            self.intermediate_results['vectorized'] = preview_image
        
        # Generate output files
        output_files = self._save_intermediate_results(image_path)
        
        # Create visualization
        visualization_path = self._create_visualization(image_path)
        
        return {
            'intermediate_results': self.intermediate_results,
            'output_files': output_files,
            'visualization_path': visualization_path,
            'image_info': image_info
        }
    
    def _save_intermediate_results(self, image_path: str) -> Dict[str, str]:
        """
        Save intermediate results to files
        
        Args:
            image_path: Path to original image
            
        Returns:
            dict: Mapping of step names to saved file paths
        """
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        
        base_name = Path(image_path).stem
        output_files = {}
        
        for step_name, image in self.intermediate_results.items():
            if step_name == 'original':
                continue  # Don't save original, it already exists
            
            output_filename = f"{base_name}_{step_name}.jpg"
            output_path = output_dir / output_filename
            
            # Check if file already exists (for overwrite notification)
            if output_path.exists():
                print(f"Overwriting existing {step_name} file: {output_path}")
            else:
                print(f"Creating new {step_name} file: {output_path}")
            
            # Save image (this will overwrite if file exists)
            cv2.imwrite(str(output_path), image)
            output_files[step_name] = str(output_path)
            print(f"✓ Saved {step_name} result: {output_path}")
        
        return output_files
    
    def _create_visualization(self, image_path: str) -> str:
        """
        Create processing chain visualization
        
        Args:
            image_path: Path to original image
            
        Returns:
            str: Path to the generated visualization file
        """
        base_name = Path(image_path).stem
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        
        visualization_path = output_dir / f"{base_name}_processing_chain.html"
        
        # Check if visualization already exists
        if visualization_path.exists():
            print(f"Updating existing visualization: {visualization_path}")
        else:
            print(f"Creating new visualization: {visualization_path}")
        
        # Create simple HTML visualization
        html_content = self._generate_html_visualization(image_path)
        
        with open(visualization_path, 'w') as f:
            f.write(html_content)
        
        print(f"✓ Visualization ready: {visualization_path}")
        return str(visualization_path)
    
    def _generate_html_visualization(self, image_path: str) -> str:
        """
        Generate HTML visualization of processing chain
        
        Args:
            image_path: Path to original image
            
        Returns:
            str: HTML content
        """
        base_name = Path(image_path).stem
        output_dir = Path("output")
        
        # Get image info
        image_info = self.image_loader.get_image_info(self.intermediate_results['original'])
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Processing Chain - {base_name}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }}
        .comparison {{
            display: flex;
            gap: 20px;
            margin-bottom: 30px;
        }}
        .image-panel {{
            flex: 1;
            text-align: center;
            padding: 15px;
            border: 1px solid #ddd;
            border-radius: 5px;
            background-color: #fafafa;
        }}
        .image-panel h3 {{
            margin-top: 0;
            color: #555;
        }}
        .image-panel img {{
            max-width: 100%;
            max-height: 400px;
            border: 1px solid #ccc;
            border-radius: 3px;
        }}
        .info {{
            margin-top: 10px;
            font-size: 12px;
            color: #666;
        }}
        .steps-info {{
            background-color: #e8f4f8;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }}
        .steps-info h3 {{
            margin-top: 0;
            color: #2c5aa0;
        }}
        .steps-list {{
            list-style: none;
            padding: 0;
        }}
        .steps-list li {{
            padding: 5px 0;
            border-bottom: 1px solid #d0e0e8;
        }}
        .steps-list li:last-child {{
            border-bottom: none;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Processing Chain Results - {base_name}</h1>
        
        <div class="steps-info">
            <h3>Processing Steps Applied:</h3>
            <ul class="steps-list">
"""
        
        # Add enabled steps
        for step, enabled in self.steps_enabled.items():
            status = "✅ Enabled" if enabled else "❌ Disabled"
            html += f"                <li><strong>{step.title()}:</strong> {status}</li>\n"
        
        html += f"""
            </ul>
        </div>
        
        <div class="comparison">
"""
        
        # Add processed images
        for step_name, image in self.intermediate_results.items():
            if step_name == 'original':
                # For original, use the saved copy in output directory
                output_filename = f"{base_name}_original.jpg"
                output_path = output_dir / output_filename
                
                # Save original to output directory for HTML reference
                if not output_path.exists():
                    cv2.imwrite(str(output_path), image)
                
                html += f"""
            <div class="image-panel">
                <h3>Original Image</h3>
                <img src="{output_filename}" alt="Original Image">
                <div class="info">
                    <strong>Dimensions:</strong> {image_info['dimensions'][1]} × {image_info['dimensions'][0]} pixels<br>
                    <strong>Size:</strong> {image_info['size_mb']:.2f} MB<br>
                    <strong>Channels:</strong> {image_info['channels']}
                </div>
            </div>
"""
            else:
                # For processed steps, use the saved output files
                output_filename = f"{base_name}_{step_name}.jpg"
                output_path = output_dir / output_filename
                
                if output_path.exists():
                    step_info = self._get_step_info(step_name)
                    html += f"""
            <div class="image-panel">
                <h3>{step_info['title']}</h3>
                <img src="{output_filename}" alt="{step_info['title']}">
                <div class="info">
                    <strong>Processing:</strong> {step_info['description']}<br>
                    <strong>File:</strong> {output_filename}
                </div>
            </div>
"""
        
        html += """
        </div>
    </div>
</body>
</html>
"""
        
        return html
    
    def _get_step_info(self, step_name: str) -> Dict[str, str]:
        """
        Get information about a processing step
        
        Args:
            step_name: Name of the processing step
            
        Returns:
            dict: Step information
        """
        step_info = {
            'preprocessed': {
                'title': 'Preprocessed Image',
                'description': 'Denoised, contrast enhanced, smoothed'
            },
            'binary': {
                'title': 'Binary Image',
                'description': 'Converted to black/white, morphological cleanup'
            },
            'vectorized': {
                'title': 'Vectorized Result',
                'description': 'Converted to vector paths'
            }
        }
        
        return step_info.get(step_name, {
            'title': f'{step_name.title()} Result',
            'description': 'Processing step result'
        })
    
    def compare_strategies(self, image_path: str, strategies: List[BaseStrategy]) -> Dict[str, Any]:
        """
        Compare multiple vectorization strategies on the same image
        
        Runs each strategy through the same preprocessing and binarization
        steps, then compares the results.
        
        Args:
            image_path: Path to the input image
            strategies: List of strategies to compare
            
        Returns:
            dict: Comparison results for each strategy
        """
        # TODO: Implement strategy comparison
        # 1. Load and preprocess image once
        # 2. For each strategy:
        #    - Run vectorization
        #    - Generate SVG
        #    - Store results
        # 3. Create comparison visualization
        # 4. Return comparison results
        pass
    
    def create_processing_chain_visualization(self, output_path: str) -> str:
        """
        Create a visualization of the processing chain
        
        Generates an HTML report showing all intermediate steps
        side-by-side for educational purposes.
        
        Args:
            output_path: Path to save the visualization
            
        Returns:
            str: Path to the generated visualization file
        """
        # TODO: Implement visualization creation
        # 1. Check which steps have results
        # 2. Create HTML template
        # 3. Add images for each step
        # 4. Add processing information
        # 5. Save HTML file
        # 6. Return file path
        pass
    
    def get_processing_info(self) -> Dict[str, Any]:
        """
        Get information about the processing steps and results
        
        Returns:
            dict: Processing information including:
                - Steps enabled/disabled
                - Intermediate result paths
                - Processing times
                - File sizes
        """
        # TODO: Implement processing info collection
        # 1. Collect step status
        # 2. Get file paths and sizes
        # 3. Calculate processing times
        # 4. Return info dictionary
        pass
    
    def save_intermediate_results(self, output_dir: str) -> Dict[str, str]:
        """
        Save all intermediate results to files
        
        Args:
            output_dir: Directory to save results
            
        Returns:
            dict: Mapping of step names to saved file paths
        """
        # TODO: Implement intermediate result saving
        # 1. Create output directory
        # 2. For each intermediate result:
        #    - Save image/SVG to file
        #    - Store file path
        # 3. Return file path mapping
        pass
