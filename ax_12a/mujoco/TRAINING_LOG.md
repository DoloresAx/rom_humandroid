# Humanoid Standing PPO လေ့ကျင့်မှုမှတ်တမ်း

ရက်စွဲ: 2026-12-07

## လက်ရှိအခြေအနေ

- လုပ်ငန်း: Bioloid half-humanoid ကို မလှုပ်မရှား ဘေးတိုက်မဝဲဘဲ မတ်တည်စေခြင်း။
- လက်ရှိ checkpoint: `runs/standing/ppo_standing.zip`
- Environment: `train_stand.py`
- MuJoCo model: `bioloid-half.xml`
- Algorithm: PPO
- လေ့ကျင့်မှုရည်ရွယ်ချက်: Base height ကို `0.29 m` ခန့်တွင် ထိန်းထားကာ drift,
  tilt, joint motion နှင့် လိုအပ်လွန်ကဲသော action များကို လျှော့ချခြင်း။

## လေ့ကျင့်ပြီးနောက် စစ်ဆေးရန်စာရင်း

### 1. Run ကို သိမ်းဆည်းပြီး မှတ်တမ်းတင်ခြင်း

- [ ] Policy checkpoint ကို run-specific directory သို့ ကူးယူပါ။
- [ ] Environment step အရေအတွက်နှင့် စုစုပေါင်း လေ့ကျင့်ချိန်ကို မှတ်တမ်းတင်ပါ။
- [ ] Python, Gymnasium, MuJoCo, NumPy, Stable-Baselines3, PyTorch
  နှင့် CUDA ဗားရှင်းများကို မှတ်တမ်းတင်ပါ။
- [ ] PPO hyperparameter နှင့် environment constant အားလုံးကို မှတ်တမ်းတင်ပါ။
- [ ] TensorBoard training plot များ သို့မဟုတ် အနှစ်ချုပ် metrics ထည့်ပါ။

အကြံပြု run metadata:

```text
Checkpoint:
Training steps:
Random seeds:
Mean episode reward:
Episode survival time:
Fall/termination rate:
Hardware simulation version:
```

### 2. Deterministically အကဲဖြတ်ခြင်း

- [ ] လေ့ကျင့်ရာတွင် မသုံးခဲ့သော seed များဖြင့် အကဲဖြတ်ပါ။
- [ ] Exploration ကို ပိတ်ပြီး deterministic action mode ကို အသုံးပြုပါ။
- [ ] အနည်းဆုံး episode 100 ခု လုပ်ဆောင်ပါ။
- [ ] နောက်ဆုံး checkpoint တစ်ခုတည်းသာမက အခြား checkpoint များနှင့်လည်း ယှဉ်ပါ။
- [ ] Mean, minimum နှင့် maximum episode reward ကို မှတ်တမ်းတင်ပါ။
- [ ] Mean, minimum နှင့် maximum survival time ကို မှတ်တမ်းတင်ပါ။
- [ ] Fall, height-limit, drift နှင့် tilt termination အရေအတွက်ကို မှတ်တမ်းတင်ပါ။

### 3. Domain randomization ထည့်သွင်းခြင်း

Hardware စမ်းသပ်မီ simulation တွင် အောက်ပါအချက်များကို ကွဲပြားစွာ ပြောင်းလဲပါ:

- Body နှင့် link mass
- Ground နှင့် joint friction
- Initial position နှင့် orientation
- Joint နှင့် base velocity
- Sensor noise
- Actuator delay
- External push နှင့် disturbance
- Terrain height နှင့် slope

### 4. ချို့ယွင်းချက်များကို ခွဲခြမ်းစိတ်ဖြာခြင်း

