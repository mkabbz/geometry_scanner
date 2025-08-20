"""
Contour Strategy Module
Detects and traces contours/shapes

This module implements vectorization by detecting contours in binary images
and converting them to vector paths. It's particularly good for:
- Shapes and closed objects
- Outlines and boundaries
- Complex geometric forms
- Any image with distinct shapes
"""

import cv2
import numpy as np
import math
from typing import List, Tuple, Dict, Optional
from .base_strategy import BaseStrategy


class ContourStrategy(BaseStrategy):
    """
    Contour-based vectorization strategy
    
    This strategy finds contours in binary images and converts them
    to SVG paths, making it ideal for complex curved patterns,
    organic shapes, and detailed artwork.
    """
    
    name = "contour"
    
    def __init__(self, config_path: Optional[str] = None):
        super().__init__(config_path)
        print(f"ContourStrategy initialized with config: {self.config}")
    
    def _get_default_config(self) -> Dict:
        """Get default configuration for contour detection"""
        return {
            'contour_detection': {
                'mode': cv2.RETR_EXTERNAL,  # cv2.RETR_EXTERNAL, cv2.RETR_TREE, cv2.RETR_LIST
                'method': cv2.CHAIN_APPROX_SIMPLE,  # cv2.CHAIN_APPROX_SIMPLE, cv2.CHAIN_APPROX_TC89_KCOS
                'min_area': 50,  # Minimum contour area to keep
                'max_area': 1000000  # Maximum contour area to keep
            },
            'contour_processing': {
                'simplify_epsilon': 1.0,  # Contour simplification factor
                'smooth_factor': 0.5,  # Smoothing factor for paths
                'remove_holes': True,  # Remove internal holes
                'merge_close': True  # Merge close contours
            },
            'svg_output': {
                'stroke_width': 1.0,
                'stroke_color': '#000000',
                'fill_color': 'none',
                'line_cap': 'round',
                'line_join': 'round'
            }
        }
    
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for contour detection
        
        Args:
            image: Input binary image
            
        Returns:
            numpy.ndarray: Image ready for contour detection
        """
        # Ensure image is 2D (grayscale/binary)
        if len(image.shape) == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Ensure binary format (0 and 255 values)
        if image.max() > 1:
            # Already in 0-255 range, no change needed
            pass
        else:
            # Convert from 0-1 to 0-255
            image = (image * 255).astype(np.uint8)
        
        # Contour detection works best with white objects on black background
        # If the image has white lines on black background, invert it
        # (OpenCV findContours expects white objects on black background)
        if np.mean(image) > 127:  # If image is mostly white
            print("Inverting image for contour detection (white lines -> black lines)")
            image = 255 - image
        
        print(f"Contour detection input: {image.shape}, range: {image.min()}-{image.max()}")
        print(f"Contour detection unique values: {np.unique(image)}")
        
        return image
    
    def vectorize(self, image: np.ndarray) -> str:
        """
        Convert binary image to SVG using contour detection
        
        Args:
            image: Input binary image
            
        Returns:
            str: SVG content
        """
        print("Starting contour vectorization...")
        
        # Preprocess image
        processed_image = self.preprocess(image)
        
        # Find contours
        contours = self._find_contours(processed_image)
        print(f"Found {len(contours)} contours")
        
        # Process contours
        processed_contours = self._process_contours(contours)
        print(f"Processed to {len(processed_contours)} contours")
        
        # Generate SVG
        svg_content = self._generate_svg(processed_contours, image.shape)
        print("SVG generation completed")
        
        return svg_content
    
    def postprocess(self, svg_content: str) -> str:
        """
        Post-process SVG content
        
        Args:
            svg_content: Input SVG content
            
        Returns:
            str: Post-processed SVG content
        """
        return svg_content
    
    def _find_contours(self, image: np.ndarray) -> List[np.ndarray]:
        """
        Find contours in binary image
        
        Args:
            image: Input binary image
            
        Returns:
            List of contours
        """
        config = self.config.get('contour_detection', {})
        
        print(f"Contour detection config: {config}")
        print(f"Input image shape: {image.shape}, dtype: {image.dtype}")
        print(f"Input image range: {image.min()}-{image.max()}")
        print(f"Input image unique values: {np.unique(image)}")
        
        # Find contours
        contours, hierarchy = cv2.findContours(
            image,
            mode=config.get('mode', cv2.RETR_EXTERNAL),
            method=config.get('method', cv2.CHAIN_APPROX_SIMPLE)
        )
        
        print(f"Raw contours found: {len(contours)}")
        
        # Filter contours by area
        min_area = config.get('min_area', 50)
        max_area = config.get('max_area', 1000000)
        
        filtered_contours = []
        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)
            print(f"Contour {i}: area={area}, points={len(contour)}")
            if min_area <= area <= max_area:
                filtered_contours.append(contour)
                print(f"  -> KEPT (area {area} within range {min_area}-{max_area})")
            else:
                print(f"  -> REJECTED (area {area} outside range {min_area}-{max_area})")
        
        print(f"Filtered contours: {len(filtered_contours)} (from {len(contours)})")
        return filtered_contours
    
    def _process_contours(self, contours: List[np.ndarray]) -> List[np.ndarray]:
        """
        Process and simplify contours
        
        Args:
            contours: List of contours
            
        Returns:
            List of processed contours
        """
        if not contours:
            return []
        
        config = self.config.get('contour_processing', {})
        print(f"Contour processing config: {config}")
        
        processed_contours = []
        
        for contour in contours:
            # Simplify contour
            epsilon = config.get('simplify_epsilon', 1.0)
            simplified = cv2.approxPolyDP(contour, epsilon, True)
            
            # Only keep contours with enough points
            if len(simplified) >= 3:
                processed_contours.append(simplified)
        
        return processed_contours
    
    def _generate_svg(self, contours: List[np.ndarray], 
                     image_shape: Tuple[int, int]) -> str:
        """
        Generate SVG content from contours
        
        Args:
            contours: List of contours
            image_shape: Original image dimensions (height, width)
            
        Returns:
            str: SVG content
        """
        height, width = image_shape
        config = self.config.get('svg_output', {})
        
        # SVG header
        svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">
  <g stroke="{config.get('stroke_color', '#000000')}" 
      stroke-width="{config.get('stroke_width', 1.0)}" 
      fill="{config.get('fill_color', 'none')}"
      stroke-linecap="{config.get('line_cap', 'round')}"
      stroke-linejoin="{config.get('line_join', 'round')}">
'''
        
        # Add contour paths
        for contour in contours:
            path_data = self._contour_to_path_data(contour)
            svg_content += f'    <path d="{path_data}" />\n'
        
        # SVG footer
        svg_content += '''  </g>
</svg>'''
        
        return svg_content
    
    def _contour_to_path_data(self, contour: np.ndarray) -> str:
        """
        Convert contour to SVG path data
        
        Args:
            contour: Contour points
            
        Returns:
            str: SVG path data
        """
        if len(contour) < 2:
            return ""
        
        path_data = ""
        
        # Start at first point
        x, y = contour[0][0]
        path_data += f"M {x} {y}"
        
        # Add line segments
        for i in range(1, len(contour)):
            x, y = contour[i][0]
            path_data += f" L {x} {y}"
        
        # Close the path
        path_data += " Z"
        
        return path_data
    
    def get_description(self) -> str:
        """Get strategy description"""
        return "Contour detection and path generation - ideal for complex curved patterns and organic shapes"
