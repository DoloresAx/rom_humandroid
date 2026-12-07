# `train_stand.py` လုပ်ဆောင်ပုံ အကျဉ်းချုပ်

ဤ script သည် MuJoCo အတွင်းရှိ 8-joint humanoid အလှည့်ကို ရပ်တည်နေစေရန်
Stable-Baselines3 `PPO` သုံး၍ policy လေ့ကျင့်သင်ကြားပေးသည်။
Model နဲ့ actuator များကို `bioloid-half.xml` မှ ဖတ်ပြီး Gymnasium
`StandEnv` ပတ်ဝန်းကျင်အဖြစ် ပေါင်းစပ်ပေးသည်။

## အဓိက component များ

| Component | လုပ်ငန်း |
| --- | --- |
| `StandEnv` | MuJoCo model၊ observation၊ reward၊ termination နှင့် reset ကို ထိန်းသည် |
| `train()` | Environment, PPO, callbacks နှင့် TensorBoard log ကို စီစဉ်ပြီး training လုပ်သည် |
| `evaluate()` | သိမ်းထားသော checkpoint မှ episode များစွာ အကဲဖြတ်ပြီး JSON ရလဒ် ထုတ်သည် |
| `package_versions()` | Training metadata အတွက် Python/package version များကို ရယူသည် |
| `main()` | Command-line argument များကို ဖတ်ပြီး training သို့မဟုတ် evaluation ကို ရွေးသည် |

## လည်ပတ်ပုံ Mermaid diagram

```mermaid
flowchart TD
    A[CLI Argument များ]:::start --> B{--evaluate ရှိသလား}:::decision

    B -- မရှိပါ --> C[train လုပ်မည်]:::train
    B -- ရှိပါ --> D[evaluate လုပ်မည်]:::eval

    C --> E[StandEnv / MuJoCo model ဖွင့်မည်]:::env
    E --> F["observation 28 ခု / action 8 ခု ပြင်ဆင်မည်"]:::env
    F --> G[DummyVecEnv နှင့် PPO တည်ဆောက်မည်]:::train

    G --> H[Policy အက်ရှင်ထုတ်မည်]:::train
    H --> I["action [-1, 1] → ±0.6 target position"]:::env
    I --> J[MuJoCo step 5 ကြိမ် လုပ်မည်]:::physics
    J --> K[Observation အသစ်၊ reward နှင့် done ရယူမည်]:::env
    K --> L{Termination / Truncation}:::decision
    L -- ရှိသေးသည် --> M[Episode reset ပြုလုပ်မည်]:::env
    L -- ပြီးဆုံးပြီ --> H
    M --> H

    G --> N[CheckpointCallback]:::save
    G --> O[EvalCallback]:::eval
    N --> P[periodic .zip checkpoint သိမ်းမည်]:::save
    O --> Q[အကောင်းဆုံး policy သိမ်းမည်]:::save

    H --> R{လေ့ကျင့်မှု ပြီးဆုံးသလား}:::decision
    R -- မပြီးသေး --> H
    R -- ပြီးပြီ --> S[ppo_standing.zip နှင့် metadata သိမ်းမည်]:::save

    D --> T[Checkpoint ဖွင့်မည်]:::eval
    T --> U[episode များ reset လုပ်မည်]:::env
    U --> V[deterministic action များဖြင့် ခြေမလဲအောင် ရှင်မည်]:::eval
    V --> W[reward၊ survival နှင့် termination count တွက်မည်]:::eval
    W --> X[JSON ရလဒ် ထုတ်မည်]:::save

    classDef start fill:#4f46e5,color:#ffffff,stroke:#312e81,stroke-width:2px
    classDef decision fill:#f59e0b,color:#111827,stroke:#b45309,stroke-width:2px
    classDef train fill:#2563eb,color:#ffffff,stroke:#1e40af,stroke-width:2px
    classDef env fill:#14b8a6,color:#052e2b,stroke:#0f766e,stroke-width:2px
    classDef physics fill:#ef4444,color:#ffffff,stroke:#b91c1c,stroke-width:2px
    classDef eval fill:#8b5cf6,color:#ffffff,stroke:#6d28d9,stroke-width:2px
    classDef save fill:#22c55e,color:#052e16,stroke:#15803d,stroke-width:2px
```

