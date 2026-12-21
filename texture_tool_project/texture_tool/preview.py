"""Computations of the light preview: shows what the normal map does to the
texture while the light is moved with the mouse (drawn by gui.py)."""

import cv2
import numpy as np

from .maps import ambient_occlusion, to_uint8_gray

MAIN_SIZE = 512        # longest side of the main area (pixels)
LIGHT_Z = 0.6          # fixed height of the light (z > 0: the light is above the surface)
AMBIENT = 0.15         # so that shadowed areas do not go completely black
AO_STRENGTH = 0.6      # how much AO darkens in the comparison (0 = none, 1 = full)


def resize_nearest(array, new_h, new_w):
    """Resize an image with nearest-neighbor sampling. Used only for display;
    the saved outputs keep their original size."""
    return cv2.resize(array, (new_w, new_h), interpolation=cv2.INTER_NEAREST)


def decode_normal_map(normal_rgb):
    """Turn normal map colors back into unit vectors:
    n = color / 255 * 2 - 1, then normalized to length 1."""
    n = normal_rgb.astype(np.float64) / 255.0 * 2.0 - 1.0
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def light_direction(mouse_x, mouse_y, center_x, center_y, radius):
    """Compute a light direction vector from the mouse position.

    With the mouse at the center the light comes from straight above
    (0, 0, z). As the mouse moves away the x/y components grow and the light
    tilts toward horizontal. On screen y grows downward, so the sign of dy is
    flipped (in a normal map Y points up).
    """
    dx = (mouse_x - center_x) / radius
    dy = -(mouse_y - center_y) / radius
    v = np.array([dx, dy, LIGHT_Z], dtype=np.float64)
    return v / np.linalg.norm(v)


def shade(color_01, normals, light):
    """Apply Lambert lighting: brightness = max(0, n . L).

    normals (H, W, 3) @ light (3,) -> the dot product for every pixel is
    computed with a single matrix operation; there is no pixel loop.
    """
    lambert = np.clip(normals @ light, 0.0, None)
    brightness = AMBIENT + (1.0 - AMBIENT) * lambert
    return np.clip(color_01 * brightness[..., np.newaxis], 0.0, 1.0)


def compare(data, light):
    """Produce two images under the same light, because the contribution of the
    maps only becomes clear side by side.

    plain : every pixel's normal is taken as flat (0, 0, 1), as if there were
            no height or normal map. When the light moves, the whole texture
            brightens or darkens equally; there is no sense of relief.
    mapped: Lambert lighting with the normals from the normal map, plus the
            ambient occlusion (AO) derived from the height map to darken pits.
    """
    plain = shade(data["color"], data["flat_normals"], light)
    ao_factor = 1.0 - AO_STRENGTH * (1.0 - data["ao"])
    mapped = shade(data["color"], data["normals"], light) * ao_factor[..., np.newaxis]
    return plain, mapped


def build_preview_data(rgb, height, normal_rgb):
    """Prepare once the arrays that are reused in every preview frame
    (texture, normals and height scaled down to display size)."""
    h, w = height.shape
    scale = MAIN_SIZE / max(h, w)
    dh, dw = max(1, round(h * scale)), max(1, round(w * scale))

    rgb = np.asarray(rgb)
    if rgb.ndim == 2:
        rgb = np.stack([rgb] * 3, axis=-1)
    height_rgb = np.stack([to_uint8_gray(height)] * 3, axis=-1)
    flat_normals = np.zeros((dh, dw, 3))
    flat_normals[..., 2] = 1.0
    return {
        "size": (dw, dh),
        "color": resize_nearest(rgb[..., :3], dh, dw).astype(np.float64) / 255.0,
        "normals": decode_normal_map(resize_nearest(normal_rgb, dh, dw)),
        "flat_normals": flat_normals,
        "ao": resize_nearest(ambient_occlusion(height), dh, dw),
        "normal_rgb": normal_rgb,
        "height_rgb": height_rgb,
    }
