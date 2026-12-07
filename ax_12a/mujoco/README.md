# MuJoCo ရုပ်ပိုင်းဆိုင်ရာမော်ဒယ်

`bioloid-half.xml` ဖိုင်သည် `../urdf/bioloid-half.urdf` တွင် ဖော်ပြထားသော
leg link နှင့် joint အနေအထားများကို အခြေခံထားသော MuJoCo မော်ဒယ်ဖြစ်သည်။
မော်ဒယ်တွင် floating base, ground contact, အခြေခံ collision shape နှင့်
revolute joint ၈ ခုအတွက် position actuator များ ပါဝင်သည်။

URDF တွင် link mass, inertia နှင့် collision geometry မပါဝင်သောကြောင့်
ပေးထားသော MJCF model မှာ ခန့်မှန်း mass, simplified shape နှင့်
အနီးစပ် actuator force limit အသုံးပြုထားသည်။ Hardware တွင် မချိန်းမီ
လက်ရှိလက်ရှိတိုင်းတာထားသော hardware parameter များနှင့် နှိုင်းယှဉ်ပြီး
အတည်ပြုရမည်။ MuJoCo သည် `.dae` mesh ကို တိုက်ရိုက်မဖတ်နိုင်သဖြင့်
မူလ Collada mesh များကို မသုံးထားပါ။

မော်ဒယ်ကို MuJoCo Python package ဖြင့် အောက်ပါနည်းဖြင့် ဖွင့်နိုင်သည်။

```python
import mujoco

model = mujoco.MjModel.from_xml_path("ax_12a/mujoco/bioloid-half.xml")
data = mujoco.MjData(model)
mujoco.mj_step(model, data)
```

မော်ဒယ်တွင် physics နှင့် actuator ပါဝင်သော်လည်း RL environment နှင့် reward
function ကို မထည့်သွင်းထားပါ။ ထိုအချက်များကို standing, walking စသည့်
လေ့ကျင့်မှုရည်ရွယ်ချက်အလိုက် သတ်မှတ်ရသည်။

## Standing PPO လေ့ကျင့်မှု အဆင့်ဆင့်

### 1. Repository root သို့ ရောက်ရန်

Repository အပြင်မဟုတ်ဘဲ repository ပင်မ directory မှ အောက်ပါ command ကို
အရင်ဆောင်ရွက်ပါ။


### 2. သီးခြား Python environment ဖန်တီးရန်

အခြား Python package များနှင့် dependency မဆန့်တက်စေရန် virtual environment
အသစ်တစ်ခု ဖန်တီးပါ။

```bash
cd /home/mr_robot/Desktop/Git/rom_humandroid
python3 -m venv ax_12a/mujoco/.venv
source ax_12a/mujoco/.venv/bin/activate
```

Environment ကို activate ပြုလုပ်ပြီးနောက် terminal prompt အတွင်း
`(.venv)` စာသားပေါ်လာသင့်သည်။

### 3. Training package များ install လုပ်ရန်

အောက်ပါ command ဖြင့် MuJoCo, Gymnasium, NumPy, Stable-Baselines3 နှင့်
TensorBoard package များကို install လုပ်ပါ။

```bash
python -m pip install --upgrade pip
python -m pip install -r ax_12a/mujoco/requirements.txt
```

Install ပြီးဆုံးသည်ကို အောက်ပါ command ဖြင့် စစ်ဆေးနိုင်သည်။

```bash
python - <<'PY'
import gymnasium
import mujoco
import numpy
import stable_baselines3
import torch

print("Gymnasium:", gymnasium.__version__)
print("MuJoCo:", mujoco.__version__)
print("NumPy:", numpy.__version__)
print("Stable-Baselines3:", stable_baselines3.__version__)
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())
PY
```

`CUDA available: True` ပေါ်နေရင် GPU ကို အသုံးပြုနိုင်သည်။ `False`
ပေါ်နေရင် CPU ဖြင့်လည်း လေ့ကျင့်နိုင်သည်။

အထူးသတိ: Ubuntu မှာ Python 3.11.0 release candidate အသုံးပြုနေပါက
PyTorch မှ `sys.get_int_max_str_digits` ကို ရှာ၍ AttributeError ဖြစ်နိုင်သည်။
လက်ရှိ [`train_stand.py`](/home/mr_robot/Desktop/Git/rom_humandroid/ax_12a/mujoco/train_stand.py)
တွင် ထို API မရှိသည့် interpreter များအတွက် compatibility shim ထည့်ထားသည်။
သို့သော် အကြံပြုသည်မှာ ထို release candidate ကို မသုံးဘဲ final
Python 3.11 သို့မဟုတ် ယင်းအထက် stable Python ထည့်သွင်းရန် ဖြစ်သည်။

