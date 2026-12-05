# 8-DOF Biped Robot Design Blueprint & Technical Package
**Target Servos:** Dynamixel AX-12A (8 Units)  
**Kinematic Architecture:** 4-DOF per Leg (Hip Roll, Hip Pitch, Knee Pitch, Ankle Pitch)  
**Structure Material:** 2.0mm & 3.0mm Aluminum 6061-T6 / POM Delrin  

---
## Dynamixel AX-12A အတွက်ထုတ်ထားသော် SSB short bracket အသုံးပြုဖို့ ထည့်သွင်းစဥ်းစားရန်နှင့် dxf သည် ssb short bracket နှင် ဆက်စပ်နိုင်ရမည်။
## 1. Kinematic Layout & Dimensional Architecture

### 1.1 Structural Specifications
* **Total Height (Standing):** 318 mm
* **Pelvis Width (Hip Center-to-Center):** 110 mm
* **Thigh Link Length ($L_1$):** 110 mm (Axis to Axis)
* **Shin Link Length ($L_2$):** 110 mm (Axis to Axis)
* **Ankle Height ($L_{ankle}$):** 30 mm (Axis to Sole Bottom)
* **Foot Sole Area:** $110 \text{ mm (Length)} \times 70 \text{ mm (Width)}$
* **Estimated Mass Distribution:**
  * Motors (8x AX-12A @ 54.6g): 436.8 g
  * CNC Plates & Brackets: 280 g
  * Controller + IMU + Power PCB: 85 g
  * 3S 1000mAh LiPo Battery: 95 g
  * **Total Mass ($M$):** $\approx 896.8\text{ g}$

### 1.2 Coordinate System Definition (per Leg)
* **$X$-axis:** Forward / Backward Motion
* **$Y$-axis:** Left / Right Lateral Motion (Lateral Balance)
* **$Z$-axis:** Vertical Height Adjustment

---

## 2. DXF / CNC Cutting Plate Blueprint Specifications

Below are the 2D CAD vector specifications for CNC/Laser cutting. All hole dimensions account for laser kerf and standard mechanical fasteners.

```
================================================================================
PART A: PELVIS / MAIN BODY PLATE (Qty: 1)
Material: 3.0mm Aluminum 6061-T6
Outer Dimensions: 140.0 mm x 90.0 mm
--------------------------------------------------------------------------------
Hole Pattern Details:
 - Center Pocket: 50.0 mm x 30.0 mm (Wiring & Battery Routing)
 - MCU / IMU Mount: 4x M3 Holes (30.5 mm x 30.5 mm Grid)
 - Left/Right Hip Roll Servos: 2x AX-12A Bottom Bracket Mount Pattern
   (M2.6 Drill Holes at 24.0 mm x 38.0 mm Spacing)
================================================================================

PART B: THIGH LINK PLATE - UPPER LEG (Qty: 4 - 2 Left, 2 Right Outer/Inner)
Material: 2.0mm Aluminum 6061-T6 (With Weight-Reduction Lightening Slots)
Outer Dimensions: 136.0 mm x 36.0 mm
--------------------------------------------------------------------------------
Hole Pattern Details:
 - Top Axis: AX-12A Main Horn Mounting Pattern
   - Center Hole: Ø 22.0 mm Clearance
   - Pitch Circle Diameter (PCD): Ø 21.0 mm
   - Bolt Pattern: 4x Ø 2.6 mm Holes at 90° intervals
 - Bottom Axis: AX-12A Rear Free-Horn Bracket Hole Pattern
   - Center Hole: Ø 8.0 mm (Bearing Pocket / Axis Pin)
   - Mounting Holes: 4x Ø 2.6 mm
 - Center Section: 2x Oval Lightening Slots (25.0 mm x 15.0 mm)
 - Center-to-Center Distance (Top Axis to Bottom Axis): Exactly 110.0 mm

================================================================================
PART C: SHIN LINK PLATE - LOWER LEG (Qty: 4 - 2 Left, 2 Right Outer/Inner)
Material: 2.0mm Aluminum 6061-T6
Outer Dimensions: 136.0 mm x 36.0 mm
--------------------------------------------------------------------------------
Hole Pattern Details:
 - Identical pitch geometry to Part B (110.0 mm Center-to-Center)
 - Top Axis: AX-12A Knee Servo Frame Mount
 - Bottom Axis: AX-12A Ankle Servo Frame Mount

================================================================================
PART D: FOOT BASE PLATE (Qty: 2)
Material: 3.0mm Aluminum or 4.0mm POM Delrin
Outer Dimensions: 110.0 mm x 70.0 mm
--------------------------------------------------------------------------------
Hole Pattern Details:
 - Ankle Servo Bracket Holes: M2.6 Screws (24.0 mm x 38.0 mm)
 - Corner Rubber Dampener Mounts: 4x M3 Holes at (100.0 mm x 60.0 mm Centers)
 - Beveled bottom edges (R=15mm) on front/rear for smooth heel-strike & toe-off.
================================================================================
```

