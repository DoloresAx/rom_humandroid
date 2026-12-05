import math
import os
import zipfile


def _dxf_header() -> str:
    return """  0
SECTION
  2
HEADER
  9
$ACADVER
  1
AC1015
  0
ENDSEC
  0
SECTION
  2
TABLES
  0
TABLE
  2
LAYER
  70
4
  0
LAYER
  2
OUTLINE
  70
0
  62
1
  6
CONTINUOUS
  0
LAYER
  2
CUTOUTS
  70
0
  62
5
  6
CONTINUOUS
  0
LAYER
  2
HOLES_M2
  70
0
  62
3
  6
CONTINUOUS
  0
LAYER
  2
HORN_CENTER
  70
0
  62
4
  6
CONTINUOUS
  0
ENDTAB
  0
ENDSEC
  0
SECTION
  2
ENTITIES
"""


def _dxf_footer() -> str:
    return """  0
ENDSEC
  0
EOF
"""


class DxfBuilder:
    def __init__(self):
        self.entities = []

    def add_line(self, x1: float, y1: float, x2: float, y2: float, layer: str = "OUTLINE"):
        self.entities.append(
            f"  0\nLINE\n  8\n{layer}\n 10\n{x1:.4f}\n 20\n{y1:.4f}\n 30\n0.0\n"
            f" 11\n{x2:.4f}\n 21\n{y2:.4f}\n 31\n0.0"
        )

    def add_circle(self, cx: float, cy: float, radius: float, layer: str = "HOLES_M2"):
        self.entities.append(
            f"  0\nCIRCLE\n  8\n{layer}\n 10\n{cx:.4f}\n 20\n{cy:.4f}\n 30\n0.0\n"
            f" 40\n{radius:.4f}"
        )

    def add_arc(
        self,
        cx: float,
        cy: float,
        radius: float,
        start_deg: float,
        end_deg: float,
        layer: str = "OUTLINE",
    ):
        self.entities.append(
            f"  0\nARC\n  8\n{layer}\n 10\n{cx:.4f}\n 20\n{cy:.4f}\n 30\n0.0\n"
            f" 40\n{radius:.4f}\n 50\n{start_deg:.4f}\n 51\n{end_deg:.4f}"
        )

    def draw_rounded_rect(
        self, x: float, y: float, width: float, height: float, radius: float, layer: str = "OUTLINE"
    ):
        r = max(0.0, min(radius, width / 2.0, height / 2.0))
        if r == 0.0:
            self.add_line(x, y, x + width, y, layer)
            self.add_line(x + width, y, x + width, y + height, layer)
            self.add_line(x + width, y + height, x, y + height, layer)
            self.add_line(x, y + height, x, y, layer)
            return

        self.add_arc(x + r, y + r, r, 180.0, 270.0, layer)
        self.add_arc(x + width - r, y + r, r, 270.0, 360.0, layer)
        self.add_arc(x + width - r, y + height - r, r, 0.0, 90.0, layer)
        self.add_arc(x + r, y + height - r, r, 90.0, 180.0, layer)

        self.add_line(x + r, y, x + width - r, y, layer)
        self.add_line(x + width, y + r, x + width, y + height - r, layer)
        self.add_line(x + width - r, y + height, x + r, y + height, layer)
        self.add_line(x, y + height - r, x, y + r, layer)

    def draw_horn_pattern(
        self,
        cx: float,
        cy: float,
        horn_clearance_dia: float = 22.0,
        pattern_radius: float = 8.0,
        hole_dia: float = 2.1,
    ):
        self.add_circle(cx, cy, horn_clearance_dia / 2.0, "HORN_CENTER")
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            hx = cx + pattern_radius * math.cos(rad)
            hy = cy + pattern_radius * math.sin(rad)
            self.add_circle(hx, hy, hole_dia / 2.0, "HOLES_M2")

    def draw_small_bracket_pattern(
        self,
        cx: float,
        cy: float,
        spacing_x: float = 24.0,
        spacing_y: float = 38.0,
        hole_dia: float = 2.1,
        extra_m2_cols: list[float] | None = None,
    ):
        dx = spacing_x / 2.0
        dy = spacing_y / 2.0
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.add_circle(cx + sx * dx, cy + sy * dy, hole_dia / 2.0, "HOLES_M2")

        if extra_m2_cols:
            for ox in extra_m2_cols:
                for sy in (-1.0, 1.0):
                    self.add_circle(cx + ox, cy + sy * dy, hole_dia / 2.0, "HOLES_M2")

    def save(self, filepath: str):
        parent = os.path.dirname(filepath)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(_dxf_header() + "\n".join(self.entities) + "\n" + _dxf_footer())


