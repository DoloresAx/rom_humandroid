from __future__ import annotations

import argparse
import json
import platform
import sys
import threading
import time
from pathlib import Path

if not hasattr(sys, "get_int_max_str_digits"):

    def get_int_max_str_digits() -> int:
        return 4300

    sys.get_int_max_str_digits = get_int_max_str_digits  # type: ignore[attr-defined]
if not hasattr(sys, "set_int_max_str_digits"):

    def set_int_max_str_digits(maxdigits: int) -> None:
        return None

    sys.set_int_max_str_digits = set_int_max_str_digits  # type: ignore[attr-defined]

import gymnasium as gym
import mujoco
import numpy as np
from gymnasium import spaces


MODEL_PATH = Path(__file__).with_name("bioloid-half.xml")
JOINT_NAMES = (
    "left_hip_joint",
    "left_thigh_joint",
    "left_knee_joint",
    "left_foot_joint",
    "right_hip_joint",
    "right_thigh_joint",
    "right_knee_joint",
    "right_foot_joint",
)
ACTUATOR_NAMES = tuple(name.removesuffix("_joint") + "_act" for name in JOINT_NAMES)
ACTION_SCALE = 0.6
FRAME_SKIP = 5
MAX_EPISODE_STEPS = 500
TARGET_HEIGHT = 0.29


def _named_id(model: mujoco.MjModel, object_type: mujoco.mjtObj, name: str) -> int:
    object_id = mujoco.mj_name2id(model, object_type, name)
    if object_id < 0:
        raise ValueError(f"MuJoCo model is missing {name!r}")
    return object_id