---

## 3. Mathematical Model: Inverse Kinematics (IK)

To position the foot at target coordinates $(x, y, z)$ relative to the hip joint, compute the 4 joint angles ($\theta_1$ to $\theta_4$):

### 3.1 Sagittal Plane (X-Z Axis IK for Hip Pitch, Knee Pitch, Ankle Pitch)
Let $L_1 = 110\text{ mm}$, $L_2 = 110\text{ mm}$, and effective planar distance $D = \sqrt{x^2 + z^2}$.

1. **Knee Pitch Angle ($\theta_3$):**
   $$\cos(\alpha) = \frac{L_1^2 + L_2^2 - D^2}{2 L_1 L_2}$$
   $$\theta_3 = \pi - \arccos\left(\text{clamp}(\cos(\alpha), -1.0, 1.0)\right)$$

2. **Hip Pitch Angle ($\theta_2$):**
   $$\gamma = \arctan2(x, -z)$$
   $$\beta = \arccos\left(\frac{L_1^2 + D^2 - L_2^2}{2 L_1 D}\right)$$
   $$\theta_2 = \gamma + \beta$$

3. **Ankle Pitch Angle ($\theta_4$):**
   To keep the foot parallel to the ground:
   $$\theta_4 = -(\theta_2 + \theta_3)$$

### 3.2 Lateral Plane (Y-Z Axis IK for Hip Roll)
To balance weight laterally:
$$\theta_1 = \arctan2(y, -z)$$

---

## 4. Hardware Wiring & Communication Architecture

```text
 [ 12V High-Current Power Supply / 3S LiPo (11.1V - 12.6V) ]
                           |
               +-----------+-----------+
               |                       |
       [ Main 12V Bus ]         [ 5V Buck Regulator ]
               |                       |
               |                 [ Microcontroller ]
               |               (ESP32 / STM32 / Arduino)
               |                       |
               +----------+------------+
                          |
             [ 3-Pin Bus Serial Level Shifter ]
               (TTL Half-Duplex Buffer 74HC126)
                          |
     +--------------------+--------------------+
     | Daisy Chain Line 1                      | Daisy Chain Line 2
  [Motor 1: Left Hip Roll]                   [Motor 5: Right Hip Roll]
     |                                         |
  [Motor 2: Left Hip Pitch]                  [Motor 6: Right Hip Pitch]
     |                                         |
  [Motor 3: Left Knee Pitch]                 [Motor 7: Right Knee Pitch]
     |                                         |
  [Motor 4: Left Ankle Pitch]                [Motor 8: Right Ankle Pitch]
```

* **Default Baud Rate:** `1,000,000 bps` (1 Mbps)
* **Dynamixel IDs Configuration:**
  * Left Leg: ID `1` (Hip Roll), ID `2` (Hip Pitch), ID `3` (Knee Pitch), ID `4` (Ankle Pitch)
  * Right Leg: ID `5` (Hip Roll), ID `6` (Hip Pitch), ID `7` (Knee Pitch), ID `8` (Ankle Pitch)

---

## 5. Control Software Implementation (Python / Dynamixel SDK)

The following Python script uses inverse kinematics and Dynamixel SDK `GroupSyncWrite` to perform coordinated sinusoidal walking steps across all 8 motors.

