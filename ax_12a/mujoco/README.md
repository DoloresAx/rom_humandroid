# MuJoCo model

`bioloid-half.xml` is a MuJoCo-native starting model based on the leg links and
joint layout in `../urdf/bioloid-half.urdf`. It adds a floating base, ground
contact, primitive collision shapes, and position actuators for its eight
revolute joints.

The URDF does not specify link masses/inertias or collision geometry. The MJCF
therefore uses estimated masses and simplified primitive shapes; actuator force
limits are also approximate. Validate these against the physical robot before
using simulation results for hardware control. The original Collada meshes are
not referenced because MuJoCo does not load `.dae` files directly.

Load the model with the MuJoCo Python package:

```python
import mujoco

model = mujoco.MjModel.from_xml_path("ax_12a/mujoco/bioloid-half.xml")
data = mujoco.MjData(model)
mujoco.mj_step(model, data)
```

The model provides physics and actuators, not an RL environment or reward
function. Those depend on the training objective (for example, standing or
walking).

## Standing PPO example

Create an isolated Python environment, install the training dependencies, and
run the PPO example from the repository root:

```bash
python3 -m venv ax_12a/mujoco/.venv
source ax_12a/mujoco/.venv/bin/activate
python -m pip install -r ax_12a/mujoco/requirements.txt
python ax_12a/mujoco/train_stand.py --steps 500000
```

The script randomizes the initial pose slightly and rewards an upright base
near the starting height while penalizing drift and excessive movement. The
trained policy is saved under `ax_12a/mujoco/runs/standing/`. Add `--render`
to open the MuJoCo viewer while training; rendering slows training down.