def generate_pelvis_dxf(filepath: str, cfg: dict):
    b = DxfBuilder()
    w = cfg["pelvis_width"]
    h = cfg["pelvis_height"]
    r = cfg["pelvis_corner_radius"]
    hip_spacing = cfg["hip_roll_spacing"]
    m2_dia = cfg["m2_hole_dia"]

    b.draw_rounded_rect(0.0, 0.0, w, h, r, "OUTLINE")

    left_x = (w - hip_spacing) / 2.0
    right_x = (w + hip_spacing) / 2.0
    cy = h / 2.0
    b.draw_small_bracket_pattern(
        left_x,
        cy,
        spacing_x=cfg["bracket_spacing_x"],
        spacing_y=cfg["bracket_spacing_y"],
        hole_dia=m2_dia,
        extra_m2_cols=[-18.0, 18.0],
    )
    b.draw_small_bracket_pattern(
        right_x,
        cy,
        spacing_x=cfg["bracket_spacing_x"],
        spacing_y=cfg["bracket_spacing_y"],
        hole_dia=m2_dia,
        extra_m2_cols=[-18.0, 18.0],
    )

    if cfg.get("include_cutouts", True):
        slot_w = max(8.0, hip_spacing - 58.0)
        slot_h = max(8.0, h - 36.0)
        b.draw_rounded_rect((w - slot_w) / 2.0, (h - slot_h) / 2.0, slot_w, slot_h, 2.5, "CUTOUTS")

    b.save(filepath)


def generate_link_plate_dxf(filepath: str, cfg: dict):
    b = DxfBuilder()
    count = cfg["link_count"]
    pitch = cfg["link_pitch"]
    end_margin = cfg["link_end_margin"]
    w = cfg["link_width"]
    r = cfg["link_corner_radius"]
    plate_h = 2.0 * end_margin + pitch
    spacing_step = w + cfg["array_gap"]

    for i in range(count):
        ox = i * spacing_step
        oy = 0.0
        b.draw_rounded_rect(ox, oy, w, plate_h, r, "OUTLINE")

        cx = ox + w / 2.0
        cy_a = oy + end_margin
        cy_b = oy + end_margin + pitch

        b.draw_horn_pattern(
            cx,
            cy_a,
            horn_clearance_dia=cfg["horn_clearance_dia"],
            pattern_radius=cfg["horn_pattern_radius"],
            hole_dia=cfg["m2_hole_dia"],
        )
        b.draw_horn_pattern(
            cx,
            cy_b,
            horn_clearance_dia=cfg["horn_clearance_dia"],
            pattern_radius=cfg["horn_pattern_radius"],
            hole_dia=cfg["m2_hole_dia"],
        )

        for offset in (18.0, pitch - 18.0):
            for sx in (-1.0, 1.0):
                b.add_circle(cx + sx * 9.0, cy_a + offset, cfg["m2_hole_dia"] / 2.0, "HOLES_M2")

        if cfg.get("include_cutouts", True):
            pocket_margin = cfg["horn_clearance_dia"] / 2.0 + 10.0
            slot_w = max(6.0, w - 20.0)
            slot_h = max(6.0, pitch - 2.0 * pocket_margin)
            if slot_h > 6.0:
                b.draw_rounded_rect(
                    cx - slot_w / 2.0,
                    cy_a + pocket_margin,
                    slot_w,
                    slot_h,
                    min(2.0, slot_w / 2.0, slot_h / 2.0),
                    "CUTOUTS",
                )

    b.save(filepath)