- [ ] လဲကျခဲ့သော episode များကို ပြန်လည်ဖွင့်ပြီး ကြည့်ရှုပါ။
- [ ] Environment သို့မဟုတ် reward ကို အလွဲသုံးစားလုပ်ခြင်းရှိမရှိ စစ်ဆေးပါ။
- [ ] Joint position, velocity နှင့် torque limit များကို အတည်ပြုပါ။
- [ ] ချို့ယွင်းချက်၏ အကြောင်းအရင်းက tilt, height loss, drift
  သို့မဟုတ် numerical issue ဖြစ်မဖြစ် ဆုံးဖြတ်ပါ။
- [ ] မတ်တည်နိုင်သော်လည်း reward နည်းသော episode များကို စစ်ဆေးပါ။

### 5. Safety limit ထည့်သွင်းခြင်း

Hardware သုံးမီ၊ learned policy အပြင်ဘက်တွင် အောက်ပါ limit
များကို မဖြစ်မနေ လိုက်နာထားရမည်:

- Emergency stop
- Hardware watchdog timeout
- Joint position limit
- Joint velocity limit
- အများဆုံး torque/current limit
- Acceleration limit
- အသိအမှတ်ပြုထားသော တည်ငြိမ်သည့် မတ်တပ်ရပ် သို့မဟုတ် ထိုင်နေအခြေအနေသို့ ကောင်းမွန်စွာ ရွှေ့ပြောင်းခြင်း
- Hardware စမ်းသပ်မှု၏ ပထမအဆင့်အတွက် အနိမ့်ဆုံး gain နှင့် torque

### 6. Sim-to-real transfer ပြင်ဆင်ခြင်း

- [ ] Physics နှင့် control timestep ကို တူညီအောင် ပြုလုပ်ပါ။
- [ ] Action scaling နှင့် observation ordering ကို တူညီအောင် ပြုလုပ်ပါ။
- [ ] MuJoCo URDF/joint name နှင့် coordinate convention ကို တူညီအောင် ပြုလုပ်ပါ။
- [ ] တိုင်းတာထားသော hardware အချက်အလက်များဖြင့် body mass နှင့် actuator force limit ကို အတည်ပြုပါ။
- [ ] Sensor, network နှင့် controller latency ကို တိုင်းတာပါ။
- [ ] Controller loop နှင့် packet loss လုပ်ဆောင်ပုံကို simulation တွင် ပြန်လည်ဖန်တီးပါ။

### 7. Hardware စမ်းသပ်မှုအစီအစဉ်

Simulation validation ပြီးမှသာ လုပ်ဆောင်ပါ:

1. အလေးတင်မထားသော ကြိုးဖြင့်ချည်ထားသည့် bench test
2. Standing movement မပြုဘဲ low-gain test
3. Joint-only safety test
4. Active emergency stop နှင့် watchdog ဖြင့် standing test
5. Disturbance နှင့် recovery test
6. Gain မြင့်သည့် balancing test
7. ထပ်ခါတလဲလဲ standing recovery ရရှိမှ walking သို့ သွားပါ

## Evaluation command

`train_stand.py` တွင် evaluation entry point ထည့်သွင်းပါ သို့မဟုတ်
သီးခြား evaluation script ဖြင့် လုပ်ဆောင်ပါ။ ရည်ရွယ်ထားသော command ဥပမာ:

```bash
python ax_12a/mujoco/train_stand.py --evaluate \
  ax_12a/mujoco/runs/standing/ppo_standing.zip \
  --episodes 100
```

Evaluation entry point ကို မဖန်တီးရသေးပါက နောက်ဆုံး command နှင့် options ကို
ဤနေရာတွင် မှတ်တမ်းတင်ရမည်။

## လုံခြုံရေးသတိပေးချက်

ပေးထားသော MuJoCo model တွင် ခန့်မှန်းထားသော mass, ရိုးရှင်းအောင်ပြုလုပ်ထားသော
collision geometry နှင့် ခန့်မှန်းထားသော actuator limit များ ပါဝင်သည်။
ထို parameter များနှင့် learned policy ကို hardware မချထားမီ
အခြားစနစ်ဖြင့် သီးခြားအတည်ပြုရမည်။
