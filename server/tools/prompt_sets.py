"""Tajriba uchun YOLO-World prompt to'plamlari (eval_detect.py ishlatadi)."""

EXTRA_SETS = {
    # Qisqa, CLIP'ga tanish so'zlar
    "v2": {
        "billboard": "billboard",
        "large outdoor advertisement": "billboard",
        "banner": "banner",
        "banner across the street": "banner_over_road",
        "poster on a lamp post": "sign_on_pole",
        "sign attached to a pole": "sign_on_pole",
        "rooftop sign": "rooftop",
        "sandwich board": "a_frame",
        "sidewalk sign": "a_frame",
        "pylon sign": "pole_sign",
        "shop sign": "own_signboard",
        "store signboard": "own_signboard",
        "advertisement on a bus": "vehicle_ad",
        "car with advertising wrap": "vehicle_ad",
    },
    # Minimal: har turga bitta so'z
    "v3": {
        "billboard": "billboard",
        "banner": "banner",
        "street pole sign": "sign_on_pole",
        "sandwich board": "a_frame",
        "shop sign": "own_signboard",
        "vehicle advertisement": "vehicle_ad",
    },
}
