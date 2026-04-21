"""
Nova S3 Pro — Tạo vỏ hộp 3D in
========================================
Kích thước PCB ước tính: 90 x 65 mm
Vỏ gồm 2 phần: BOTTOM (thân) + TOP (nắp)
Output: nova_s3_bottom.stl, nova_s3_top.stl

Yêu cầu: pip install trimesh manifold3d numpy-stl
"""

import trimesh
import numpy as np
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ─── THÔNG SỐ (mm) ─────────────────────────────────────────────
PCB_W   = 90.0   # chiều rộng PCB (X)
PCB_D   = 65.0   # chiều sâu  PCB (Y)
PCB_H   = 1.6    # độ dày PCB
COMP_H  = 18.0   # chiều cao linh kiện cao nhất (tụ 1000uF ~15mm, đầu cắm OBD ~12mm)
WALL    = 2.5    # độ dày thành vỏ
FLOOR   = 2.0    # độ dày sàn
LIP     = 2.5    # chiều cao viền nắp (snap fit)
STANDOFF_H = 5.0 # chiều cao chân đỡ PCB từ sàn
STANDOFF_D = 5.0 # đường kính chân đỡ PCB (ngoài)
HOLE_D  = 2.4    # lỗ vít M2.5

# Outer box của phần thân
OW = PCB_W + 2*WALL   # 95.0 mm
OD = PCB_D + 2*WALL   # 70.0 mm
OH = FLOOR + STANDOFF_H + PCB_H + COMP_H + 2.0  # ~28.6 mm ≈ 29 mm

# PCB offset trong vỏ
PCB_X0 = WALL
PCB_Y0 = WALL
PCB_Z0 = FLOOR + STANDOFF_H

# Chân đỡ PCB (4 góc) — offset 4mm vào trong từ mép PCB
BOSS_INSET = 5.0
boss_positions = [
    (PCB_X0 + BOSS_INSET,            PCB_Y0 + BOSS_INSET),
    (PCB_X0 + PCB_W - BOSS_INSET,    PCB_Y0 + BOSS_INSET),
    (PCB_X0 + BOSS_INSET,            PCB_Y0 + PCB_D - BOSS_INSET),
    (PCB_X0 + PCB_W - BOSS_INSET,    PCB_Y0 + PCB_D - BOSS_INSET),
]

# ─── OBD2 CUTOUT (phía trước, giữa) ───────────────────────────
# Jack OBD2 male type A: ~38mm wide × 22mm tall
OBD_W   = 39.0
OBD_H   = 23.0
OBD_X   = (OW - OBD_W) / 2
OBD_Z   = FLOOR + STANDOFF_H + PCB_H   # flush với mặt PCB

# ─── USB-C CUTOUT (cạnh phải, giữa dài) ──────────────────────
# USB-C: ~10mm wide × 4mm tall  (cộng dung sai hàn = 12×5.5)
USB_W   = 12.0
USB_H   = 5.5
USB_Y   = (OD - USB_W) / 2
USB_Z   = FLOOR + STANDOFF_H + PCB_H - 1.0

# ─── LED WINDOWS (cạnh phải, 2 lỗ tròn Ø4mm) ─────────────────
LED1_Y  = OD * 0.3
LED2_Y  = OD * 0.5
LED_Z   = FLOOR + STANDOFF_H + PCB_H + 3.0

print("=" * 52)
print("Nova S3 Pro — 3D Case Generator")
print("=" * 52)
print(f"Outer box : {OW:.1f} x {OD:.1f} x {OH:.1f} mm")
print(f"PCB fit   : {PCB_W:.1f} x {PCB_D:.1f} mm")
print(f"OBD2 slot : {OBD_W:.1f} x {OBD_H:.1f} mm (front center)")
print(f"USB  slot : {USB_W:.1f} x {USB_H:.1f} mm (right side)")
print()


def make_box(x, y, z, w, d, h):
    """Tạo hộp với góc dưới-trái-trước tại (x,y,z)."""
    b = trimesh.creation.box(extents=[w, d, h])
    b.apply_translation([x + w/2, y + d/2, z + h/2])
    return b


def make_cylinder(cx, cy, z_bot, radius, height, sections=32):
    c = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    c.apply_translation([cx, cy, z_bot + height/2])
    return c


def boolean_op(a, b, op='difference'):
    return trimesh.boolean.boolean_manifold([a, b], operation=op)


# ═══════════════════════════════════════════════
#  PHẦN 1 — BOTTOM (thân hộp)
# ═══════════════════════════════════════════════
print("Đang tạo phần BOTTOM ...")

# 1. Outer shell
outer = make_box(0, 0, 0, OW, OD, OH)

# 2. Inner cavity (khoét bên trong), để lại thành + sàn
inner = make_box(WALL, WALL, FLOOR, PCB_W, PCB_D, OH - FLOOR + 1)

