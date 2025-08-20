"""
Image Loader Module
Handles image loading, validation, and basic preprocessing

This module is responsible for:
- Loading images from various formats (JPEG, PNG, BMP, TIFF)
- Validating image properties (format, dimensions, color space)
- Converting images to appropriate formats for processing
- Basic image preprocessing (resizing, color conversion)
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, Union

class ImageLoader:
    """
    Handles image loading and validation for the vectorization pipeline
    
    This class provides a clean interface for loading images and ensuring
    they are in the correct format for processing. It includes validation
    to prevent errors and automatic format conversion when needed.
    """
    
    def __init__(self, max_size: Optional[int] = None):
        """
        Initialize the ImageLoader
        
        Args:
            max_size: Maximum dimension for image resizing (None = no resize)
        """
        self.max_size = max_size
        self.supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    
    def load_image(self, image_path: Union[str, Path]) -> np.ndarray:
        """
        Load and validate an image file
        
        This function:
        1. Validates the file exists and has a supported format
        2. Loads the image using OpenCV
        3. Converts to grayscale if needed
        4. Resizes if the image is too large
        5. Returns a numpy array ready for processing
        
        Args:
            image_path: Path to the image file
            
        Returns:
            numpy.ndarray: Loaded image as a numpy array
            
        Raises:
            FileNotFoundError: If the image file doesn't exist
            ValueError: If the image format is not supported
            RuntimeError: If the image cannot be loaded
        """
        # Convert to Path object
        image_path = Path(image_path)
        
        # Validate file exists
        if not image_path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Validate file format
        if image_path.suffix.lower() not in self.supported_formats:
            raise ValueError(f"Unsupported image format: {image_path.suffix}")
        
        # Load image with OpenCV
        image = cv2.imread(str(image_path))
        if image is None:
            raise RuntimeError(f"Failed to load image: {image_path}")
        
        # Convert to grayscale if color
        if len(image.shape) == 3:
            image = self.convert_to_grayscale(image)
        
        # Resize if needed
        if self.max_size:
            image = self.resize_image(image, self.max_size)
        
        return image
    
    def validate_image(self, image: np.ndarray) -> bool:
        """
        Validate that an image meets processing requirements
        
        Checks:
        - Image is not None
        - Image has correct dimensions (2D for grayscale, 3D for color)
        - Image data type is appropriate (uint8)
        - Image is not empty
        
        Args:
            image: Image to validate
            
        Returns:
            bool: True if image is valid, False otherwise
        """
        if image is None:
            return False
        
        if len(image.shape) not in [2, 3]:
            return False
        
        if image.dtype != np.uint8:
            return False
        
        if image.size == 0:
            return False
        
        return True
    
    def convert_to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """
        Convert a color image to grayscale
        
        If the image is already grayscale, returns it unchanged.
        If it's a color image, converts using OpenCV's COLOR_BGR2GRAY.
        
        Args:
            image: Input image (color or grayscale)
            
        Returns:
            numpy.ndarray: Grayscale image
        """
        if len(image.shape) == 2:
            # Already grayscale
            return image
        elif len(image.shape) == 3:
            # Color image, convert to grayscale
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            raise ValueError(f"Unexpected image shape: {image.shape}")
    
    def resize_image(self, image: np.ndarray, max_size: Optional[int] = None) -> np.ndarray:
        """
        Resize image if it exceeds maximum dimensions
        
        Maintains aspect ratio during resizing. If max_size is None,
        uses the instance's max_size. If both are None, returns
        the original image unchanged.
        
        Args:
            image: Image to resize
            max_size: Maximum dimension (overrides instance max_size)
            
        Returns:
            numpy.ndarray: Resized image (or original if no resize needed)
        """
        if max_size is None:
            max_size = self.max_size
        
        if max_size is None:
            return image
        
        height, width = image.shape[:2]
        
        # Check if resizing is needed
        if max(height, width) <= max_size:
            return image
        
        # Calculate new dimensions maintaining aspect ratio
        if height > width:
            new_height = max_size
            new_width = int(width * max_size / height)
        else:
            new_width = max_size
            new_height = int(height * max_size / width)
        
        # Resize image
        resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
        
        return resized
    
    def get_image_info(self, image: np.ndarray) -> dict:
        """
        Get information about an image
        
        Returns a dictionary with image properties:
        - dimensions: (height, width)
        - channels: Number of color channels
        - dtype: Data type
        - size_mb: Approximate size in megabytes
        
        Args:
            image: Image to analyze
            
        Returns:
            dict: Image information
        """
        height, width = image.shape[:2]
        channels = 1 if len(image.shape) == 2 else image.shape[2]
        dtype = str(image.dtype)
        size_mb = (image.nbytes / (1024 * 1024))
        
        return {
            'dimensions': (height, width),
            'channels': channels,
            'dtype': dtype,
            'size_mb': size_mb
        }