```python
#!/usr/bin/env python3
"""
8-DOF AX-12A Biped Robot Motion Controller
Uses Dynamixel SDK (Protocol 1.0) with SyncWrite for Synchronized Trajectory execution.
"""

import math
import time
from dynamixel_sdk import *  # Dynamixel SDK library

# --- Configuration Constants ---
MY_DXL = 'AX-12A'
BAUDRATE = 1000000
DEVICENAME = '/dev/ttyUSB0'  # Adjust for your OS (e.g., 'COM3' on Windows)
PROTOCOL_VERSION = 1.0

# Register Addresses for AX-12A
ADDR_MX_TORQUE_ENABLE = 24
ADDR_MX_GOAL_POSITION = 30
ADDR_MX_MOVING_SPEED = 32

LEN_MX_GOAL_POSITION = 2
LEN_MX_MOVING_SPEED = 2

# Joint IDs
LEFT_LEG_IDS = [1, 2, 3, 4]   # Roll, HipPitch, Knee, Ankle
RIGHT_LEG_IDS = [5, 6, 7, 8]  # Roll, HipPitch, Knee, Ankle
ALL_SERVO_IDS = LEFT_LEG_IDS + RIGHT_LEG_IDS

# Geometry Constants (mm)
L1 = 110.0
L2 = 110.0

# Dynamixel AX-12A Conversion: 0 to 1023 -> 0 to 300 degrees (Center 512 = 150 deg)
AX_CENTER = 512
AX_POS_PER_RAD = 1023.0 / math.radians(300.0)

def rad_to_ax(rad_value, offset=0):
    """Converts radians to AX-12A position ticks (0 - 1023)."""
    val = int(AX_CENTER + (rad_value + offset) * AX_POS_PER_RAD)
    return max(0, min(1023, val))

def solve_leg_ik(x, y, z):
    """Calculates IK angles for 4-DOF leg (Roll, HipPitch, KneePitch, AnklePitch)."""
    # 1. Roll Angle
    theta_roll = math.atan2(y, -z)
    
    # Planar Z distance after Roll correction
    z_planar = -math.sqrt(y**2 + z**2)
    
    # 2. Planar IK (X-Z)
    D = math.sqrt(x**2 + z_planar**2)
    D = min(D, L1 + L2 - 0.001)  # Reach limit safeguard
    
    cos_alpha = (L1**2 + L2**2 - D**2) / (2 * L1 * L2)
    cos_alpha = max(-1.0, min(1.0, cos_alpha))
    theta_knee = math.pi - math.acos(cos_alpha)
    
    gamma = math.atan2(x, -z_planar)
    cos_beta = (L1**2 + D**2 - L2**2) / (2 * L1 * D)
    cos_beta = max(-1.0, min(1.0, cos_beta))
    theta_hip = gamma + math.acos(cos_beta)
    
    # 3. Ankle Pitch to keep foot parallel to ground
    theta_ankle = -(theta_hip - theta_knee)
    
    return theta_roll, theta_hip, theta_knee, theta_ankle

def main():
    # Initialize PortHandler and PacketHandler
    portHandler = PortHandler(DEVICENAME)
    packetHandler = PacketHandler(PROTOCOL_VERSION)
    groupSyncWritePos = GroupSyncWrite(portHandler, packetHandler, ADDR_MX_GOAL_POSITION, LEN_MX_GOAL_POSITION)

    if not portHandler.openPort() or not portHandler.setBaudRate(BAUDRATE):
        print("Failed to open port or set baudrate.")
        return

    # Enable Torque for all motors
    for dxl_id in ALL_SERVO_IDS:
        packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_MX_TORQUE_ENABLE, 1)

    print("Biped Kinematic Controller Initialized successfully.")

    try:
        t = 0.0
        while True:
            # Trajectory Parameters
            cycle_time = 1.5  # Seconds per stride cycle
            freq = 2 * math.pi / cycle_time
            
            # Walking trajectory generator (Sinusoidal Gait)
            stride_x = 25.0 * math.sin(freq * t)
            step_z_left = -190.0 + max(0.0, 15.0 * math.sin(freq * t))
            step_z_right = -190.0 + max(0.0, -15.0 * math.sin(freq * t))
            roll_sway = 8.0 * math.sin(freq * t)

            # Solve IK for Left and Right legs
            l_roll, l_hip, l_knee, l_ankle = solve_leg_ik(stride_x, roll_sway, step_z_left)
            r_roll, r_hip, r_knee, r_ankle = solve_leg_ik(-stride_x, roll_sway, step_z_right)

            # Map angles to Dynamixel Pos Ticks
            pos_dict = {
                1: rad_to_ax(l_roll),
                2: rad_to_ax(-l_hip),
                3: rad_to_ax(l_knee),
                4: rad_to_ax(l_ankle),
                5: rad_to_ax(r_roll),
                6: rad_to_ax(r_hip),
                7: rad_to_ax(-r_knee),
                8: rad_to_ax(-r_ankle)
            }

            # Send commands via SyncWrite
            groupSyncWritePos.clearParam()
            for dxl_id, pos in pos_dict.items():
                param_goal_position = [DXL_LOBYTE(pos), DXL_HIBYTE(pos)]
                groupSyncWritePos.addParam(dxl_id, param_goal_position)
            
            groupSyncWritePos.txPacket()
            
            t += 0.02
            time.sleep(0.02)

    except KeyboardInterrupt:
        print("\nStopping Biped Robot...")
        # Disable Torque
        for dxl_id in ALL_SERVO_IDS:
            packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_MX_TORQUE_ENABLE, 0)
        portHandler.closePort()

if __name__ == '__main__':
    main()
```