bottom = boolean_op(outer, inner, 'difference')

# 3. OBD2 cutout — phía trước (Y=0)
obd2_cut = make_box(OBD_X, -1, OBD_Z, OBD_W, WALL + 2, OBD_H)
bottom = boolean_op(bottom, obd2_cut, 'difference')

# 4. USB-C cutout — cạnh phải (X = OW)
usb_cut = make_box(OW - 1, USB_Y, USB_Z, WALL + 2, USB_W, USB_H)
bottom = boolean_op(bottom, usb_cut, 'difference')

# 5. LED windows — cạnh phải
for led_y in [LED1_Y, LED2_Y]:
    led_cut = make_cylinder(OW - WALL/2, led_y, LED_Z, 2.5, WALL + 2)
    led_cut.apply_translation([0, 0, 0])
    # rotate 90° around Y for horizontal hole
    rot = trimesh.transformations.rotation_matrix(np.pi/2, [0, 1, 0])
    led_cut_h = make_box(OW - 1, led_y - 2.5, LED_Z - 2.5, WALL + 2, 5, 5)
    bottom = boolean_op(bottom, led_cut_h, 'difference')

# 6. Standoff columns (chân đỡ PCB)
for (bx, by) in boss_positions:
    boss = make_cylinder(bx, by, FLOOR, STANDOFF_D/2, STANDOFF_H + PCB_H)
    hole = make_cylinder(bx, by, FLOOR - 1, HOLE_D/2, STANDOFF_H + PCB_H + 2)
    pillar = boolean_op(boss, hole, 'difference')
    bottom = boolean_op(bottom, pillar, 'union')

# 7. Snap-fit ridge trên miệng hộp (4 sides, dày 1mm nhô lên)
snap_ridge = make_box(WALL - 1, WALL - 1, OH - 1.5,
                      PCB_W + 2, PCB_D + 2, 1.5)
snap_inner = make_box(WALL, WALL, OH - 1.6, PCB_W, PCB_D, 1.7)
snap = boolean_op(snap_ridge, snap_inner, 'difference')
bottom = boolean_op(bottom, snap, 'union')

bottom_path = os.path.join(OUT_DIR, "nova_s3_bottom.stl")
bottom.export(bottom_path)
print(f"  ✅ Saved: {bottom_path}")
print(f"  Volume  : {bottom.volume/1000:.1f} cm³")


# ═══════════════════════════════════════════════
#  PHẦN 2 — TOP (nắp đậy)
# ═══════════════════════════════════════════════
print("\nĐang tạo phần TOP ...")

LID_H = 4.0  # độ dày nắp
SNAP_H = LIP  # chiều cao vành snap-fit xuống trong

# Nắp phẳng
lid_outer = make_box(0, 0, 0, OW, OD, LID_H)

# Vành snap-fit bên trong nắp (nhô xuống)
lip_outer = make_box(WALL - 1.2, WALL - 1.2, -SNAP_H, PCB_W + 2.4, PCB_D + 2.4, SNAP_H + 0.5)
lip_inner = make_box(WALL + 0.3, WALL + 0.3, -SNAP_H - 1, PCB_W - 0.6, PCB_D - 0.6, SNAP_H + 2)
lip = boolean_op(lip_outer, lip_inner, 'difference')
top = boolean_op(lid_outer, lip, 'union')

# Lỗ thoát nhiệt dạng khe trên nắp (3 hàng)
for row in range(3):
    for col in range(6):
        slot = make_box(10 + col*13, 12 + row*16, -0.5, 8, 6, LID_H + 1)
        top = boolean_op(top, slot, 'difference')

top_path = os.path.join(OUT_DIR, "nova_s3_top.stl")
top.export(top_path)
print(f"  ✅ Saved: {top_path}")
print(f"  Volume  : {top.volume/1000:.1f} cm³")

print("\n" + "=" * 52)
print("HOÀN THÀNH! 2 file STL đã được tạo:")
print(f"  1. {bottom_path}")
print(f"  2. {top_path}")
print()
print("THÔNG SỐ IN 3D ĐỀ XUẤT:")
print("  Printer   : FDM (Ender 3, Bambu, Prusa, v.v.)")
print("  Material  : PETG (chịu nhiệt, cứng) hoặc PLA+")
print("  Layer     : 0.2 mm")
print("  Infill    : 25% (Gyroid hoặc Grid)")
print("  Walls     : 3 perimeters")
print("  Supports  : Chỉ cần cho khe OBD2 và USB")
print("  Bed temp  : PLA=60°C / PETG=80°C")
print("  Nozzle    : PLA=210°C / PETG=240°C")
print("  Bottom flat face down (không cần support nhiều)")
print("=" * 52)