class StandEnv(gym.Env[np.ndarray, np.ndarray]):
    """Train the robot to remain upright near its initial standing pose."""

    metadata = {"render_modes": ["human"], "render_fps": 100}

    def __init__(self, render_mode: str | None = None) -> None:
        if render_mode not in (None, "human"):
            raise ValueError(f"Unsupported render mode: {render_mode!r}")

        self.render_mode = render_mode
        self.model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
        self.data = mujoco.MjData(self.model)

        self.base_body_id = _named_id(
            self.model, mujoco.mjtObj.mjOBJ_BODY, "base_link"
        )
        self.root_joint_id = _named_id(
            self.model, mujoco.mjtObj.mjOBJ_JOINT, "root"
        )
        self.root_qpos_adr = int(self.model.jnt_qposadr[self.root_joint_id])
        self.root_dof_adr = int(self.model.jnt_dofadr[self.root_joint_id])

        joint_ids = [
            _named_id(self.model, mujoco.mjtObj.mjOBJ_JOINT, name)
            for name in JOINT_NAMES
        ]
        actuator_ids = [
            _named_id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
            for name in ACTUATOR_NAMES
        ]
        self.joint_qpos_adrs = np.asarray(
            self.model.jnt_qposadr[joint_ids], dtype=np.int32
        )
        self.joint_dof_adrs = np.asarray(
            self.model.jnt_dofadr[joint_ids], dtype=np.int32
        )
        self.actuator_ids = np.asarray(actuator_ids, dtype=np.int32)

        self.action_space = spaces.Box(
            low=-1.0, high=1.0, shape=(len(ACTUATOR_NAMES),), dtype=np.float32
        )
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(28,), dtype=np.float32
        )

        self.frame_skip = FRAME_SKIP
        self.max_episode_steps = MAX_EPISODE_STEPS
        self.episode_steps = 0
        self.viewer = None
        self.viewer_threads: list[threading.Thread] = []

    @staticmethod
    def _euler_to_quaternion(roll: float, pitch: float, yaw: float) -> np.ndarray:
        cr, sr = np.cos(roll / 2), np.sin(roll / 2)
        cp, sp = np.cos(pitch / 2), np.sin(pitch / 2)
        cy, sy = np.cos(yaw / 2), np.sin(yaw / 2)
        return np.asarray(
            [
                cr * cp * cy + sr * sp * sy,
                sr * cp * cy - cr * sp * sy,
                cr * sp * cy + sr * cp * sy,
                cr * cp * sy - sr * sp * cy,
            ],
            dtype=np.float64,
        )

    def _observation(self) -> np.ndarray:
        base_position = self.data.qpos[
            self.root_qpos_adr : self.root_qpos_adr + 3
        ]
        base_up = self.data.xmat[self.base_body_id].reshape(3, 3)[:, 2]
        base_velocity = self.data.qvel[self.root_dof_adr : self.root_dof_adr + 6]
        joint_positions = self.data.qpos[self.joint_qpos_adrs]
        joint_velocities = self.data.qvel[self.joint_dof_adrs]
        return np.concatenate(
            (
                base_position,
                base_up,
                base_velocity,
                joint_positions,
                joint_velocities,
            )
        ).astype(np.float32)

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, object] | None = None,
    ) -> tuple[np.ndarray, dict[str, float]]:
        super().reset(seed=seed)
        mujoco.mj_resetData(self.model, self.data)

        qpos_start = self.root_qpos_adr
        self.data.qpos[qpos_start : qpos_start + 3] = (
            self.model.qpos0[qpos_start : qpos_start + 3]
        )
        self.data.qpos[qpos_start : qpos_start + 2] += self.np_random.uniform(
            -0.01, 0.01, size=2
        )
        self.data.qpos[qpos_start + 2] += self.np_random.uniform(-0.005, 0.005)
        self.data.qpos[qpos_start + 3 : qpos_start + 7] = self._euler_to_quaternion(
            roll=float(self.np_random.uniform(-0.10, 0.10)),
            pitch=float(self.np_random.uniform(-0.10, 0.10)),
            yaw=float(self.np_random.uniform(-0.05, 0.05)),
        )
        self.data.qpos[self.joint_qpos_adrs] = self.np_random.uniform(
            -0.03, 0.03, size=len(JOINT_NAMES)
        )
        self.data.qvel[self.root_dof_adr : self.root_dof_adr + 6] = (
            self.np_random.normal(0.0, 0.02, size=6)
        )
        self.data.qvel[self.joint_dof_adrs] = self.np_random.normal(
            0.0, 0.03, size=len(JOINT_NAMES)
        )
        mujoco.mj_forward(self.model, self.data)

        self.episode_steps = 0
        if self.render_mode == "human":
            self.render()
        return self._observation(), {}

    def step(
        self, action: np.ndarray
    ) -> tuple[np.ndarray, float, bool, bool, dict[str, float]]:
        action = np.asarray(action, dtype=np.float32)
        if action.shape != self.action_space.shape:
            raise ValueError(
                f"Expected action shape {self.action_space.shape}, got {action.shape}"
            )
        if not np.isfinite(action).all():
            raise ValueError("Action values must all be finite")

        target_positions = np.clip(action, -1.0, 1.0) * ACTION_SCALE
        self.data.ctrl[self.actuator_ids] = target_positions
        for _ in range(self.frame_skip):
            mujoco.mj_step(self.model, self.data)

        if not np.isfinite(self.data.qpos).all() or not np.isfinite(
            self.data.qvel
        ).all():
            raise FloatingPointError("MuJoCo state became non-finite")

        self.episode_steps += 1
        observation = self._observation()
        base_position = self.data.qpos[
            self.root_qpos_adr : self.root_qpos_adr + 3
        ]
        base_velocity = self.data.qvel[self.root_dof_adr : self.root_dof_adr + 6]
        up_z = float(observation[5])
        height_error = float(base_position[2] - TARGET_HEIGHT)
        height_score = float(np.exp(-((height_error / 0.06) ** 2)))
        joint_positions = self.data.qpos[self.joint_qpos_adrs]
        joint_velocities = self.data.qvel[self.joint_dof_adrs]

        reward = (
            1.0
            + max(up_z, 0.0)
            + 0.5 * height_score
            - 0.2 * float(np.dot(base_position[:2], base_position[:2]))
            - 0.02 * float(np.dot(base_velocity[:3], base_velocity[:3]))
            - 0.01 * float(np.dot(base_velocity[3:6], base_velocity[3:6]))
            - 0.01 * float(np.mean(joint_positions**2))
            - 0.002 * float(np.mean(joint_velocities**2))
            - 0.001 * float(np.mean(action**2))
        )

        tilt = float(np.arccos(np.clip(up_z, -1.0, 1.0)))
        if tilt > 0.8:
            termination_reason = "tilt"
        elif base_position[2] < 0.15:
            termination_reason = "height_low"
        elif base_position[2] > 0.5:
            termination_reason = "height_high"
        elif np.linalg.norm(base_position[:2]) > 0.5:
            termination_reason = "drift"
        else:
            termination_reason = None
        terminated = termination_reason is not None
        truncated = self.episode_steps >= self.max_episode_steps
        info = {
            "base_height": float(base_position[2]),
            "upright": up_z,
            "tilt_radians": tilt,
        }
        if termination_reason is not None:
            info["termination_reason"] = termination_reason

        if self.render_mode == "human":
            self.render()
        return observation, float(reward), terminated, truncated, info

    def render(self) -> None:
        if self.viewer is None or not self.viewer.is_running():
            from mujoco import viewer

            threads_before = set(threading.enumerate())
            self.viewer = viewer.launch_passive(self.model, self.data)
            self.viewer_threads = [
                thread
                for thread in threading.enumerate()
                if thread not in threads_before
            ]
        self.viewer.sync()

    def close(self) -> None:
        if self.viewer is not None:
            self.viewer.close()
            for thread in self.viewer_threads:
                thread.join(timeout=10.0)
            alive_threads = [
                thread.name for thread in self.viewer_threads if thread.is_alive()
            ]
            if alive_threads:
                raise RuntimeError(
                    "MuJoCo viewer threads did not stop: "
                    + ", ".join(alive_threads)
                )
            self.viewer = None
            self.viewer_threads.clear()


