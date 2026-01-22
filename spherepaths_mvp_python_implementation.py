# Spherepaths MVP
# Minimal, executable prototype to test geometry-switching exploration

import numpy as np
import matplotlib.pyplot as plt

np.random.seed(42)

# -----------------------------
# Environment
# -----------------------------
class ContextualBanditEnv:
    def __init__(self, n_actions=8, context_dim=2):
        self.n_actions = n_actions
        self.context_dim = context_dim
        self.weights = np.random.randn(n_actions, context_dim)

    def sample_context(self):
        return np.random.randn(self.context_dim)

    def reward(self, action, context, t):
        # Nonlinear + mildly non-stationary reward
        drift = 0.1 * np.sin(0.01 * t)
        return np.dot(self.weights[action], context) + drift + 0.1 * np.random.randn()

# -----------------------------
# Geometry definitions
# -----------------------------
def euclidean_metric(x):
    return x

def spherical_metric(x):
    norm = np.linalg.norm(x)
    return x / norm if norm > 1e-8 else x

def violated_metric(x):
    # Deliberate distortion ("wrong geometry")
    return np.tanh(x)

GEOMETRIES = {
    "euclidean": euclidean_metric,
    "spherical": spherical_metric,
    "violated": violated_metric,
}

# -----------------------------
# Sphere (single-unit)
# -----------------------------
class Sphere:
    def __init__(self, n_actions, context_dim):
        self.n_actions = n_actions
        self.context_dim = context_dim
        self.A = np.array([np.eye(context_dim) for _ in range(n_actions)])
        self.b = np.zeros((n_actions, context_dim))
        self.counts = np.zeros(n_actions)
        self.geometry = "euclidean"
        self.history = []
        self.switch_count = 0

    def select_action(self, context):
        metric = GEOMETRIES[self.geometry]
        ctx = metric(context)
        values = []
        for a in range(self.n_actions):
            A_inv = np.linalg.inv(self.A[a])
            theta = A_inv @ self.b[a]
            mean = theta @ ctx
            bonus = np.sqrt(ctx @ A_inv @ ctx)
            values.append(mean + bonus)
        return int(np.argmax(values))

    def update(self, action, context, reward):
        metric = GEOMETRIES[self.geometry]
        ctx = metric(context)
        self.A[action] += np.outer(ctx, ctx)
        self.b[action] += reward * ctx
        self.counts[action] += 1
        self.history.append(action)

    def maybe_switch_geometry(self):
        if len(self.history) < 50:
            return
        recent = self.history[-50:]
        entropy = -np.sum(
            [(recent.count(a)/50) * np.log(recent.count(a)/50 + 1e-8)
             for a in set(recent)]
        )
        if entropy < 1.0:
            self.geometry = np.random.choice(list(GEOMETRIES.keys()))
            self.switch_count += 1

# -----------------------------
# Baseline: epsilon-greedy
# -----------------------------
class EpsilonGreedy:
    def __init__(self, n_actions, eps=0.1):
        self.n_actions = n_actions
        self.eps = eps
        self.values = np.zeros(n_actions)
        self.counts = np.zeros(n_actions)

    def select_action(self):
        if np.random.rand() < self.eps:
            return np.random.randint(self.n_actions)
        return int(np.argmax(self.values))

    def update(self, action, reward):
        self.counts[action] += 1
        self.values[action] += (reward - self.values[action]) / self.counts[action]

# -----------------------------
# Experiment
# -----------------------------
T = 2000
env = ContextualBanditEnv()
sphere = Sphere(env.n_actions, env.context_dim)
baseline = EpsilonGreedy(env.n_actions)

regret_sphere = []
regret_base = []

for t in range(T):
    context = env.sample_context()
    # True best action
    true_rewards = [env.reward(a, context, t) for a in range(env.n_actions)]
    optimal = max(true_rewards)

    # Spherepaths agent
    a_s = sphere.select_action(context)
    r_s = env.reward(a_s, context, t)
    sphere.update(a_s, context, r_s)
    sphere.maybe_switch_geometry()
    regret_sphere.append(optimal - r_s)

    # Baseline
    a_b = baseline.select_action()
    r_b = env.reward(a_b, context, t)
    baseline.update(a_b, r_b)
    regret_base.append(optimal - r_b)

# -----------------------------
# Plot results
# -----------------------------
plt.figure()
plt.plot(np.cumsum(regret_sphere), label="Spherepaths MVP")
plt.plot(np.cumsum(regret_base), label="Epsilon-Greedy")
plt.xlabel("Time")
plt.ylabel("Cumulative Regret")
plt.legend()
plt.title(f"Geometry switches: {sphere.switch_count}")
plt.show()
