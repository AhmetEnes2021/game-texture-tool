"""Basic image processing steps, built on OpenCV (cv2).

Every function takes an array and returns a new array (the input is not
modified). Results are float64 unless stated otherwise.
"""

import cv2
import numpy as np


def to_grayscale(rgb):
    """Convert an RGB image to a single gray channel (float, 0-255):
    0.299 R + 0.587 G + 0.114 B, because the eye is most sensitive to green."""
    rgb = np.asarray(rgb)
    if rgb.ndim == 2:                      # already gray
        return rgb.astype(np.float64)
    # float32: cvtColor does not accept float64; an alpha channel, if any, is ignored
    return cv2.cvtColor(rgb[..., :3].astype(np.float32), cv2.COLOR_RGB2GRAY).astype(np.float64)


def _gray_levels(gray):
    """Round brightness values to whole levels 0-255 (uint8)."""
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def histogram(gray):
    """Count how many pixels have each brightness value from 0 to 255."""
    return cv2.calcHist([_gray_levels(gray)], [0], None, [256], [0, 256]).ravel()


def equalize_histogram(gray):
    """Spread brightness values that are squeezed into a narrow range over
    0-255 (using the cumulative histogram), so height differences stand out."""
    return cv2.equalizeHist(_gray_levels(gray)).astype(np.float64)


def normalize_01(array):
    """Scale an array so that its smallest value is 0 and its largest is 1
    (a constant array gives zeros)."""
    return cv2.normalize(np.asarray(array, dtype=np.float64), None, 0.0, 1.0, cv2.NORM_MINMAX)


def _filter(image, radius, tile, function):
    """Apply an OpenCV filter whose kernel reaches `radius` pixels outside the image.

    tile=False: OpenCV mirrors the border itself (BORDER_REFLECT_101, its default).
    tile=True : what runs past the right edge comes from the left, so no seam
                shows when the texture is repeated. The OpenCV filters do not
                support BORDER_WRAP, so we pad first and cut the border off after.
    """
    image = np.asarray(image, dtype=np.float64)
    if not tile:
        return function(image)
    r = radius
    padded = cv2.copyMakeBorder(image, r, r, r, r, cv2.BORDER_WRAP)
    return function(padded)[r:-r, r:-r]


def gaussian_radius(sigma):
    """Kernel radius 3*sigma: 99.7% of the Gaussian curve lies in that range."""
    return max(1, int(np.ceil(3 * sigma)))


# From this sigma on the FFT is faster than cv2.GaussianBlur (measured at 512 and 1024).
FFT_MIN_SIGMA = 10


def _blur_rows_fft(image, sigma, tile):
    """Blur every row through the Fourier transform: convolution in the image is
    multiplication of the spectra, so the cost hardly depends on the kernel size.

    The FFT treats a row as a ring. The rows are padded first, so what wraps
    around falls on the border that is cut off."""
    r, width = gaussian_radius(sigma), image.shape[1]
    padded = cv2.copyMakeBorder(image, 0, 0, r, r, cv2.BORDER_WRAP if tile else cv2.BORDER_REFLECT_101)
    kernel = cv2.getGaussianKernel(2 * r + 1, sigma).ravel()
    length = cv2.getOptimalDFTSize(padded.shape[1])       # a length for which the FFT is fast
    blurred = np.fft.irfft(np.fft.rfft(padded, length) * np.fft.rfft(kernel, length), length)
    return blurred[:, 2 * r:2 * r + width]                # r from the padding + r from the kernel


def gaussian_blur(image, sigma, tile=False):
    """Blur an image with a Gaussian (sigma <= 0: no blur). A wide blur goes
    through the FFT: rows first, then columns (the Gaussian is separable). Both
    ways give the same result (difference ~1e-13)."""
    if sigma <= 0:
        return np.array(image, dtype=np.float64)
    if sigma >= FFT_MIN_SIGMA:
        rows = _blur_rows_fft(np.asarray(image, dtype=np.float64), sigma, tile)
        return _blur_rows_fft(rows.T, sigma, tile).T
    r = gaussian_radius(sigma)
    return _filter(image, r, tile, lambda a: cv2.GaussianBlur(a, (2 * r + 1, 2 * r + 1), sigma))


def high_pass(image, sigma, tile=False):
    """Remove large-scale brightness changes (lighting, shadow gradient) and
    keep the small-scale texture: the wide blur is the "slowly varying light",
    it is subtracted and the mean is added back to re-center the values."""
    return image - gaussian_blur(image, sigma, tile) + np.mean(image)


def sobel(image, tile=False):
    """Compute the horizontal (gx = right - left) and vertical (gy = top - bottom)
    derivative at every pixel.

    In OpenCV y is positive downward; in OpenGL/Unity normal maps the Y axis
    points up, so the sign of gy is flipped."""
    gx = _filter(image, 1, tile, lambda a: cv2.Sobel(a, cv2.CV_64F, 1, 0, ksize=3))
    gy = _filter(image, 1, tile, lambda a: cv2.Sobel(a, cv2.CV_64F, 0, 1, ksize=3))
    return gx, -gy
