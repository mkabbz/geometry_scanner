"""
Preprocessor Module
Handles image preprocessing and enhancement

This module is responsible for:
- Noise reduction and denoising
- Contrast enhancement
- Image smoothing and sharpening
- Color space conversions
- Basic image cleaning operations
"""

import cv2
import numpy as np
from typing import Dict, Optional, Tuple, Union

class Preprocessor:
    """
    Handles image preprocessing for the vectorization pipeline
    
    This class provides various preprocessing methods to clean and enhance
    images before vectorization. Each method can be enabled/disabled
    independently for experimental purposes.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the preprocessor
        
        Args:
            config: Configuration dictionary for preprocessing steps
        """
        self.config = config or self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """
        Get default preprocessing configuration
        
        Returns:
            dict: Default configuration
        """
        return {
            'denoise': {
                'enabled': True,
                'method': 'gaussian',
                'kernel_size': [3, 3]
            },
            'enhance_contrast': {
                'enabled': True,
                'method': 'clahe',
                'clip_limit': 2.0,
                'tile_grid_size': [8, 8]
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
        }
    
    def process(self, image: np.ndarray, steps_enabled: Optional[Dict] = None) -> np.ndarray:
        """
        Apply all enabled preprocessing steps to an image
        
        Args:
            image: Input image to preprocess
            steps_enabled: Dictionary of enabled steps (uses config if None)
            
        Returns:
            numpy.ndarray: Preprocessed image
        """
        if steps_enabled is None:
            steps_enabled = self.config
        
        processed_image = image.copy()
        applied_steps = []
        
        print(f"Starting preprocessing with {len(steps_enabled)} steps")
        
        # Apply paper grain removal FIRST (before contrast enhancement)
        if steps_enabled.get('remove_grain', {}).get('enabled', False):
            kernel_size = steps_enabled['remove_grain'].get('kernel_size', 5)
            processed_image = self._median_denoise(processed_image, kernel_size)
            applied_steps.append(f"paper grain removal (median, kernel={kernel_size})")
            print(f"✓ Applied paper grain removal with median filter")
        
        # Apply denoising (general noise removal)
        if steps_enabled.get('denoise', {}).get('enabled', False):
            method = steps_enabled['denoise'].get('method', 'gaussian')
            kernel_size = tuple(steps_enabled['denoise'].get('kernel_size', [3, 3]))
            processed_image = self.denoise(processed_image, method, kernel_size=kernel_size)
            applied_steps.append(f"denoising ({method})")
            print(f"✓ Applied denoising with {method} method")
        
        # Apply smoothing (general smoothing)
        if steps_enabled.get('smooth', {}).get('enabled', False):
            method = steps_enabled['smooth'].get('method', 'gaussian')
            kernel_size = tuple(steps_enabled['smooth'].get('kernel_size', [3, 3]))
            processed_image = self.smooth(processed_image, method, kernel_size=kernel_size)
            applied_steps.append(f"smoothing ({method})")
            print(f"✓ Applied smoothing with {method} method")
        
        # Apply contrast enhancement AFTER grain removal and smoothing
        if steps_enabled.get('enhance_contrast', {}).get('enabled', False):
            method = steps_enabled['enhance_contrast'].get('method', 'clahe')
            
            # Handle different contrast methods with appropriate parameters
            if method == 'geometric_aware':
                edge_threshold = steps_enabled['enhance_contrast'].get('edge_threshold', 50.0)
                grain_suppression = steps_enabled['enhance_contrast'].get('grain_suppression', 0.3)
                processed_image = self.enhance_contrast(processed_image, method, 
                                                      edge_threshold=edge_threshold, 
                                                      grain_suppression=grain_suppression)
            else:
                # Standard CLAHE parameters
                clip_limit = steps_enabled['enhance_contrast'].get('clip_limit', 2.0)
                tile_grid_size = tuple(steps_enabled['enhance_contrast'].get('tile_grid_size', [8, 8]))
                processed_image = self.enhance_contrast(processed_image, method, 
                                                      clip_limit=clip_limit, 
                                                      tile_grid_size=tile_grid_size)
            
            applied_steps.append(f"contrast enhancement ({method})")
            print(f"✓ Applied contrast enhancement with {method} method")
        
        # Apply sharpening LAST (after all other processing)
        if steps_enabled.get('sharpen', {}).get('enabled', False):
            method = steps_enabled['sharpen'].get('method', 'unsharp_mask')
            kernel_size = tuple(steps_enabled['sharpen'].get('kernel_size', [3, 3]))
            strength = steps_enabled['sharpen'].get('strength', 1.0)
            processed_image = self.sharpen(processed_image, method, kernel_size=kernel_size, strength=strength)
            applied_steps.append(f"sharpening ({method})")
            print(f"✓ Applied sharpening with {method} method")
        
        if applied_steps:
            print(f"Preprocessing complete! Applied: {' → '.join(applied_steps)}")
        else:
            print("No preprocessing steps were enabled")
        
        return processed_image
    
    def denoise(self, image: np.ndarray, method: str = 'gaussian', 
                **kwargs) -> np.ndarray:
        """
        Remove noise from image using various methods
        
        Available methods:
        - 'gaussian': Gaussian blur (good for Gaussian noise)
        - 'bilateral': Bilateral filter (preserves edges)
        - 'median': Median filter (good for salt-and-pepper noise and paper grain)
        - 'non_local_means': Non-local means (high quality but slow)
        
        Args:
            image: Input image
            method: Denoising method to use
            **kwargs: Method-specific parameters
            
        Returns:
            numpy.ndarray: Denoised image
        """
        if method == 'gaussian':
            kernel_size = kwargs.get('kernel_size', (3, 3))
            return self._gaussian_denoise(image, kernel_size)
        elif method == 'bilateral':
            d = kwargs.get('d', 9)
            sigma_color = kwargs.get('sigma_color', 75)
            sigma_space = kwargs.get('sigma_space', 75)
            return self._bilateral_denoise(image, d, sigma_color, sigma_space)
        elif method == 'median':
            kernel_size = kwargs.get('kernel_size', 3)
            return self._median_denoise(image, kernel_size)
        elif method == 'non_local_means':
            h = kwargs.get('h', 10)
            return cv2.fastNlMeansDenoising(image, None, h, 7, 21)
        else:
            raise ValueError(f"Unknown denoising method: {method}")
    
    def enhance_contrast(self, image: np.ndarray, method: str = 'clahe',
                        **kwargs) -> np.ndarray:
        """
        Enhance image contrast using various methods
        
        Available methods:
        - 'clahe': Contrast Limited Adaptive Histogram Equalization
        - 'histogram_equalization': Standard histogram equalization
        - 'gamma_correction': Gamma correction
        - 'geometric_aware': Geometric-aware contrast (preserves main features, suppresses grain)
        
        Args:
            image: Input image
            method: Contrast enhancement method
            **kwargs: Method-specific parameters
            
        Returns:
            numpy.ndarray: Contrast-enhanced image
        """
        if method == 'clahe':
            clip_limit = kwargs.get('clip_limit', 2.0)
            tile_grid_size = kwargs.get('tile_grid_size', (8, 8))
            return self._clahe_enhancement(image, clip_limit, tile_grid_size)
        elif method == 'histogram_equalization':
            return cv2.equalizeHist(image)
        elif method == 'gamma_correction':
            gamma = kwargs.get('gamma', 1.2)
            return self._gamma_correction(image, gamma)
        elif method == 'geometric_aware':
            return self._geometric_aware_contrast(image, **kwargs)
        else:
            raise ValueError(f"Unknown contrast enhancement method: {method}")
    
    def smooth(self, image: np.ndarray, method: str = 'gaussian',
               **kwargs) -> np.ndarray:
        """
        Apply smoothing filters to image
        
        Available methods:
        - 'gaussian': Gaussian blur
        - 'box': Box filter (uniform blur)
        - 'bilateral': Bilateral filter (edge-preserving)
        
        Args:
            image: Input image
            method: Smoothing method
            **kwargs: Method-specific parameters
            
        Returns:
            numpy.ndarray: Smoothed image
        """
        if method == 'gaussian':
            kernel_size = kwargs.get('kernel_size', (3, 3))
            return cv2.GaussianBlur(image, kernel_size, 0)
        elif method == 'box':
            kernel_size = kwargs.get('kernel_size', (3, 3))
            return cv2.boxFilter(image, -1, kernel_size)
        elif method == 'bilateral':
            d = kwargs.get('d', 9)
            sigma_color = kwargs.get('sigma_color', 75)
            sigma_space = kwargs.get('sigma_space', 75)
            return cv2.bilateralFilter(image, d, sigma_color, sigma_space)
        else:
            raise ValueError(f"Unknown smoothing method: {method}")
    
    def sharpen(self, image: np.ndarray, method: str = 'unsharp_mask',
                **kwargs) -> np.ndarray:
        """
        Sharpen image using various methods
        
        Available methods:
        - 'unsharp_mask': Unsharp masking
        - 'laplacian': Laplacian sharpening
        - 'high_pass': High-pass filter
        
        Args:
            image: Input image
            method: Sharpening method
            **kwargs: Method-specific parameters
            
        Returns:
            numpy.ndarray: Sharpened image
        """
        if method == 'unsharp_mask':
            kernel_size = kwargs.get('kernel_size', (3, 3))
            strength = kwargs.get('strength', 1.0)
            return self._unsharp_mask(image, kernel_size, strength)
        elif method == 'laplacian':
            kernel_size = kwargs.get('kernel_size', 3)
            return self._laplacian_sharpen(image, kernel_size)
        else:
            raise ValueError(f"Unknown sharpening method: {method}")
    
    def _gaussian_denoise(self, image: np.ndarray, kernel_size: Tuple[int, int] = (5, 5)) -> np.ndarray:
        """
        Apply Gaussian blur for noise reduction
        
        Args:
            image: Input image
            kernel_size: Size of Gaussian kernel (width, height)
            
        Returns:
            numpy.ndarray: Denoised image
        """
        # Ensure kernel size is odd
        kernel_size = tuple(k if k % 2 == 1 else k + 1 for k in kernel_size)
        
        print(f"Applying Gaussian blur with kernel size: {kernel_size}")
        
        # Apply Gaussian blur
        denoised = cv2.GaussianBlur(image, kernel_size, 0)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, denoised)
        mean_diff = np.mean(diff)
        print(f"Mean difference after denoising: {mean_diff:.2f}")
        
        # If the effect is very subtle, suggest stronger denoising
        if mean_diff < 2.0:
            print("💡 Note: Denoising effect is subtle. Consider larger kernel size for more visible effect.")
        elif mean_diff > 5.0:
            print("💡 Note: Strong denoising applied. Check that main features are still preserved.")
        
        return denoised
    
    def _bilateral_denoise(self, image: np.ndarray, d: int, sigma_color: float,
                          sigma_space: float) -> np.ndarray:
        """
        Apply bilateral denoising (better for preserving edges while removing grain)
        
        Args:
            image: Input image
            d: Diameter of pixel neighborhood
            sigma_color: Filter sigma in color space
            sigma_space: Filter sigma in coordinate space
            
        Returns:
            numpy.ndarray: Denoised image
        """
        print(f"Applying bilateral denoising with d={d}, sigma_color={sigma_color}, sigma_space={sigma_space}")
        
        denoised = cv2.bilateralFilter(image, d, sigma_color, sigma_space)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, denoised)
        mean_diff = np.mean(diff)
        print(f"Mean difference after bilateral denoising: {mean_diff:.2f}")
        
        return denoised
    
    def _clahe_enhancement(self, image: np.ndarray, clip_limit: float,
                          tile_grid_size: Tuple[int, int]) -> np.ndarray:
        """
        Apply CLAHE contrast enhancement
        
        Args:
            image: Input image
            clip_limit: Contrast limit
            tile_grid_size: Grid size for histogram equalization
            
        Returns:
            numpy.ndarray: Enhanced image
        """
        print(f"Applying CLAHE with clip_limit={clip_limit}, tile_grid_size={tile_grid_size}")
        
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
        enhanced = clahe.apply(image)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, enhanced)
        mean_diff = np.mean(diff)
        print(f"Mean difference after contrast enhancement: {mean_diff:.2f}")
        
        return enhanced
    
    def _gamma_correction(self, image: np.ndarray, gamma: float) -> np.ndarray:
        """
        Apply gamma correction
        
        Args:
            image: Input image
            gamma: Gamma value (1.0 = no change, <1.0 = brighter, >1.0 = darker)
            
        Returns:
            numpy.ndarray: Gamma-corrected image
        """
        # Build lookup table
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        
        # Apply gamma correction
        return cv2.LUT(image, table)
    
    def _unsharp_mask(self, image: np.ndarray, kernel_size: Tuple[int, int], strength: float) -> np.ndarray:
        """
        Apply unsharp masking
        
        Args:
            image: Input image
            kernel_size: Blur kernel size
            strength: Sharpening strength
            
        Returns:
            numpy.ndarray: Sharpened image
        """
        # Create blurred version
        blurred = cv2.GaussianBlur(image, kernel_size, 0)
        
        # Calculate sharpened image
        sharpened = cv2.addWeighted(image, 1.0 + strength, blurred, -strength, 0)
        
        # Clip to valid range
        return np.clip(sharpened, 0, 255).astype(np.uint8)
    
    def _laplacian_sharpen(self, image: np.ndarray, kernel_size: int) -> np.ndarray:
        """
        Apply Laplacian sharpening
        
        Args:
            image: Input image
            kernel_size: Laplacian kernel size
            
        Returns:
            numpy.ndarray: Sharpened image
        """
        # Apply Laplacian filter
        laplacian = cv2.Laplacian(image, cv2.CV_64F, ksize=kernel_size)
        
        # Convert back to uint8
        laplacian = np.uint8(np.absolute(laplacian))
        
        # Add to original image
        sharpened = cv2.add(image, laplacian)
        
        return sharpened

    def _geometric_aware_contrast(self, image: np.ndarray, 
                                 edge_threshold: float = 50.0,
                                 grain_suppression: float = 0.3) -> np.ndarray:
        """
        Geometric-aware contrast enhancement that preserves main features while suppressing grain
        
        This method:
        1. Detects edges (geometric features)
        2. Creates a mask of important features
        3. Applies contrast enhancement only to important areas
        4. Suppresses grain in non-important areas
        
        Args:
            image: Input image
            edge_threshold: Threshold for edge detection (lower = more sensitive)
            grain_suppression: Strength of grain suppression (0.0-1.0)
            
        Returns:
            numpy.ndarray: Geometric-aware contrast enhanced image
        """
        print(f"Applying geometric-aware contrast with edge_threshold={edge_threshold}, grain_suppression={grain_suppression}")
        
        # Step 1: Detect edges (geometric features)
        edges = cv2.Canny(image, edge_threshold, edge_threshold * 2)
        
        # Step 2: Dilate edges to create feature mask
        kernel = np.ones((3, 3), np.uint8)
        feature_mask = cv2.dilate(edges, kernel, iterations=2)
        
        # Step 3: Create smooth mask for blending
        feature_mask_smooth = cv2.GaussianBlur(feature_mask.astype(np.float32), (15, 15), 0)
        feature_mask_smooth = feature_mask_smooth / 255.0
        
        # Step 4: Apply CLAHE to full image
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        
        # Step 5: Blend enhanced image with original based on feature mask
        # High contrast in feature areas, suppressed in grain areas
        result = (enhanced * feature_mask_smooth + 
                 image * (1 - feature_mask_smooth) * (1 - grain_suppression))
        
        # Ensure values are in valid range
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, result)
        mean_diff = np.mean(diff)
        print(f"Mean difference after geometric-aware contrast: {mean_diff:.2f}")
        
        return result

    def _median_denoise(self, image: np.ndarray, kernel_size: int = 3) -> np.ndarray:
        """
        Apply median filtering for noise reduction (excellent for paper grain)
        
        Args:
            image: Input image
            kernel_size: Size of median filter kernel (must be odd)
            
        Returns:
            numpy.ndarray: Denoised image
        """
        # Ensure kernel size is odd
        if kernel_size % 2 == 0:
            kernel_size += 1
        
        print(f"Applying median filter with kernel size: {kernel_size}")
        
        # Apply median filter
        denoised = cv2.medianBlur(image, kernel_size)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, denoised)
        mean_diff = np.mean(diff)
        print(f"Mean difference after median denoising: {mean_diff:.2f}")
        
        return denoised
    
    def _frequency_domain_grain_removal(self, image: np.ndarray, 
                                       low_freq_cutoff: float = 0.1,
                                       high_freq_cutoff: float = 0.8) -> np.ndarray:
        """
        Remove grain using frequency domain filtering
        
        This method:
        1. Converts image to frequency domain
        2. Applies band-pass filter to remove high-frequency grain
        3. Converts back to spatial domain
        
        Args:
            image: Input image
            low_freq_cutoff: Low frequency cutoff (0.0-1.0)
            high_freq_cutoff: High frequency cutoff (0.0-1.0)
            
        Returns:
            numpy.ndarray: Grain-removed image
        """
        print(f"Applying frequency domain grain removal with low_cutoff={low_freq_cutoff}, high_cutoff={high_freq_cutoff}")
        
        # Convert to float for FFT
        img_float = image.astype(np.float32) / 255.0
        
        # Apply FFT
        f_transform = np.fft.fft2(img_float)
        f_shift = np.fft.fftshift(f_transform)
        
        # Create band-pass filter
        rows, cols = img_float.shape
        crow, ccol = rows // 2, cols // 2
        
        # Create circular mask
        mask = np.zeros((rows, cols), np.float32)
        y, x = np.ogrid[:rows, :cols]
        mask_area = (x - ccol) ** 2 + (y - crow) ** 2 <= (rows * low_freq_cutoff) ** 2
        mask[mask_area] = 1
        
        # Apply high-frequency cutoff
        high_mask = np.zeros((rows, cols), np.float32)
        high_mask_area = (x - ccol) ** 2 + (y - crow) ** 2 <= (rows * high_freq_cutoff) ** 2
        high_mask[high_mask_area] = 1
        
        # Combine masks
        final_mask = mask * high_mask
        
        # Apply filter
        f_shift_filtered = f_shift * final_mask
        
        # Inverse FFT
        f_ishift = np.fft.ifftshift(f_shift_filtered)
        img_back = np.fft.ifft2(f_ishift)
        img_back = np.abs(img_back)
        
        # Convert back to uint8
        result = np.clip(img_back * 255, 0, 255).astype(np.uint8)
        
        # Calculate and print the difference
        diff = cv2.absdiff(image, result)
        mean_diff = np.mean(diff)
        print(f"Mean difference after frequency domain grain removal: {mean_diff:.2f}")
        
        return result
