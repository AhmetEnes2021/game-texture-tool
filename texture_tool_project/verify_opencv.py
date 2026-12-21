"""Verification: compares the OpenCV-based operations of the tool against the
same algorithms written by hand with NumPy.

The tool itself uses OpenCV (texture_tool/operations.py). The versions in this
file show how each algorithm works and answer "is the result correct?" with an
independent implementation. They are not used by the tool.

Run (from the texture_tool_project folder):  python verify_opencv.py
Output: 1) accuracy table (largest difference), 2) speed table (NumPy vs OpenCV).

Padding note: NumPy's 'reflect' mode = OpenCV's BORDER_REFLECT_101 (mirrored
without repeating the edge pixel), 'wrap' mode = BORDER_WRAP.
"""

import sys
import time

import cv2
import numpy as np

from texture_tool import operations as ops

RNG = np.random.default_rng(0)


# --------------------------------------------------------------------------
# The algorithms written by hand
# --------------------------------------------------------------------------

def to_grayscale(rgb):
    """Weighted sum of the channels; the weights follow the sensitivity of the eye."""
    return rgb @ np.array([0.299, 0.587, 0.114])


def equalize_histogram(gray):
    """The cumulative histogram (CDF) is used as a lookup table:
    new_value = (cdf[v] - cdf_min) / (total - cdf_min) * 255"""
    cdf = np.cumsum(np.bincount(gray.ravel(), minlength=256))
    cdf_min = cdf[cdf > 0][0]              # cumulative count of the first non-empty bin
    if cdf_min == gray.size:               # every pixel is the same: nothing to equalize
        return gray.astype(np.float64)
    return np.clip((cdf - cdf_min) / (gray.size - cdf_min) * 255.0, 0, 255)[gray]


def convolve(image, kernel, tile=False):
    """2D convolution as a "sum of shifted arrays": for every kernel cell a
    shifted copy of the image is multiplied by that cell's weight and added up.
    The loop runs over the kernel cells only, not over the pixels.

    The kernel is not flipped (strictly speaking this is correlation; OpenCV's
    filter2D works the same way). Its dimensions must be odd (center pixel)."""
    kh, kw = kernel.shape
    h, w = image.shape
    padded = np.pad(image, ((kh // 2, kh // 2), (kw // 2, kw // 2)), mode="wrap" if tile else "reflect")
    result = np.zeros((h, w))
    for i in range(kh):
        for j in range(kw):
            result += kernel[i, j] * padded[i:i + h, j:j + w]
    return result


def gaussian_kernel_1d(sigma):
    """g(x) = exp(-x^2 / (2 sigma^2)) with radius 3*sigma, divided by its sum so
    that blurring does not change the average brightness."""
    radius = ops.gaussian_radius(sigma)
    x = np.arange(-radius, radius + 1)
    g = np.exp(-(x ** 2) / (2 * sigma ** 2))
    return g / g.sum()


def gaussian_kernel_2d(sigma):
    """The outer product of the 1D kernel with itself."""
    g = gaussian_kernel_1d(sigma)
    return np.outer(g, g)


def gaussian_blur(image, sigma, tile=False):
    """The Gaussian is separable: rows (1 x k) first, then columns (k x 1) gives
    the same result as the k x k kernel, with 2k operations instead of k*k."""
    g = gaussian_kernel_1d(sigma)
    return convolve(convolve(image, g[np.newaxis, :], tile), g[:, np.newaxis], tile)


# gx = right - left, gy = top - bottom (Y grows upward, as in OpenGL normal maps)
SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
SOBEL_Y = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]])


def sobel(image, tile=False):
    """A difference (derivative) combined with 1-2-1 smoothing, robust to noise."""
    return convolve(image, SOBEL_X, tile), convolve(image, SOBEL_Y, tile)


# --------------------------------------------------------------------------
# Comparisons: each returns (name, largest_difference, tolerance, note)
# --------------------------------------------------------------------------

def _image(size=256):
    return RNG.random((size, size)) * 255.0


def _difference(a, b):
    return np.abs(np.asarray(a) - np.asarray(b)).max()


def compare_grayscale():
    rgb = RNG.random((256, 256, 3)) * 255
    # OpenCV computes in float32 precision
    return "Grayscale", _difference(to_grayscale(rgb), ops.to_grayscale(rgb)), 1e-3, "cvtColor RGB2GRAY (float32)"


