"""
Base Strategy Module
Abstract base class for all vectorization strategies

This module defines the interface that all vectorization strategies
must implement. It provides a common structure for different approaches
to converting binary images into vector paths.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
import numpy as np
import yaml
import os
from pathlib import Path

class BaseStrategy(ABC):
    """
    Abstract base class for all vectorization strategies
    
    This class defines the interface that all vectorization strategies
    must implement. It provides common functionality for configuration
    loading and result formatting.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the strategy with configuration
        
        Args:
            config_path: Path to configuration file (optional)
        """
        self.config = self._load_config(config_path)
        self.name = self.__class__.__name__.replace('Strategy', '').lower()
    
    def _load_config(self, config_path: Optional[str] = None) -> Dict:
        """
        Load configuration from file or use defaults
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            dict: Configuration dictionary
        """
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            # Try to load default config for this strategy
            default_config = f"config/{self.name}_config.yaml"
            if os.path.exists(default_config):
                with open(default_config, 'r') as f:
                    return yaml.safe_load(f)
            else:
                return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """
        Get default configuration for this strategy
        
        Override in subclasses to provide strategy-specific defaults.
        
        Returns:
            dict: Default configuration
        """
        return {}
    
    @abstractmethod
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Prepare image for this specific strategy
        
        This method should perform any strategy-specific preprocessing
        that is needed before vectorization. For example:
        - Potrace: Prepare binary image for Potrace input
        - Line Tracing: Skeletonize image for line detection
        - Contour: Clean up binary image for contour detection
        
        Args:
            image: Input binary image
            
        Returns:
            numpy.ndarray: Preprocessed image ready for vectorization
        """
        pass
    
    @abstractmethod
    def vectorize(self, processed_image: np.ndarray) -> List[Dict]:
        """
        Convert processed image to vector paths
        
        This is the main vectorization method that converts the
        processed binary image into a list of vector paths.
        
        Args:
            processed_image: Preprocessed binary image
            
        Returns:
            list: List of path dictionaries with format:
                {
                    'type': 'line' or 'curve' or 'contour',
                    'points': [(x1,y1), (x2,y2), ...],
                    'stroke_width': float,
                    'stroke_color': str
                }
        """
        pass
    
    @abstractmethod
    def postprocess(self, paths: List[Dict]) -> List[Dict]:
        """
        Clean up and optimize the generated paths
        
        This method should perform any post-processing on the
        generated paths, such as:
        - Simplifying complex paths
        - Removing duplicate or redundant paths
        - Optimizing path data
        - Adjusting stroke widths
        
        Args:
            paths: List of path dictionaries from vectorize()
            
        Returns:
            list: Optimized list of path dictionaries
        """
        pass
    
    def get_config(self) -> Dict:
        """
        Get the current configuration for this strategy
        
        Returns:
            dict: Current configuration
        """
        return self.config
    
    def get_name(self) -> str:
        """
        Get the name of this strategy
        
        Returns:
            str: Strategy name
        """
        return self.name
    
    def get_description(self) -> str:
        """
        Get a description of this strategy
        
        Override in subclasses to provide strategy-specific descriptions.
        
        Returns:
            str: Strategy description
        """
        return f"{self.name.title()} vectorization strategy"
    
    def validate_input(self, image: np.ndarray) -> bool:
        """
        Validate that the input image is suitable for this strategy
        
        Args:
            image: Input image to validate
            
        Returns:
            bool: True if image is valid for this strategy
        """
        # TODO: Implement input validation
        # 1. Check image is not None
        # 2. Check image is binary (0 and 255 values)
        # 3. Check image dimensions are reasonable
        # 4. Return validation result
        pass
    
    def get_processing_info(self) -> Dict[str, Any]:
        """
        Get information about the processing performed by this strategy
        
        Returns:
            dict: Processing information including:
                - Number of paths generated
                - Processing time
                - Memory usage
                - Strategy-specific metrics
        """
        # TODO: Implement processing info collection
        # 1. Collect strategy-specific metrics
        # 2. Calculate processing statistics
        # 3. Return info dictionary
        pass