## Observation နှင့် Action

### Observation: 28 float32 ခု

```text
base position 3
+ base up vector 3
+ base linear/angular velocity 6
+ joint position 8
+ joint velocity 8
= 28
```

Joint 8 ခု၏ အစီအစဉ်မှာ ကြားဖြတ် hip၊ thigh၊ knee၊ foot အဖြစ်
ဘယ်ခြမ်းပြီးနောက် ညာခြမ်း ဖြစ်သည်။

### Action: 8 float32 ခု

PPO policy မှ action တစ်ခုစီကို `[-1, 1]` မှာ ရရှိသည်။ `ACTION_SCALE`
မှ 0.6 ကို မြှောက်၍ actuator target position ကို ထည့်သည်။
ဥပမာ action `0.5` ဆိုလျှင် target position `0.3` rad ဖြစ်သည်။

## Reset အခါ စတင် randomization

Episode reset လုပ်တိုင်း:

- base `(x, y)` ကို `±0.01` m အတွင်း random ပြောင်း
- base height ကို `±0.005` m အတွင်း random ပြောင်း
- base roll/pitch ကို `±0.10` rad၊ yaw ကို `±0.05` rad အတွင်း random ပြောင်း
- joint position ကို `±0.03` rad အတွင်း random ပြောင်း
- base velocity ကို standard deviation `0.02`
- joint velocity ကို standard deviation `0.03`

## Step တစ်ကြိမ် လုပ်ပုံ

1. Action shape `(8,)` နဲ့ finite ဖြစ်ကြောင်း စစ်
2. Action ကို target joint position သို့ သတ်မှတ်
3. MuJoCo physics ကို `FRAME_SKIP = 5` ကြိမ် ရိုက်
4. Observation အသစ် ကို ထုတ်
5. Upright, height, drift နှင့် velocity အခြေခံ reward တွက်
6. Tilt သို့မဟုတ် height/drift က limit ကျော်လျှင် terminate
7. 500 step ပြီးသွားလျှင် truncate

## Reward

Reward တွင် standing ကို အားပေးသည်-

- up direction ပိုတိုက်ရိုက် upright ဖြစ်ခြင်း
- base height ကို `0.29 m` နီးစပ်ခြင်း
- base drift နည်းခြင်း
- linear/angular velocity နည်းခြင်း
- joint position/velocity နည်းခြင်း
- action အသုံးပြုမှု နည်းခြင်း

Termination အကြောင်းရင်း ၄ မျိုး:

- `tilt`: robot tilt က 0.8 rad ကျော်
- `height_low`: base height `< 0.15 m`
- `height_high`: base height `> 0.5 m`
- `drift`: base horizontal drift `> 0.5 m`

## Training

PPO settings:

- `n_steps = 1024`
- `batch_size = 256`
- `learning_rate = 0.0003`
- `gamma = 0.99`
- `seed`: command-line မှ သတ်မှတ်
- `device`: `auto`, `cpu` သို့မဟုတ် `cuda`

Training မှာ:

- `CheckpointCallback` ဖြင့် periodic checkpoint
- `EvalCallback` ဖြင့် 10 episode evaluation
- TensorBoard log
- checkpoint, best policy နှင့် training metadata

အဓိက training output များ:

```text
runs/standing/ppo_standing.zip
runs/standing/checkpoints/
runs/standing/best/best_model.zip
runs/standing/evaluations/
runs/standing/training_metadata.json
runs/tensorboard/
```

## Evaluation

`--evaluate <checkpoint>` အသုံးပြုလျှင် policy ကို deterministic mode ဖြင့်
episode များစွာ run ပြီး အောက်ပါ metrics ကို JSON format ဖြင့် ပေးသည်။

- mean/min/max episode reward
- mean/min/max survival seconds
- fall/termination အရေအတွက်
- tilt, height low/high နှင့် drift termination count တစ်ခုချင်း

## အမိန့်သုံးပုံ

Training:

```bash
python ax_12a/mujoco/train_stand.py \
  --steps 500000 \
  --seed 0 \
  --output-dir ax_12a/mujoco/runs/standing \
  --checkpoint-freq 50000 \
  --eval-freq 50000 \
  --device auto
```

Evaluation:

```bash
python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/ppo_standing.zip \
  --episodes 100 \
  --seed 1000
```