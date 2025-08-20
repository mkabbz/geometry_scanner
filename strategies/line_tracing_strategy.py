"""
Line Tracing Strategy
Implements line-based vectorization using Hough Line Transform

This strategy is optimized for:
- Technical drawings and schematics
- Line-based artwork
- Drawings with clear geometric features
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional
import math
from pathlib import Path

from .base_strategy import BaseStrategy

class LineTracingStrategy(BaseStrategy):
    """
    Line tracing vectorization strategy
    
    This strategy detects line segments using Hough Line Transform
    and converts them to SVG paths, making it ideal for technical
    drawings and line-based artwork.
    """
    
    name = "line_tracing"
    
    def __init__(self, config_path: Optional[str] = None):
        super().__init__(config_path)
        print(f"LineTracingStrategy initialized with config: {self.config}")
    
    def _get_default_config(self) -> Dict:
        """Get default configuration for line tracing"""
        return {
            'line_detection': {
                'rho': 1,  # Distance resolution in pixels
                'theta': np.pi / 180,  # Angle resolution in radians
                'threshold': 50,  # Minimum votes for line detection
                'min_line_length': 30,  # Minimum line length
                'max_line_gap': 10  # Maximum gap between line segments
            },
            'line_processing': {
                'merge_threshold': 5.0,  # Degrees threshold for merging similar lines
                'extend_lines': True,  # Extend lines to intersections
                'smooth_paths': True  # Smooth the final paths
            },
            'svg_output': {
                'stroke_width': 1.0,
                'stroke_color': '#000000',
                'fill_color': 'none'
            }
        }
    
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for line detection
        
        The input image should already be a clean binary image from the pipeline.
        This method just ensures it's in the right format for line detection.
        
        Args:
            image: Input binary image (already preprocessed by pipeline)
            
        Returns:
            numpy.ndarray: Image ready for line detection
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
        
        print(f"Line detection input: {image.shape}, range: {image.min()}-{image.max()}")
        
        return image
    
    def vectorize(self, image: np.ndarray) -> str:
        """
        Convert binary image to SVG using line tracing
        
        Args:
            image: Input binary image
            
        Returns:
            str: SVG content
        """
        print("Starting line tracing vectorization...")
        
        # Preprocess image
        processed_image = self.preprocess(image)
        
        # Detect lines using Hough Line Transform
        lines = self._detect_lines(processed_image)
        print(f"Detected {len(lines)} line segments")
        
        # Process and merge lines
        processed_lines = self._process_lines(lines)
        print(f"Processed to {len(processed_lines)} lines")
        
        # Generate SVG
        svg_content = self._generate_svg(processed_lines, image.shape)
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
        # For now, just return the SVG as-is
        # Could add optimization, compression, etc. here
        return svg_content
    
    def _detect_lines(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect lines using Hough Line Transform
        
        Args:
            image: Input binary image
            
        Returns:
            List of line segments as (x1, y1, x2, y2) tuples
        """
        config = self.config['line_detection']
        
        # Debug: Print configuration
        print(f"Line detection config: {config}")
        
        # Detect lines
        lines = cv2.HoughLinesP(
            image,
            rho=config.get('rho', 1),
            theta=config.get('theta', np.pi / 180),
            threshold=config.get('threshold', 50),
            minLineLength=config.get('min_line_length', 30),
            maxLineGap=config.get('max_line_gap', 10)
        )
        
        if lines is None:
            return []
        
        # Convert to list of tuples
        return [(line[0][0], line[0][1], line[0][2], line[0][3]) for line in lines]
    
    def _process_lines(self, lines: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
        """
        Process and merge detected lines
        
        Args:
            lines: List of detected line segments
            
        Returns:
            List of processed line segments
        """
        if not lines:
            return []
        
        # Get line_processing config with defaults
        line_processing_config = self.config.get('line_processing', {
            'merge_threshold': 5.0,
            'extend_lines': True,
            'smooth_paths': True
        })
        
        print(f"Line processing config: {line_processing_config}")
        
        # Merge similar lines
        if line_processing_config.get('merge_threshold', 5.0) > 0:
            lines = self._merge_similar_lines(lines, line_processing_config.get('merge_threshold', 5.0))
        
        return lines
    
    def _merge_similar_lines(self, lines: List[Tuple[int, int, int, int]], 
                           angle_threshold: float) -> List[Tuple[int, int, int, int]]:
        """
        Merge lines with similar angles and positions
        
        Args:
            lines: List of line segments
            angle_threshold: Maximum angle difference for merging (degrees)
            
        Returns:
            List of merged line segments
        """
        if len(lines) <= 1:
            return lines
        
        # Calculate angles for each line
        line_data = []
        for x1, y1, x2, y2 in lines:
            angle = math.atan2(y2 - y1, x2 - x1) * 180 / math.pi
            length = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            line_data.append((x1, y1, x2, y2, angle, length))
        
        # Sort by angle for easier merging
        line_data.sort(key=lambda x: x[4])
        
        merged_lines = []
        i = 0
        while i < len(line_data):
            current_group = [line_data[i]]
            current_angle = line_data[i][4]
            
            # Find lines with similar angles
            j = i + 1
            while j < len(line_data):
                angle_diff = abs(line_data[j][4] - current_angle)
                if angle_diff <= angle_threshold:
                    current_group.append(line_data[j])
                    j += 1
                else:
                    break
            
            # Merge lines in current group
            if len(current_group) > 1:
                merged_line = self._merge_line_group(current_group)
                merged_lines.append(merged_line)
            else:
                merged_lines.append((current_group[0][0], current_group[0][1], 
                                   current_group[0][2], current_group[0][3]))
            
            i = j
        
        return merged_lines
    
    def _merge_line_group(self, line_group: List[Tuple]) -> Tuple[int, int, int, int]:
        """
        Merge a group of similar lines into a single line
        
        Args:
            line_group: List of line data tuples
            
        Returns:
            Merged line as (x1, y1, x2, y2)
        """
        # For now, return the longest line in the group
        # Could implement more sophisticated merging later
        longest_line = max(line_group, key=lambda x: x[5])
        return (longest_line[0], longest_line[1], longest_line[2], longest_line[3])
    
    def _generate_svg(self, lines: List[Tuple[int, int, int, int]], 
                     image_shape: Tuple[int, int]) -> str:
        """
        Generate SVG content from line segments
        
        Args:
            lines: List of line segments
            image_shape: Original image dimensions (height, width)
            
        Returns:
            str: SVG content
        """
        height, width = image_shape
        config = self.config['svg_output']
        
        # SVG header
        svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">
  <g stroke="{config['stroke_color']}" stroke-width="{config['stroke_width']}" fill="{config['fill_color']}">
'''
        
        # Add line paths
        for x1, y1, x2, y2 in lines:
            svg_content += f'    <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" />\n'
        
        # SVG footer
        svg_content += '''  </g>
</svg>'''
        
        return svg_content
    
    def get_description(self) -> str:
        """Get strategy description"""
        return "Line tracing using Hough Line Transform - ideal for technical drawings and schematics"