def compare_convolution():
    g = _image()
    largest = max(_difference(convolve(g, kernel), cv2.filter2D(g, cv2.CV_64F, kernel))
                  for kernel in (np.ones((3, 3)) / 9, RNG.random((5, 3)), RNG.random((7, 7))))
    return "Convolution (reflect)", largest, 1e-9, "filter2D, 3 different kernels"


def compare_gaussian():
    g = _image()
    largest = max(_difference(gaussian_blur(g, sigma, tile), ops.gaussian_blur(g, sigma, tile))
                  for sigma in (1.0, 4.0, 12.0) for tile in (False, True))
    return "Gaussian blur", largest, 1e-9, "GaussianBlur; FFT for sigma >= 10"


def compare_sobel():
    g = _image()
    largest = max(_difference(sobel(g, tile), ops.sobel(g, tile)) for tile in (False, True))
    return "Sobel (gx, gy)", largest, 1e-9, "Sobel ksize=3, gy sign flipped (Y up)"


def compare_histogram():
    # A narrow-range (low-contrast) image: the case where equalization helps
    g = RNG.normal(120, 15, size=(256, 256)).clip(0, 255).astype(np.uint8)
    # OpenCV rounds to whole gray levels, so a difference below 1 level is expected
    return ("Histogram equalization", _difference(equalize_histogram(g), ops.equalize_histogram(g)), 1.0,
            "equalizeHist (rounding difference <= 1)")


COMPARISONS = [compare_grayscale, compare_convolution, compare_gaussian, compare_sobel,
               compare_histogram]


# --------------------------------------------------------------------------
# Speed measurement
# --------------------------------------------------------------------------

def time_it(function, repeat=3):
    """Run a function several times and return the shortest time (ms).
    The shortest time minimizes the effect of other work running in the background."""
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter()
        function()
        best = min(best, time.perf_counter() - t)
    return best * 1000.0


def speed_table(sizes=(512, 1024)):
    rows = []
    for size in sizes:
        g = _image(size)
        g8 = g.astype(np.uint8)
        wide = size / 16                              # the sigma used for lighting removal
        cases = [
            ("Gaussian sigma=4", lambda: gaussian_blur(g, 4.0), lambda: ops.gaussian_blur(g, 4.0)),
            (f"Gaussian sigma={wide:g}", lambda: gaussian_blur(g, wide), lambda: ops.gaussian_blur(g, wide)),
            ("Sobel (gx + gy)", lambda: sobel(g), lambda: ops.sobel(g)),
            ("Histogram equalization", lambda: equalize_histogram(g8), lambda: ops.equalize_histogram(g8)),
        ]
        for name, by_hand, opencv in cases:
            t_numpy, t_ocv = time_it(by_hand), time_it(opencv)
            rows.append((f"{size}x{size}", name, t_numpy, t_ocv, t_numpy / max(t_ocv, 1e-6)))
    return rows


# --------------------------------------------------------------------------
# Test for pytest, and the console output
# --------------------------------------------------------------------------

def test_opencv_matches_numpy():
    for comparison in COMPARISONS:
        name, difference, tolerance, _ = comparison()
        assert difference <= tolerance, f"{name}: difference {difference} > {tolerance}"


def main():
    print(f"OpenCV {cv2.__version__} against hand-written NumPy (256x256 random images)\n")
    print(f"{'Operation':<26}{'Largest diff':>15}{'Tolerance':>11}   Result  Note")
    print("-" * 100)
    failed = 0
    for comparison in COMPARISONS:
        name, difference, tolerance, note = comparison()
        ok = difference <= tolerance
        failed += not ok
        print(f"{name:<26}{difference:>15.2e}{tolerance:>11.0e}   {'PASS' if ok else 'FAIL':<7} {note}")

    print("\nSpeed comparison (best of 3 runs, milliseconds)\n")
    print(f"{'Size':<11}{'Operation':<26}{'NumPy':>11}{'OpenCV':>10}{'Ratio':>9}")
    print("-" * 67)
    for size, name, t_numpy, t_ocv, ratio in speed_table():
        print(f"{size:<11}{name:<26}{t_numpy:>8.1f} ms{t_ocv:>7.1f} ms{ratio:>8.2f}x")
    print("\nRatio = NumPy time / OpenCV time. OpenCV is C++ with SIMD; the tool computes")
    print("a wide Gaussian (sigma >= 10) through the FFT.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