### 4. MuJoCo environment ကို ချက်ချင်းစမ်းသပ်ရန်

Training မစမီ environment reset နှင့် step တစ်ခုကို အောင်မြင်စေသည်ကို
အောက်ပါ command ဖြင့် စစ်ပါ။

```bash
python - <<'PY'
import sys

sys.path.insert(0, "ax_12a/mujoco")
from train_stand import StandEnv

env = StandEnv()
observation, info = env.reset(seed=7)
observation, reward, terminated, truncated, info = env.step(
    env.action_space.sample()
)
print("Observation shape:", observation.shape)
print("Reward:", reward)
print("Environment step info:", info)
env.close()
PY
```

Observation shape သည် `(28,)` ဖြစ်သင့်သည်။ Error ပေါ်လာပါက
မော်ဒယ်ထဲရှိ joint နှင့် actuator name များကို မပြောင်းဘဲ
အထက်တွင်ပြထားသော model load test ကို အရင်ပြန်စစ်ပါ။

#### Observation vector အတွင်းရှိ ၂၈ ခုလုံး

Observation တစ်ခုစီ၏ dtype သည် `float32` ဖြစ်ပြီး
[`train_stand.py`](/home/mr_robot/Desktop/Git/rom_humandroid/ax_12a/mujoco/train_stand.py)
တွင်အောက်ပါအစီအစဉ်ဖြင့် ဖန်တီးသည်။

| Observation index | အရေအတွက် | အဓိပ္ပါယ် |
| --- | ---: | --- |
| 0-2 | 3 | Base position `(x, y, z)` |
| 3-5 | 3 | Base၏ local `z`/up direction ကို world frame တွင်ဖော်ပြသော unit vector `(x, y, z)`; index 5 သည် up direction၏ z component ဖြစ်သည် |
| 6-11 | 6 | Free joint base velocity: linear velocity `(x, y, z)` ထို့နောက် angular velocity `(x, y, z)` |
| 12-19 | 8 | Left/right 4 joint ချင်းစီ၏ position: hip, thigh, knee နှင့် foot joint |
| 20-27 | 8 | အထက်ပါ joint ၈ ခု၏ velocity |

Joint position နှင့် velocity များ၏ အစီအစဉ်မှာ အောက်ပါ 8 ခုအတိုင်းဖြစ်သည်။

```text
left_hip_joint
left_thigh_joint
left_knee_joint
left_foot_joint
right_hip_joint
right_thigh_joint
right_knee_joint
right_foot_joint
```

စုစုပေါင်း observation အရေအတွက်ကို အောက်ပါအတိုင်းလည်း စစ်နိုင်သည်။

```text
3 base position
+ 3 base up vector
+ 6 base velocity
+ 8 joint positions
+ 8 joint velocities
= 28
```

ဤ 28 က observation ကင်းလှည့်ချက်များ၏ အရေအတွက်သာဖြစ်ပြီး robot အတွက်
actuator အရေအတွက်ကို မဖော်ပြပါ။ လက်ရှိ environment တွင် action vector
အရေအတွက်မှာ joint 8 ခုနှင့် actuator 8 ခုကြောင့် `(8,)` ဖြစ်သည်။

### 5. PPO training ကို စတင်ရန်

အခြေခံ training ကို အောက်ပါ command ဖြင့် 500,000 environment step များ
အတွက် စတင်နိုင်သည်။

```bash
python ax_12a/mujoco/train_stand.py \
  --steps 500000 \
  --seed 0 \
  --output-dir ax_12a/mujoco/runs/standing \
  --checkpoint-freq 50000 \
  --eval-freq 50000 \
  --device auto
```

အဓိက parameters:

- `--steps`: စုစုပေါင်း environment step အရေအတွက်
- `--seed`: randomization seed
- `--output-dir`: policy checkpoint နှင့် metadata သိမ်းမည့် directory
- `--checkpoint-freq`: checkpoint များကို နောက်အကြိမ်ဘယ်နှစ် step စတိုင်း သိမ်းမည်
- `--eval-freq`: အကဲဖြတ် run ကို ဘယ်နှစ် step တိုင်းလုပ်မည်
- `--device auto`: GPU ရရှိပါက GPU၊ မရရှိပါက CPU အသုံးပြုသည်
- `--device cpu`: CPU ကိုသာ အသုံးပြုသည်
- `--render`: MuJoCo viewer ကို ဖွင့်သည်။ Training နှုန်းကို နှေးစေနိုင်သည်။