def generate_foot_plate_dxf(filepath: str, cfg: dict):
    b = DxfBuilder()
    count = cfg["foot_count"]
    w = cfg["foot_length"]
    h = cfg["foot_width"]
    r = cfg["foot_corner_radius"]
    pad_inset_x = cfg["foot_pad_inset_x"]
    pad_inset_y = cfg["foot_pad_inset_y"]
    pad_hole_dia = cfg["foot_pad_hole_dia"]
    spacing_step = w + cfg["array_gap"]

    for i in range(count):
        ox = i * spacing_step
        oy = 0.0
        b.draw_rounded_rect(ox, oy, w, h, r, "OUTLINE")

        b.draw_small_bracket_pattern(
            ox + w / 2.0,
            oy + h / 2.0,
            spacing_x=cfg["bracket_spacing_x"],
            spacing_y=cfg["bracket_spacing_y"],
            hole_dia=cfg["m2_hole_dia"],
        )

        for px in (ox + pad_inset_x, ox + w - pad_inset_x):
            for py in (oy + pad_inset_y, oy + h - pad_inset_y):
                b.add_circle(px, py, pad_hole_dia / 2.0, "HOLES_M2")

        if cfg.get("include_cutouts", True):
            pocket_w = max(8.0, (w - 64.0) / 2.0)
            pocket_h = max(8.0, h - 42.0)
            if pocket_w >= 8.0 and pocket_h >= 8.0:
                b.draw_rounded_rect(ox + 15.0, oy + (h - pocket_h) / 2.0, pocket_w, pocket_h, 2.5, "CUTOUTS")
                b.draw_rounded_rect(
                    ox + w - 15.0 - pocket_w, oy + (h - pocket_h) / 2.0, pocket_w, pocket_h, 2.5, "CUTOUTS"
                )

    b.save(filepath)


DEFAULT_CONFIG = {
    "output_dir": "ax12a_biped_m2_single_side_dxfs",
    "array_gap": 10.0,
    "include_cutouts": True,
    # Pelvis Plate
    "pelvis_width": 140.0,
    "pelvis_height": 90.0,
    "pelvis_corner_radius": 5.0,
    "hip_roll_spacing": 80.0,
    # Thigh / Shin Link Plates
    "link_count": 4,
    "link_pitch": 110.0,
    "link_end_margin": 12.5,
    "link_width": 35.0,
    "link_corner_radius": 4.0,
    # Foot Base Plates
    "foot_count": 2,
    "foot_length": 110.0,
    "foot_width": 75.0,
    "foot_corner_radius": 6.0,
    "foot_pad_inset_x": 10.0,
    "foot_pad_inset_y": 10.0,
    "foot_pad_hole_dia": 2.1,
    # Small AX-12A bracket & M2 tolerances
    "bracket_spacing_x": 24.0,
    "bracket_spacing_y": 38.0,
    "horn_clearance_dia": 22.0,
    "horn_pattern_radius": 8.0,
    "m2_hole_dia": 2.1,
}


def export_all_dxfs(config: dict = None, zip_name: str = "ax12a_biped_m2_bracket_dxfs-v3.zip") -> list[str]:
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update(config)

    out_dir = cfg["output_dir"]
    pelvis_path = os.path.join(out_dir, "pelvis_plate.dxf")
    link_path = os.path.join(out_dir, "link_plates.dxf")
    foot_path = os.path.join(out_dir, "foot_plates.dxf")

    generate_pelvis_dxf(pelvis_path, cfg)
    generate_link_plate_dxf(link_path, cfg)
    generate_foot_plate_dxf(foot_path, cfg)

    generated_files = [pelvis_path, link_path, foot_path]

    with zipfile.ZipFile(zip_name, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in generated_files:
            zf.write(fp, arcname=os.path.basename(fp))

    return generated_files + [zip_name]


if __name__ == "__main__":
    export_all_dxfs()