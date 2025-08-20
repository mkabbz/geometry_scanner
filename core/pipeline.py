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
from typing import Dict, List, Optional, Any, Tuple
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
            
            # Create a preview image showing the detected contours
            print("Creating contour preview image...")
            preview_image = self._create_contour_preview(binary_image, contour_strategy)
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
    
    def _svg_to_image(self, svg_content: str, image_shape: Tuple[int, int]) -> np.ndarray:
        """
        Convert SVG content to an image for preview
        
        Args:
            svg_content: SVG content as string
            image_shape: Target image shape (height, width)
            
        Returns:
            numpy.ndarray: Image representation of SVG
        """
        print("Converting SVG to image for preview...")
        
        # Try multiple methods for SVG to image conversion
        methods = [
            self._try_cairosvg_conversion,
            self._try_pil_conversion,
            self._try_opencv_conversion
        ]
        
        for method in methods:
            try:
                result = method(svg_content, image_shape)
                if result is not None:
                    return result
            except Exception as e:
                print(f"Method {method.__name__} failed: {e}")
                continue
        
        # If all methods fail, use fallback
        print("All SVG conversion methods failed, using fallback...")
        return self._create_simple_preview(image_shape)
    
    def _try_cairosvg_conversion(self, svg_content: str, image_shape: Tuple[int, int]) -> Optional[np.ndarray]:
        """Try cairosvg for SVG to image conversion"""
        try:
            import cairosvg
            from io import BytesIO
            from PIL import Image
            
            print("Using cairosvg for SVG conversion...")
            
            # Convert SVG to PNG using cairosvg
            png_data = cairosvg.svg2png(bytestring=svg_content.encode('utf-8'))
            
            # Convert PNG data to PIL Image
            pil_image = Image.open(BytesIO(png_data))
            
            # Convert to numpy array
            image_array = np.array(pil_image)
            
            # Convert RGBA to grayscale if needed
            if len(image_array.shape) == 3 and image_array.shape[2] == 4:
                # RGBA to grayscale
                image_array = cv2.cvtColor(image_array, cv2.COLOR_RGBA2GRAY)
            elif len(image_array.shape) == 3 and image_array.shape[2] == 3:
                # RGB to grayscale
                image_array = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
            
            print(f"✓ SVG converted to image with cairosvg: {image_array.shape}")
            return image_array
            
        except ImportError:
            print("cairosvg not available")
            return None
        except Exception as e:
            print(f"cairosvg conversion failed: {e}")
            return None
    
    def _try_pil_conversion(self, svg_content: str, image_shape: Tuple[int, int]) -> Optional[np.ndarray]:
        """Try PIL for SVG to image conversion"""
        try:
            from PIL import Image, ImageDraw
            import xml.etree.ElementTree as ET
            
            print("Using PIL for SVG conversion...")
            
            # Parse SVG to extract basic shapes (simplified)
            height, width = image_shape
            
            # Create a white background image
            pil_image = Image.new('L', (width, height), 255)
            draw = ImageDraw.Draw(pil_image)
            
            # Try to extract and draw basic paths from SVG
            # This is a simplified approach - just draw some basic shapes
            try:
                root = ET.fromstring(svg_content)
                for path in root.findall('.//path'):
                    # Extract path data and draw it
                    # This is a very basic implementation
                    pass
            except:
                pass
            
            # Convert to numpy array
            image_array = np.array(pil_image)
            
            print(f"✓ SVG converted to image with PIL: {image_array.shape}")
            return image_array
            
        except Exception as e:
            print(f"PIL conversion failed: {e}")
            return None
    
    def _try_opencv_conversion(self, svg_content: str, image_shape: Tuple[int, int]) -> Optional[np.ndarray]:
        """Try OpenCV for SVG to image conversion"""
        try:
            print("Using OpenCV for SVG conversion...")
            
            # Create a white background
            height, width = image_shape
            image_array = np.ones((height, width), dtype=np.uint8) * 255
            
            # Try to extract basic shapes from SVG and draw them
            # This is a very basic implementation
            import re
            
            # Look for path data in SVG
            path_matches = re.findall(r'd="([^"]*)"', svg_content)
            
            if path_matches:
                print(f"Found {len(path_matches)} paths in SVG")
                # For now, just indicate that paths were found
                cv2.putText(image_array, f"Found {len(path_matches)} paths", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
            
            print(f"✓ SVG converted to image with OpenCV: {image_array.shape}")
            return image_array
            
        except Exception as e:
            print(f"OpenCV conversion failed: {e}")
            return None
    
    def _create_simple_preview(self, image_shape: Tuple[int, int]) -> np.ndarray:
        """
        Create a simple preview image without SVG conversion
        
        Args:
            image_shape: Target image shape (height, width)
            
        Returns:
            numpy.ndarray: Simple preview image
        """
        print("Creating simple preview image...")
        height, width = image_shape
        
        # Create a white background
        preview_image = np.ones((height, width), dtype=np.uint8) * 255
        
        # Add a simple text indicator
        cv2.putText(preview_image, "SVG VECTORIZED", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        cv2.putText(preview_image, "View .svg file for actual result", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (128, 128, 128), 1)
        cv2.putText(preview_image, "Check output folder for SVG file", (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (128, 128, 128), 1)
        
        print("✓ Simple preview created")
        return preview_image
    
    def _create_contour_preview(self, binary_image: np.ndarray, contour_strategy) -> np.ndarray:
        """
        Create a preview image showing the detected contours
        
        Args:
            binary_image: Original binary image
            contour_strategy: The contour strategy instance
            
        Returns:
            numpy.ndarray: Preview image with contours drawn
        """
        print("Creating contour preview...")
        
        # Create a copy of the binary image for preview
        preview_image = binary_image.copy()
        
        # Convert to color for drawing contours
        if len(preview_image.shape) == 2:
            preview_image = cv2.cvtColor(preview_image, cv2.COLOR_GRAY2BGR)
        
        # Get the detected contours from the strategy
        try:
            # Find contours directly for preview
            contours, _ = cv2.findContours(
                binary_image,
                mode=cv2.RETR_EXTERNAL,
                method=cv2.CHAIN_APPROX_SIMPLE
            )
            
            # Filter contours by area (same as strategy)
            config = contour_strategy.config.get('contour_detection', {})
            min_area = config.get('min_area', 20)
            max_area = config.get('max_area', 500000)
            
            filtered_contours = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if min_area <= area <= max_area:
                    filtered_contours.append(contour)
            
            print(f"Drawing {len(filtered_contours)} contours in preview...")
            
            # Draw contours in red
            cv2.drawContours(preview_image, filtered_contours, -1, (0, 0, 255), 2)
            
            # Add text overlay
            cv2.putText(preview_image, f"Vectorized: {len(filtered_contours)} contours", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(preview_image, "Red lines = detected contours", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            # Convert back to grayscale for consistency
            preview_image = cv2.cvtColor(preview_image, cv2.COLOR_BGR2GRAY)
            
            print("✓ Contour preview created")
            return preview_image
            
        except Exception as e:
            print(f"Error creating contour preview: {e}")
            return self._create_simple_preview(binary_image.shape)
    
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