### 6. Training progress ကို ကြည့်ရှုရန်

Training လုပ်နေစဉ် TensorBoard ကို ထပ်မံ terminal window အသစ်တွင်
အောက်ပါအတိုင်း ဖွင့်နိုင်သည်။

```bash
tensorboard --logdir ax_12a/mujoco/runs/tensorboard
```

Browser တွင် `http://localhost:6006` ကို ဖွင့်ပါ။

TensorBoard တွင် အောက်ပါ metric များကို ကြည့်နိုင်သည်။

- episode reward
- episode length
- policy loss
- value loss
- learning rate
- explained variance

### 7. Training ၏ ထွက်ပေါ်လာမည့် file များ

Training ပြီးဆုံးပါက အောက်ပါ file/directory များကို ရရှိသည်။

- `runs/standing/ppo_standing.zip`: နောက်ဆုံး policy checkpoint
- `runs/standing/checkpoints/`: periodic checkpoint များ
- `runs/standing/best/best_model.zip`: evaluation တွင် အကောင်းဆုံး checkpoint
- `runs/standing/evaluations/`: evaluation result များ
- `runs/standing/training_metadata.json`: step, seed, package version,
  hyperparameter, training duration နှင့် checkpoint အချက်အလက်များ
- `runs/tensorboard/`: TensorBoard log များ

### 8. Training ကို ဆက်လက်လုပ်ဆောင်ရန်

ရှိနေပြီးသော checkpoint မှ ဆက်လေ့ကျင့်နိုင်သည်။

```bash
python ax_12a/mujoco/train_stand.py \
  --steps 500000 \
  --seed 1 \
  --resume ax_12a/mujoco/runs/standing/ppo_standing.zip \
  --output-dir ax_12a/mujoco/runs/standing_resumed \
  --device auto
```

Resume လုပ်သည့်အခါ မူလ model file ကို overwrite မလုပ်ရန်
`--output-dir` ကို run အသစ်အတွက် သီးခြားဖော်ပြသင့်သည်။

### 9. Deterministic evaluation လုပ်ဆောင်ရန်

Training တွင် မသုံးခဲ့သော seed များဖြင့် checkpoint ကို အနည်းဆုံး episode
100 ခု အကဲဖြတ်ပါ။ Exploration ကို ပိတ်ထားသော deterministic mode ကို
script မှ အလိုအလျောက်အသုံးပြုသည်။

```bash
python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/ppo_standing.zip \
  --episodes 100 \
  --seed 1000
```

Evaluation က JSON output အဖြစ် အောက်ပါအချက်များကို ထုတ်ပေးသည်။

- mean/min/max episode reward
- mean/min/max survival time
- tilt ဖြစ်သော episode အရေအတွက်
- height ต่ำ/မြင့်သဖြင့် termination ဖြစ်သော အရေအတွက်
- drift သဖြင့် termination ဖြစ်သော အရေအတွက်
- အားလုံးသော fall/termination အရေအတွက်

Viewer ထဲတွင် episode တစ်ခုကို ကြည့်လိုပါက အောက်ပါ command ကို အသုံးပြုနိုင်သည်။

```bash
python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/ppo_standing.zip \
  --episodes 1 \
  --seed 1000 \
  --render
```

လုပ်ဆောင်ပုံ:

1. Repository root မှာရှိပြီး `ax_12a/mujoco/.venv` ကို activate လုပ်ထားပါ။
2. `ppo_standing.zip` သည် command ထဲက နေရာတွင် ရှိကြောင်း စစ်ပါ။
3. Command ကို run လုပ်ပြီး MuJoCo viewer window ပွင့်လာသည်အထိ စောင့်ပါ။
4. Viewer ထဲတွင် policy လုပ်ဆောင်နေသော robot ကို ကြည့်ပါ။ Camera ကို
   mouse wheel ဖြင့် zoom ချိန်ပြီး mouse ဖြင့် လှည့်/ရွှေ့နိုင်သည်။
5. Episode ပြီးပါက script က viewer ကို ပိတ်ပြီး render thread များပြီးဆုံးသည်အထိ
   စောင့်ပါမည်။ ထို့နောက် JSON ရလဒ်ကို terminal တွင် ပြပြီး process ပြီးဆုံးမည်။

Episode များစွာကို viewer ဖြင့်ကြည့်ရန် `--episodes 10` စသည်ဖြင့် တိုးနိုင်သည်။
Rendering သည် evaluation ကို နှေးစေနိုင်သဖြင့် metrics အတွက် episode 100
အထိ စမ်းရာတွင် `--render` မထည့်ပါနှင့်။

