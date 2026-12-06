from __future__ import annotations

import argparse
from pathlib import Path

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
        terminated = bool(
            tilt > 0.8
            or base_position[2] < 0.15
            or base_position[2] > 0.5
            or np.linalg.norm(base_position[:2]) > 0.5
        )
        truncated = self.episode_steps >= self.max_episode_steps
        info = {
            "base_height": float(base_position[2]),
            "upright": up_z,
            "tilt_radians": tilt,
        }

        if self.render_mode == "human":
            self.render()
        return observation, float(reward), terminated, truncated, info

    def render(self) -> None:
        if self.viewer is None or not self.viewer.is_running():
            from mujoco import viewer

            self.viewer = viewer.launch_passive(self.model, self.data)
        self.viewer.sync()

    def close(self) -> None:
        if self.viewer is not None:
            self.viewer.close()
            self.viewer = None


def train(total_timesteps: int, seed: int, output_dir: Path, render: bool) -> None:
    from stable_baselines3 import PPO
    from stable_baselines3.common.env_checker import check_env
    from stable_baselines3.common.vec_env import DummyVecEnv

    check_env(StandEnv(), warn=True)
    env = DummyVecEnv([lambda: StandEnv(render_mode="human" if render else None)])
    model = PPO(
        "MlpPolicy",
        env,
        seed=seed,
        verbose=1,
        n_steps=1024,
        batch_size=256,
        learning_rate=3e-4,
        gamma=0.99,
    )
    try:
        model.learn(total_timesteps=total_timesteps)
        output_dir.mkdir(parents=True, exist_ok=True)
        model_path = output_dir / "ppo_standing"
        model.save(model_path)
    finally:
        env.close()
    print(f"Saved policy to {model_path}.zip")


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
    args = parser.parse_args()
    if args.steps <= 0:
        parser.error("--steps must be positive")
    train(args.steps, args.seed, args.output_dir, args.render)


if __name__ == "__main__":
    main()
