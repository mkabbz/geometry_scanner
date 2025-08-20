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
                'merge_close': True,  # Merge close contours
                'path_smoothing_iterations': 2, # Number of smoothing iterations
                'gaussian_smooth_kernel': 1.5, # Gaussian kernel for smoothing
                'straighten_lines': True, # Straighten lines for ruler-like precision
                'straight_line_threshold': 0.95, # Threshold for straight line detection
                'perfect_circles': True, # Perfect circles for compass-like precision
                'circle_detection_threshold': 0.85, # Threshold for circle detection
                'angle_snap': True, # Snap angles for geometric precision
                'angle_snap_threshold': 5 # Threshold for angle snapping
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
        
        print(f"Pre-inversion: mean={np.mean(image):.1f}, unique values: {np.unique(image)}")
        
        # For contour detection, we want white objects on black background
        # If the image has black lines on white background, invert it
        # Check if we have mostly white pixels (background) with some black pixels (lines)
        white_pixels = np.sum(image > 127)
        total_pixels = image.size
        white_ratio = white_pixels / total_pixels
        
        print(f"White pixel ratio: {white_ratio:.3f} ({white_pixels}/{total_pixels})")
        
        if white_ratio > 0.7:  # If more than 70% is white (likely black lines on white background)
            print("Inverting image for contour detection (black lines -> white lines)")
            image = 255 - image
        else:
            print("Keeping image as-is for contour detection")
        
        # Enhance faint lines using morphological operations
        image = self._enhance_faint_lines(image)
        
        print(f"Contour detection input: {image.shape}, range: {image.min()}-{image.max()}")
        print(f"Contour detection unique values: {np.unique(image)}")
        
        return image
    
    def _enhance_faint_lines(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance faint lines to make them more detectable
        
        Args:
            image: Binary image with white lines on black background
            
        Returns:
            Enhanced image
        """
        # Create a copy to work with
        enhanced = image.copy()
        
        # Use morphological closing to connect broken lines
        # This helps with faint lines that might be fragmented
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        enhanced = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel)
        
        # Use slight dilation to make thin lines more prominent
        # This helps detect very faint lines without making them too thick
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        enhanced = cv2.dilate(enhanced, kernel, iterations=1)
        
        # Additional step: use opening to remove tiny noise while preserving lines
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        enhanced = cv2.morphologyEx(enhanced, cv2.MORPH_OPEN, kernel)
        
        # Final closing to ensure line continuity
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        enhanced = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel)
        
        print(f"Enhanced faint lines: original mean={np.mean(image):.1f}, enhanced mean={np.mean(enhanced):.1f}")
        
        return enhanced
    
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
            mode=config.get('mode', cv2.RETR_LIST),
            method=config.get('method', cv2.CHAIN_APPROX_SIMPLE)
        )
        
        print(f"Raw contours found: {len(contours)}")
        
        # Filter contours by area with special handling for very small contours
        min_area = config.get('min_area', 3)
        max_area = config.get('max_area', 500000)
        
        filtered_contours = []
        small_contours_kept = 0
        
        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            
            print(f"Contour {i}: area={area}, perimeter={perimeter:.1f}, points={len(contour)}")
            
            # Special handling for very small contours that might be important details
            if area < min_area:
                # Check if this small contour might be important (has good perimeter/area ratio)
                if perimeter > 0 and area > 0:
                    perimeter_area_ratio = perimeter * perimeter / area
                    # If it has a good perimeter/area ratio, it might be a meaningful line
                    if perimeter_area_ratio < 50 and perimeter >= 8:  # Good line-like characteristics
                        filtered_contours.append(contour)
                        small_contours_kept += 1
                        print(f"  -> KEPT small contour (good line characteristics: ratio={perimeter_area_ratio:.1f})")
                    else:
                        print(f"  -> REJECTED small contour (poor characteristics: ratio={perimeter_area_ratio:.1f})")
                else:
                    print(f"  -> REJECTED small contour (zero perimeter or area)")
            elif min_area <= area <= max_area:
                filtered_contours.append(contour)
                print(f"  -> KEPT (area {area} within range {min_area}-{max_area})")
            else:
                print(f"  -> REJECTED (area {area} outside range {min_area}-{max_area})")
        
        print(f"Filtered contours: {len(filtered_contours)} (from {len(contours)}, including {small_contours_kept} small contours)")
        return filtered_contours
    
    def _process_contours(self, contours: List[np.ndarray]) -> List[np.ndarray]:
        """
        Process contours with smoothing and geometric precision
        
        Args:
            contours: List of contours to process
            
        Returns:
            List of processed contours
        """
        if not contours:
            return []
        
        config = self.config.get('contour_processing', {})
        print(f"Contour processing config: {config}")
        
        processed_contours = []
        
        for contour in contours:
            # Apply subtle Gaussian smoothing to reduce roughness
            smoothed_contour = self._apply_subtle_smoothing(contour, config)
            
            # Apply geometric precision (ruler and compass imitation)
            if config.get('straighten_lines', True) or config.get('perfect_circles', True):
                smoothed_contour = self._apply_geometric_precision(smoothed_contour, config)
            
            # Simplify contour
            epsilon = config.get('simplify_epsilon', 0.8)
            simplified = cv2.approxPolyDP(smoothed_contour, epsilon, True)
            
            if len(simplified) >= 3:
                processed_contours.append(simplified)
        
        if config.get('merge_close', True):
            processed_contours = self._merge_close_contours(processed_contours)
        
        print(f"Processed {len(contours)} contours to {len(processed_contours)} contours")
        return processed_contours
    
    def _apply_subtle_smoothing(self, contour: np.ndarray, config: Dict) -> np.ndarray:
        """
        Apply subtle smoothing to reduce line roughness
        
        Args:
            contour: Input contour
            config: Processing configuration
            
        Returns:
            Smoothed contour
        """
        if len(contour) < 3:
            return contour
        
        # Convert contour to points for smoothing
        points = contour.reshape(-1, 2).astype(np.float32)
        
        # Apply multiple iterations of subtle smoothing
        iterations = config.get('path_smoothing_iterations', 2)
        kernel_size = config.get('gaussian_smooth_kernel', 1.5)
        
        smoothed_points = points.copy()
        
        for _ in range(iterations):
            # Apply very subtle Gaussian smoothing
            smoothed_points = cv2.GaussianBlur(
                smoothed_points.reshape(-1, 1, 2), 
                (0, 0), 
                kernel_size
            ).reshape(-1, 2)
            
            # Ensure the first and last points stay the same (for closed contours)
            if len(smoothed_points) > 0:
                smoothed_points[0] = points[0]
                smoothed_points[-1] = points[-1]
        
        # Convert back to contour format
        return smoothed_points.reshape(-1, 1, 2).astype(np.int32)
    
    def _apply_geometric_precision(self, contour: np.ndarray, config: Dict) -> np.ndarray:
        """
        Apply geometric precision to imitate ruler and compass construction
        
        Args:
            contour: Input contour
            config: Processing configuration
            
        Returns:
            Geometrically precise contour
        """
        if len(contour) < 3:
            return contour
        
        points = contour.reshape(-1, 2).astype(np.float32)
        processed_points = points.copy()
        
        # Check if this contour is mostly straight (ruler-drawn)
        if config.get('straighten_lines', True):
            straightness = self._calculate_straightness(points)
            threshold = config.get('straight_line_threshold', 0.95)
            
            if straightness > threshold:
                print(f"Straightening line (straightness: {straightness:.3f})")
                processed_points = self._straighten_line(points, config)
        
        # Check if this contour is mostly circular (compass-drawn)
        elif config.get('perfect_circles', True):
            circularity = self._calculate_circularity(points)
            threshold = config.get('circle_detection_threshold', 0.85)
            
            if circularity > threshold:
                print(f"Perfecting circle (circularity: {circularity:.3f})")
                processed_points = self._perfect_circle(points, config)
        
        # Apply angle snapping for geometric precision
        if config.get('angle_snap', True):
            processed_points = self._snap_angles(processed_points, config)
        
        return processed_points.reshape(-1, 1, 2).astype(np.int32)
    
    def _calculate_straightness(self, points: np.ndarray) -> float:
        """
        Calculate how straight a line is (0.0 = curved, 1.0 = perfectly straight)
        
        Args:
            points: Array of points
            
        Returns:
            float: Straightness measure (0.0 to 1.0)
        """
        if len(points) < 3:
            return 1.0
        
        # Calculate total length and straight-line distance
        total_length = 0
        for i in range(1, len(points)):
            total_length += np.linalg.norm(points[i] - points[i-1])
        
        straight_distance = np.linalg.norm(points[-1] - points[0])
        
        if total_length == 0:
            return 1.0
        
        # Straightness is the ratio of straight distance to total path length
        return straight_distance / total_length
    
    def _calculate_circularity(self, points: np.ndarray) -> float:
        """
        Calculate how circular a contour is (0.0 = not circular, 1.0 = perfect circle)
        
        Args:
            points: Array of points
            
        Returns:
            float: Circularity measure (0.0 to 1.0)
        """
        if len(points) < 5:
            return 0.0
        
        # Calculate area and perimeter
        area = cv2.contourArea(points.reshape(-1, 1, 2).astype(np.int32))
        perimeter = cv2.arcLength(points.reshape(-1, 1, 2).astype(np.int32), True)
        
        if perimeter == 0:
            return 0.0
        
        # Circularity formula: 4π * area / perimeter²
        # Perfect circle = 1.0, other shapes < 1.0
        circularity = 4 * np.pi * area / (perimeter * perimeter)
        
        return min(circularity, 1.0)  # Cap at 1.0
    
    def _straighten_line(self, points: np.ndarray, config: Dict) -> np.ndarray:
        """
        Straighten a nearly straight line
        
        Args:
            points: Array of points
            config: Processing configuration
            
        Returns:
            Straightened points
        """
        if len(points) < 2:
            return points
        
        # Calculate the straight line from start to end
        start_point = points[0]
        end_point = points[-1]
        
        # Create evenly spaced points along the straight line
        num_points = len(points)
        straightened = []
        
        for i in range(num_points):
            t = i / (num_points - 1) if num_points > 1 else 0
            point = start_point + t * (end_point - start_point)
            straightened.append(point)
        
        return np.array(straightened, dtype=np.float32)
    
    def _perfect_circle(self, points: np.ndarray, config: Dict) -> np.ndarray:
        """
        Perfect a nearly circular contour
        
        Args:
            points: Array of points
            config: Processing configuration
            
        Returns:
            Perfect circle points
        """
        if len(points) < 5:
            return points
        
        # Fit a circle to the points
        center, radius = self._fit_circle(points)
        
        if radius <= 0:
            return points
        
        # Generate perfect circle points
        num_points = len(points)
        perfect_circle = []
        
        for i in range(num_points):
            angle = 2 * np.pi * i / num_points
            x = center[0] + radius * np.cos(angle)
            y = center[1] + radius * np.sin(angle)
            perfect_circle.append([x, y])
        
        return np.array(perfect_circle, dtype=np.float32)
    
    def _fit_circle(self, points: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Fit a circle to a set of points using least squares
        
        Args:
            points: Array of points
            
        Returns:
            Tuple of (center, radius)
        """
        # Convert to homogeneous coordinates
        A = np.column_stack([points[:, 0]**2 + points[:, 1]**2, points[:, 0], points[:, 1], np.ones(len(points))])
        b = np.zeros(len(points))
        
        try:
            # Solve least squares problem
            solution = np.linalg.lstsq(A, b, rcond=None)[0]
            
            # Extract circle parameters
            a, b_coeff, c, d = solution
            center_x = -b_coeff / (2 * a)
            center_y = -c / (2 * a)
            radius = np.sqrt((b_coeff**2 + c**2) / (4 * a**2) - d / a)
            
            return np.array([center_x, center_y]), radius
        except:
            # Fallback: use bounding circle
            center = np.mean(points, axis=0)
            radius = np.mean(np.linalg.norm(points - center, axis=1))
            return center, radius
    
    def _snap_angles(self, points: np.ndarray, config: Dict) -> np.ndarray:
        """
        Snap line angles to common geometric angles
        
        Args:
            points: Array of points
            config: Processing configuration
            
        Returns:
            Points with snapped angles
        """
        if len(points) < 2:
            return points
        
        threshold = config.get('angle_snap_threshold', 5)  # degrees
        snapped_points = [points[0]]  # Keep first point
        
        for i in range(1, len(points)):
            prev_point = snapped_points[-1]
            current_point = points[i]
            
            # Calculate angle
            dx = current_point[0] - prev_point[0]
            dy = current_point[1] - prev_point[1]
            angle = np.degrees(np.arctan2(dy, dx))
            
            # Snap to common angles (0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°)
            common_angles = [0, 45, 90, 135, 180, 225, 270, 315]
            snapped_angle = angle
            
            for common_angle in common_angles:
                if abs(angle - common_angle) <= threshold:
                    snapped_angle = common_angle
                    break
            
            # Calculate snapped point
            distance = np.linalg.norm(current_point - prev_point)
            snapped_x = prev_point[0] + distance * np.cos(np.radians(snapped_angle))
            snapped_y = prev_point[1] + distance * np.sin(np.radians(snapped_angle))
            
            snapped_points.append([snapped_x, snapped_y])
        
        return np.array(snapped_points, dtype=np.float32)
    
    def _smooth_contour_for_curves(self, contour: np.ndarray) -> np.ndarray:
        """
        Apply smoothing specifically for curved lines
        
        Args:
            contour: Input contour
            
        Returns:
            Smoothed contour
        """
        if len(contour) < 4:
            return contour
        
        # Apply Gaussian smoothing to reduce jaggedness
        points = contour.reshape(-1, 2)
        
        # Smooth x and y coordinates separately
        x_coords = points[:, 0].astype(np.float32)
        y_coords = points[:, 1].astype(np.float32)
        
        # Apply Gaussian smoothing
        kernel_size = min(5, len(points) // 2)
        if kernel_size % 2 == 0:
            kernel_size += 1
        
        if kernel_size > 1:
            x_smooth = cv2.GaussianBlur(x_coords.reshape(-1, 1), (kernel_size, 1), 0).flatten()
            y_smooth = cv2.GaussianBlur(y_coords.reshape(-1, 1), (kernel_size, 1), 0).flatten()
            
            # Reconstruct contour
            smoothed_points = np.column_stack([x_smooth, y_smooth]).astype(np.int32)
            return smoothed_points.reshape(-1, 1, 2)
        
        return contour
    
    def _merge_close_contours(self, contours: List[np.ndarray]) -> List[np.ndarray]:
        """
        Merge contours that are close to each other
        
        Args:
            contours: List of contours
            
        Returns:
            List of merged contours
        """
        if len(contours) <= 1:
            return contours
        
        # Simple merging based on proximity
        merged = []
        used = set()
        
        for i, contour1 in enumerate(contours):
            if i in used:
                continue
            
            current_group = [contour1]
            used.add(i)
            
            for j, contour2 in enumerate(contours[i+1:], i+1):
                if j in used:
                    continue
                
                # Check if contours are close
                if self._are_contours_close(contour1, contour2):
                    current_group.append(contour2)
                    used.add(j)
            
            # Merge the group
            if len(current_group) > 1:
                merged_contour = self._merge_contour_group(current_group)
                merged.append(merged_contour)
            else:
                merged.append(contour1)
        
        return merged
    
    def _are_contours_close(self, contour1: np.ndarray, contour2: np.ndarray, threshold: float = 10.0) -> bool:
        """
        Check if two contours are close to each other
        
        Args:
            contour1: First contour
            contour2: Second contour
            threshold: Distance threshold
            
        Returns:
            bool: True if contours are close
        """
        # Calculate centroids
        M1 = cv2.moments(contour1)
        M2 = cv2.moments(contour2)
        
        if M1['m00'] == 0 or M2['m00'] == 0:
            return False
        
        cx1 = int(M1['m10'] / M1['m00'])
        cy1 = int(M1['m01'] / M1['m00'])
        cx2 = int(M2['m10'] / M2['m00'])
        cy2 = int(M2['m01'] / M2['m00'])
        
        distance = ((cx1 - cx2) ** 2 + (cy1 - cy2) ** 2) ** 0.5
        return distance < threshold
    
    def _merge_contour_group(self, contours: List[np.ndarray]) -> np.ndarray:
        """
        Merge a group of contours into one
        
        Args:
            contours: List of contours to merge
            
        Returns:
            Merged contour
        """
        # For now, return the largest contour in the group
        largest_contour = max(contours, key=cv2.contourArea)
        return largest_contour
    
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
        print(f"Generating SVG from {len(contours)} contours...")
        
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
        print(f"Adding {len(contours)} contour paths...")
        for i, contour in enumerate(contours):
            path_data = self._contour_to_path_data(contour)
            if path_data:
                svg_content += f'    <path d="{path_data}" />\n'
            
            # Progress indicator for large numbers of contours
            if i % 100 == 0 and i > 0:
                print(f"  Added {i}/{len(contours)} contour paths...")
        
        # SVG footer
        svg_content += '''  </g>
</svg>'''
        
        print("✓ SVG generation completed")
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