def package_versions() -> dict[str, str]:
    import gymnasium
    import stable_baselines3
    import torch

    return {
        "python": platform.python_version(),
        "executable": sys.executable,
        "platform": platform.platform(),
        "gymnasium": gymnasium.__version__,
        "mujoco": mujoco.__version__,
        "numpy": np.__version__,
        "stable_baselines3": stable_baselines3.__version__,
        "torch": torch.__version__,
        "cuda_available": str(torch.cuda.is_available()),
    }


def train(
    total_timesteps: int,
    seed: int,
    output_dir: Path,
    render: bool,
    resume: Path | None,
    device: str,
    checkpoint_freq: int,
    eval_freq: int,
    tensorboard_dir: Path,
) -> None:
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback
    from stable_baselines3.common.env_checker import check_env
    from stable_baselines3.common.vec_env import DummyVecEnv

    check_env(StandEnv(), warn=True)
    env = DummyVecEnv([lambda: StandEnv(render_mode="human" if render else None)])
    output_dir.mkdir(parents=True, exist_ok=True)
    tensorboard_dir.mkdir(parents=True, exist_ok=True)

    callbacks = [
        CheckpointCallback(
            save_freq=max(checkpoint_freq // env.num_envs, 1),
            save_path=str(output_dir / "checkpoints"),
            name_prefix="ppo_standing",
            save_replay_buffer=False,
            save_vecnormalize=False,
        )
    ]
    eval_env = StandEnv()
    callbacks.append(
        EvalCallback(
            eval_env,
            best_model_save_path=str(output_dir / "best"),
            log_path=str(output_dir / "evaluations"),
            eval_freq=max(eval_freq // env.num_envs, 1),
            n_eval_episodes=10,
            deterministic=True,
            render=False,
        )
    )

    if resume is not None:
        if not resume.is_file():
            raise FileNotFoundError(f"Checkpoint not found: {resume}")
        model = PPO.load(resume, env=env, device=device)
        model.seed(seed)
    else:
        model = PPO(
            "MlpPolicy",
            env,
            seed=seed,
            verbose=1,
            n_steps=1024,
            batch_size=256,
            learning_rate=3e-4,
            gamma=0.99,
            device=device,
            tensorboard_log=str(tensorboard_dir),
        )

    started_at = time.monotonic()
    try:
        model.learn(
            total_timesteps=total_timesteps,
            callback=callbacks,
            progress_bar=True,
            reset_num_timesteps=resume is None,
            tb_log_name="ppo_standing",
        )
        model_path = output_dir / "ppo_standing"
        model.save(model_path)
        metadata = {
            "checkpoint": str(model_path) + ".zip",
            "training_steps": total_timesteps,
            "seed": seed,
            "resume_from": str(resume) if resume is not None else None,
            "wall_clock_seconds": round(time.monotonic() - started_at, 3),
            "versions": package_versions(),
            "hyperparameters": {
                "algorithm": "PPO",
                "n_steps": 1024,
                "batch_size": 256,
                "learning_rate": 0.0003,
                "gamma": 0.99,
                "action_scale": ACTION_SCALE,
                "frame_skip": FRAME_SKIP,
                "max_episode_steps": MAX_EPISODE_STEPS,
                "target_height": TARGET_HEIGHT,
            },
        }
        (output_dir / "training_metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n",
            encoding="utf-8",
        )
    finally:
        eval_env.close()
        env.close()
    print(f"Saved policy to {model_path}.zip")


def evaluate(checkpoint: Path, episodes: int, seed: int, render: bool) -> dict[str, object]:
    from stable_baselines3 import PPO

    if not checkpoint.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint}")

    env = StandEnv(render_mode="human" if render else None)
    model = PPO.load(checkpoint, env=None, device="auto")
    episode_rewards: list[float] = []
    episode_survival_times: list[float] = []
    termination_counts: dict[str, int] = {
        "tilt": 0,
        "height_low": 0,
        "height_high": 0,
        "drift": 0,
    }

    try:
        for episode in range(episodes):
            observation, _ = env.reset(seed=seed + episode)
            episode_reward = 0.0
            terminated = False
            truncated = False

            while not terminated and not truncated:
                action, _ = model.predict(observation, deterministic=True)
                observation, reward, terminated, truncated, info = env.step(action)
                episode_reward += float(reward)

            episode_rewards.append(episode_reward)
            episode_survival_times.append(
                env.episode_steps * env.model.opt.timestep * env.frame_skip
            )
            reason = info.get("termination_reason")
            if reason in termination_counts:
                termination_counts[str(reason)] += 1
    finally:
        env.close()

    rewards = np.asarray(episode_rewards)
    survival_times = np.asarray(episode_survival_times)
    results: dict[str, object] = {
        "checkpoint": str(checkpoint),
        "episodes": episodes,
        "start_seed": seed,
        "mean_episode_reward": float(rewards.mean()),
        "min_episode_reward": float(rewards.min()),
        "max_episode_reward": float(rewards.max()),
        "mean_survival_seconds": float(survival_times.mean()),
        "min_survival_seconds": float(survival_times.min()),
        "max_survival_seconds": float(survival_times.max()),
        "fall_or_termination_count": sum(termination_counts.values()),
        "termination_counts": termination_counts,
    }
    print(json.dumps(results, indent=2))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a standing PPO policy")
    parser.add_argument("--steps", type=int, default=500_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "runs" / "standing",
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help="Open the MuJoCo viewer during training (slower)",
    )
    parser.add_argument(
        "--resume",
        type=Path,
        help="Resume PPO training from an existing .zip checkpoint",
    )
    parser.add_argument(
        "--device",
        default="auto",
        help="PPO device: auto, cpu, or cuda",
    )
    parser.add_argument(
        "--checkpoint-freq",
        type=int,
        default=50_000,
        help="Save a checkpoint every N environment steps",
    )
    parser.add_argument(
        "--eval-freq",
        type=int,
        default=50_000,
        help="Evaluate the best checkpoint every N environment steps",
    )
    parser.add_argument(
        "--tensorboard-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "runs" / "tensorboard",
    )
    parser.add_argument(
        "--evaluate",
        type=Path,
        help="Evaluate a checkpoint instead of training",
    )
    parser.add_argument(
        "--episodes",
        type=int,
        default=100,
        help="Number of episodes for deterministic evaluation",
    )
    args = parser.parse_args()
    if args.evaluate is not None:
        if args.episodes <= 0:
            parser.error("--episodes must be positive")
        evaluate(args.evaluate, args.episodes, args.seed, args.render)
        return
    if args.steps <= 0:
        parser.error("--steps must be positive")
    if args.checkpoint_freq <= 0 or args.eval_freq <= 0:
        parser.error("--checkpoint-freq and --eval-freq must be positive")
    train(
        args.steps,
        args.seed,
        args.output_dir,
        args.render,
        args.resume,
        args.device,
        args.checkpoint_freq,
        args.eval_freq,
        args.tensorboard_dir,
    )


if __name__ == "__main__":
    main()
