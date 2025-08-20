"""
Binarizer Module
Handles image binarization and thresholding

This module is responsible for:
- Converting grayscale images to binary (black/white)
- Various thresholding methods
- Morphological operations for cleanup
- Binary image optimization
"""

import cv2
import numpy as np
from typing import Dict, Optional, Tuple, Union

class Binarizer:
    """
    Handles image binarization for the vectorization pipeline
    
    This class provides various binarization methods to convert grayscale
    images to binary format. Each method can be configured independently
    for experimental purposes.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the binarizer
        
        Args:
            config: Configuration dictionary for binarization steps
        """
        self.config = config or self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """
        Get default binarization configuration
        
        Returns:
            dict: Default configuration
        """
        return {
            'thresholding': {
                'method': 'adaptive',
                'threshold_value': 127,
                'max_value': 255,
                'block_size': 11,
                'constant': 2
            },
            'morphological_cleanup': {
                'enabled': True,
                'operation': 'close',
                'kernel_size': [2, 2],
                'iterations': 1
            },
            'noise_removal': {
                'enabled': True,
                'min_area': 10
            }
        }
    
    def binarize(self, image: np.ndarray, method: Optional[str] = None,
                 **kwargs) -> np.ndarray:
        """
        Convert grayscale image to binary using specified method
        
        Available methods:
        - 'simple': Simple thresholding with fixed value
        - 'adaptive': Adaptive thresholding
        - 'otsu': Otsu's automatic thresholding
        - 'triangle': Triangle thresholding
        
        Args:
            image: Input grayscale image
            method: Binarization method (uses config if None)
            **kwargs: Method-specific parameters
            
        Returns:
            numpy.ndarray: Binary image (0 and 255 values)
        """
        if method is None:
            method = self.config['thresholding']['method']
        
        print(f"Applying binarization with method: {method}")
        
        # Apply thresholding
        if method == 'simple':
            threshold = kwargs.get('threshold', self.config['thresholding']['threshold_value'])
            max_value = kwargs.get('max_value', self.config['thresholding']['max_value'])
            binary = self.simple_threshold(image, threshold, max_value)
            print(f"Simple thresholding with threshold={threshold}, max_value={max_value}")
        elif method == 'adaptive':
            block_size = kwargs.get('block_size', self.config['thresholding']['block_size'])
            constant = kwargs.get('constant', self.config['thresholding']['constant'])
            max_value = kwargs.get('max_value', self.config['thresholding']['max_value'])
            binary = self.adaptive_threshold(image, block_size, constant, max_value)
            print(f"Adaptive thresholding with block_size={block_size}, constant={constant}")
        elif method == 'otsu':
            max_value = kwargs.get('max_value', self.config['thresholding']['max_value'])
            binary = self.otsu_threshold(image, max_value)
            print(f"Otsu thresholding with max_value={max_value}")
        elif method == 'triangle':
            max_value = kwargs.get('max_value', self.config['thresholding']['max_value'])
            binary = self.triangle_threshold(image, max_value)
            print(f"Triangle thresholding with max_value={max_value}")
        else:
            raise ValueError(f"Unknown binarization method: {method}")
        
        # Apply morphological cleanup if enabled
        if self.config['morphological_cleanup']['enabled']:
            operation = self.config['morphological_cleanup']['operation']
            kernel_size = tuple(self.config['morphological_cleanup']['kernel_size'])
            iterations = self.config['morphological_cleanup']['iterations']
            binary = self.morphological_cleanup(binary, operation, kernel_size, iterations)
            print(f"Applied morphological cleanup: {operation} with kernel={kernel_size}, iterations={iterations}")
        
        # Apply noise removal if enabled
        if self.config['noise_removal']['enabled']:
            min_area = self.config['noise_removal']['min_area']
            binary = self.smart_speck_removal(binary, min_area=min_area)
            print(f"Applied smart speck removal with min_area={min_area}")
        
        return binary
    
    def simple_threshold(self, image: np.ndarray, threshold: int = 127, max_value: int = 255) -> np.ndarray:
        """
        Apply simple thresholding
        
        Args:
            image: Input grayscale image
            threshold: Threshold value (0-255)
            max_value: Maximum value for binary output
            
        Returns:
            numpy.ndarray: Binary image
        """
        print(f"Simple thresholding: threshold={threshold}, max_value={max_value}")
        _, binary = cv2.threshold(image, threshold, max_value, cv2.THRESH_BINARY)
        
        # Calculate statistics
        black_pixels = np.sum(binary == 0)
        white_pixels = np.sum(binary == max_value)
        total_pixels = binary.size
        black_percentage = (black_pixels / total_pixels) * 100
        
        print(f"Binary statistics: {black_pixels} black pixels ({black_percentage:.1f}%), {white_pixels} white pixels")
        
        return binary
    
    def adaptive_threshold(self, image: np.ndarray, block_size: int = 11, 
                          constant: int = 2, max_value: int = 255) -> np.ndarray:
        """
        Apply adaptive thresholding
        
        Adaptive thresholding calculates threshold values for smaller regions,
        making it effective for images with varying lighting conditions.
        
        Args:
            image: Input grayscale image
            block_size: Size of neighborhood for threshold calculation
            constant: Constant subtracted from mean
            max_value: Maximum value for binary output
            
        Returns:
            numpy.ndarray: Binary image
        """
        print(f"Adaptive thresholding: block_size={block_size}, constant={constant}, max_value={max_value}")
        binary = cv2.adaptiveThreshold(image, max_value, 1, cv2.THRESH_BINARY, block_size, constant)  # 1 = ADAPTIVE_GAUSSIAN_C
        
        # Calculate statistics
        black_pixels = np.sum(binary == 0)
        white_pixels = np.sum(binary == max_value)
        total_pixels = binary.size
        black_percentage = (black_pixels / total_pixels) * 100
        
        print(f"Binary statistics: {black_pixels} black pixels ({black_percentage:.1f}%), {white_pixels} white pixels")
        
        return binary
    
    def otsu_threshold(self, image: np.ndarray, max_value: int = 255) -> np.ndarray:
        """
        Apply Otsu's automatic thresholding
        
        Otsu's method automatically determines the optimal threshold value
        by maximizing the variance between classes.
        
        Args:
            image: Input grayscale image
            max_value: Maximum value for binary output
            
        Returns:
            numpy.ndarray: Binary image
        """
        _, binary = cv2.threshold(image, 0, max_value, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary
    
    def triangle_threshold(self, image: np.ndarray, max_value: int = 255) -> np.ndarray:
        """
        Apply triangle thresholding
        
        Triangle method is effective for images with a single dominant peak
        in the histogram.
        
        Args:
            image: Input grayscale image
            max_value: Maximum value for binary output
            
        Returns:
            numpy.ndarray: Binary image
        """
        _, binary = cv2.threshold(image, 0, max_value, cv2.THRESH_BINARY + cv2.THRESH_TRIANGLE)
        return binary
    
    def morphological_cleanup(self, binary_image: np.ndarray, operation: str = 'close',
                            kernel_size: Tuple[int, int] = (2, 2),
                            iterations: int = 1) -> np.ndarray:
        """
        Apply morphological operations to clean up binary image
        
        Available operations:
        - 'open': Opening (erosion followed by dilation)
        - 'close': Closing (dilation followed by erosion)
        - 'erode': Erosion
        - 'dilate': Dilation
        
        Args:
            binary_image: Input binary image
            operation: Morphological operation to apply
            kernel_size: Size of morphological kernel
            iterations: Number of iterations
            
        Returns:
            numpy.ndarray: Cleaned binary image
        """
        kernel = np.ones(kernel_size, np.uint8)
        
        if operation == 'open':
            return cv2.morphologyEx(binary_image, cv2.MORPH_OPEN, kernel, iterations=iterations)
        elif operation == 'close':
            return cv2.morphologyEx(binary_image, cv2.MORPH_CLOSE, kernel, iterations=iterations)
        elif operation == 'erode':
            return cv2.erode(binary_image, kernel, iterations=iterations)
        elif operation == 'dilate':
            return cv2.dilate(binary_image, kernel, iterations=iterations)
        else:
            raise ValueError(f"Unknown morphological operation: {operation}")
    
    def remove_noise(self, binary_image: np.ndarray, min_area: int = 10) -> np.ndarray:
        """
        Remove small noise components from binary image
        
        Args:
            binary_image: Input binary image
            min_area: Minimum area for components to keep
            
        Returns:
            numpy.ndarray: Binary image with noise removed
        """
        print(f"Removing noise with min_area={min_area}")
        
        # Find connected components
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(binary_image, connectivity=8)
        
        # Create output image
        output = np.zeros_like(binary_image)
        
        # Keep only components larger than min_area
        for i in range(1, num_labels):  # Skip background (label 0)
            if stats[i, cv2.CC_STAT_AREA] >= min_area:
                output[labels == i] = 255
        
        removed_count = num_labels - 1 - np.sum(stats[1:, cv2.CC_STAT_AREA] >= min_area)
        print(f"Removed {removed_count} small components, kept {np.sum(stats[1:, cv2.CC_STAT_AREA] >= min_area)} large components")
        
        return output
    
    def smart_speck_removal(self, binary_image: np.ndarray, 
                           min_area: int = 5,
                           aspect_ratio_threshold: float = 3.0) -> np.ndarray:
        """
        Smart speck removal that preserves trailing lines while removing isolated specks
        
        This method:
        1. Identifies connected components
        2. Analyzes shape characteristics (area, aspect ratio, connectivity)
        3. Removes isolated specks while preserving line-like structures
        
        Args:
            binary_image: Input binary image
            min_area: Minimum area for components to keep
            aspect_ratio_threshold: Maximum aspect ratio for line-like structures
            
        Returns:
            numpy.ndarray: Binary image with smart speck removal
        """
        print(f"Applying smart speck removal with min_area={min_area}, aspect_ratio_threshold={aspect_ratio_threshold}")
        
        # Find connected components
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(binary_image, connectivity=8)
        
        # Create output image
        output = np.zeros_like(binary_image)
        
        components_kept = 0
        components_removed = 0
        
        for i in range(1, num_labels):  # Skip background (label 0)
            area = stats[i, cv2.CC_STAT_AREA]
            width = stats[i, cv2.CC_STAT_WIDTH]
            height = stats[i, cv2.CC_STAT_HEIGHT]
            
            # Calculate aspect ratio (width/height or height/width, whichever is larger)
            aspect_ratio = max(width / max(height, 1), height / max(width, 1))
            
            # Decision logic:
            # 1. Keep large components (likely important features)
            # 2. Keep line-like components (high aspect ratio, reasonable area)
            # 3. Remove small, round components (likely specks)
            
            should_keep = False
            
            if area >= min_area * 2:  # Large components
                should_keep = True
                reason = "large component"
            elif area >= min_area and aspect_ratio >= aspect_ratio_threshold:  # Line-like components
                should_keep = True
                reason = "line-like component"
            elif area >= min_area and aspect_ratio >= 1.5:  # Moderately elongated components
                should_keep = True
                reason = "moderately elongated"
            else:
                reason = "small/round speck"
            
            if should_keep:
                output[labels == i] = 255
                components_kept += 1
                print(f"  Kept component {i}: area={area}, aspect_ratio={aspect_ratio:.1f} ({reason})")
            else:
                components_removed += 1
                print(f"  Removed component {i}: area={area}, aspect_ratio={aspect_ratio:.1f} ({reason})")
        
        print(f"Smart speck removal: kept {components_kept} components, removed {components_removed} specks")
        
        return output
    
    def invert_binary(self, binary_image: np.ndarray) -> np.ndarray:
        """
        Invert binary image (swap black and white)
        
        Args:
            binary_image: Input binary image
            
        Returns:
            numpy.ndarray: Inverted binary image
        """
        return cv2.bitwise_not(binary_image)
    
    def get_binary_stats(self, binary_image: np.ndarray) -> Dict:
        """
        Get statistics about binary image
        
        Args:
            binary_image: Input binary image
            
        Returns:
            dict: Statistics including:
                - total_pixels: Total number of pixels
                - white_pixels: Number of white pixels
                - black_pixels: Number of black pixels
                - white_ratio: Ratio of white pixels
        """
        total_pixels = binary_image.size
        white_pixels = np.sum(binary_image == 255)
        black_pixels = total_pixels - white_pixels
        white_ratio = white_pixels / total_pixels
        
        return {
            'total_pixels': total_pixels,
            'white_pixels': white_pixels,
            'black_pixels': black_pixels,
            'white_ratio': white_ratio
        }