Passive viewer ပိတ်ချိန်တွင် render thread များပြီးဆုံးသည်အထိ script က
စောင့်ပေးသည်။ ၁၀ စက္ကန့်အတွင်း မပိတ်နိုင်ပါက Segmentation fault ဖြစ်စေမည့်အစား
ရှင်းလင်းသော error ပြမည်။

### 10. Checkpoint အများအပြားကို ယှဉ်ပါ

နောက်ဆုံး checkpoint တစ်ခုတည်းကိုသာ မအကဲဖြတ်ဘဲ
periodic checkpoint တစ်ခုချင်းစီကို evaluation script ဖြင့် နှိုင်းယှဉ်ပါ။

ဥပမာ:

```bash
python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/checkpoints/ppo_standing_50000_steps.zip \
  --episodes 100 \
  --seed 2000

python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/checkpoints/ppo_standing_100000_steps.zip \
  --episodes 100 \
  --seed 2000
```

Evaluation JSON ရလဒ်များကို တစ်ခုချင်းသိမ်းပြီး reward နှင့် survival time
အပြင် fall/termination count များကိုလည်း နှိုင်းယှဉ်ရမည်။

### 11. မအောင်မြင်သော episode များကို ခွဲခြမ်းစိတ်ဖြာရန်

- Fallen episode များကို `--render` ဖြင့် ပြန်ဖွင့်ကြည့်ပါ။
- Environment သို့မဟုတ် reward ကို policy က exploit လုပ်မနေကြောင်း စစ်ပါ။
- Tilt, height loss, drift သို့မဟုတ် numerical issue ဖြစ်မဖြစ် သတ်မှတ်ပါ။
- Joint position, velocity နှင့် torque limit များကို စစ်ဆေးပါ။
- Upright ရှိသော်လည်း reward နည်းသော episode များကို လည်း ကြည့်ပါ။
- Simulation-only result များကို hardware အတွက် တိုက်ရိုက်အတည်ပြုချက်အဖြစ်
  မယူဆပါနှင့်။

#### Viewer ပြဿနာဖြေရှင်းရန်

- Viewer window ပွင့်သော်လည်း ရပ်နေသလိုဖြစ်ပါက `Pause update` ကို ပိတ်ထားကြောင်း
  စစ်ပါ။
- Robot အလွန်သေးနေပါက mouse wheel ဖြင့် zoom in လုပ်ပါ။
- Viewer မပွင့်ပါက graphical desktop session မှာ command ကို run လုပ်ထားကြောင်း
  စစ်ပါ။ SSH/headless session တွင် display မရှိပါက `--render` မထည့်ဘဲ
  evaluation လုပ်ပါ။
- JSON output ထွက်ပြီးနောက် `Segmentation fault` ပြန်ဖြစ်ပါက dependencies
  ပြန်တင်မီ virtual environment ကို စစ်ပါ။ Script သည် viewer thread များကို
  close ပြီး `join()` လုပ်ထားရမည်ဖြစ်ပြီး join မပြီးလျှင် terminal တွင်
  `MuJoCo viewer threads did not stop` ဟူသော error ကို ပြသမည်။

## နောက်ထပ်ဆောင်ရွက်ရန် စစ်ဆေးမှု

Hardware မတပ်ဆင်မီ အောက်ပါအချက်များကို လုပ်ဆောင်ရမည်။

1. `TRAINING_LOG.md` ရှိ evaluation စစ်ဆေးစာရင်းကို ပြည့်စုံအောင် မှတ်တမ်းတင်ပါ။
2. Body/link mass, ground/joint friction နှင့် sensor noise ကို randomize ပါ။
3. Joint position, velocity, torque/current limit ကို enforce ပါ။
4. Emergency stop နှင့် watchdog timeout များကို learned policy အပြင်ဘက်တွင် ထည့်ပါ။
5. MuJoCo timestep, action scaling, observation ordering နှင့် joint coordinate
   များကို hardware control loop နှင့် တူညီအောင် ပြုလုပ်ပါ။
6. Tethered bench test ကို အလေးမတင်ထားသည့်အချိန်မှ စတင်ပါ။

Hardware သုံးမီ ပေးထားသော MuJoCo model ၏ mass, collision geometry
နှင့် actuator limit များကို လက်တွေ့ hardware နှင့် အထူးအတည်ပြုရမည်။
အတည်မပြုထားသော learned policy ကို hardware တွင် တိုက်ရိုက်မတပ်ဆင်သင့်ပါ။

 ```
 ax_12a/mujoco/.venv/bin/python -m mujoco.viewer \
  --mjcf ax_12a/mujoco/bioloid-half.xml
```
