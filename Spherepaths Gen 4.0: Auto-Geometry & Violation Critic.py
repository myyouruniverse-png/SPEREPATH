# Spherepaths Generation 4.0 - Theoretical & Algorithmic Evolution
# Foco: Meta-Aprendizado de Geometria (Auto-Geometry) e Crítico de Violação
# Autor: João Vitor Perazzolo / Refinamentos: Gemini

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import beta

np.random.seed(101)

# ========== 1. FOUNDATIONS (Reutilizando V3.1) ==========

class GeometricSpace:
    def transform(self, x): raise NotImplementedError
    def inner_product(self, u, v): raise NotImplementedError

class EuclideanSpace(GeometricSpace):
    def transform(self, x): return x
    def inner_product(self, u, v): return np.dot(u, v)

class SphericalSpace(GeometricSpace):
    def transform(self, x):
        norm = np.linalg.norm(x)
        return x / norm if norm > 1e-8 else x
    def inner_product(self, u, v): return np.dot(u, v)

class HyperbolicSpace(GeometricSpace):
    def transform(self, x):
        norm_sq = np.sum(x**2)
        norm_sq = np.clip(norm_sq, 0, 0.99)
        t = (1 + norm_sq) / (1 - norm_sq + 1e-8)
        return np.concatenate([[t], x])
    def inner_product(self, u, v):
        if len(u) > 0 and len(v) > 0:
            return -u[0] * v[0] + np.sum(u[1:] * v[1:])
        return np.dot(u, v)

class DistortedSpace(GeometricSpace):
    """Representa a Violação Geométrica (Warping não-linear)"""
    def transform(self, x): return np.tanh(x) # Violação não-linear
    def inner_product(self, u, v): return np.dot(u, v)

GEOMETRY_SPACES = {
    "euclidean": EuclideanSpace(),
    "spherical": SphericalSpace(),
    "hyperbolic": HyperbolicSpace(),
    "violation": DistortedSpace(),
}

# ========== 2. NEW: META-GEOMETRY LEARNER (Thompson Sampling) ==========

class MetaGeometryLearner:
    """
    Substitui as regras manuais 'if/else'.
    Aprende qual geometria aplicar usando Thompson Sampling (distribuição Beta/Dirichlet).
    """
    def __init__(self, geometries):
        self.geometries = geometries
        # Mantém uma distribuição Beta (alpha, beta) para cada geometria
        # Alpha = Sucessos (ganho de reward), Beta = Falhas
        self.beliefs = {g: {'alpha': 1.0, 'beta': 1.0} for g in geometries}
        
        # Histórico de probabilidades para plotagem
        self.prob_history = {g: [] for g in geometries}

    def select_geometry(self):
        """Samplea da distribuição posterior para escolher a próxima geometria"""
        samples = {}
        for g in self.geometries:
            # Thompson Sampling: Amostra da Beta
            samples[g] = np.random.beta(self.beliefs[g]['alpha'], self.beliefs[g]['beta'])
        
        # Armazena probabilidades médias para visualização
        total = sum([self.beliefs[g]['alpha'] for g in self.geometries])
        for g in self.geometries:
            # Probabilidade esperada (média da Beta)
            expected_prob = self.beliefs[g]['alpha'] / (self.beliefs[g]['alpha'] + self.beliefs[g]['beta'])
            self.prob_history[g].append(expected_prob)
            
        return max(samples, key=samples.get)

    def update(self, geometry, reward_gain):
        """
        Atualiza a crença baseada no 'lucro' obtido pela geometria.
        reward_gain > 0: Sucesso (incrementa alpha)
        reward_gain <= 0: Falha (incrementa beta)
        """
        sensitivity = 0.5 # Taxa de aprendizado
        
        if reward_gain > 0:
            # Sucesso: A geometria melhorou a performance
            self.beliefs[geometry]['alpha'] += (reward_gain * sensitivity)
        else:
            # Falha: A geometria performou pior ou igual
            self.beliefs[geometry]['beta'] += (abs(reward_gain) * sensitivity)
            
        # Decay (esquecimento gradual) para lidar com não-estacionariedade
        # Isso permite que o sistema mude de ideia se o ambiente mudar
        self.beliefs[geometry]['alpha'] *= 0.99
        self.beliefs[geometry]['beta'] *= 0.99
        
        # Evita colapso matemático
        self.beliefs[geometry]['alpha'] = max(0.1, self.beliefs[geometry]['alpha'])
        self.beliefs[geometry]['beta'] = max(0.1, self.beliefs[geometry]['beta'])

# ========== 3. NEW: VIOLATION CRITIC ==========

class ViolationCritic:
    """
    Teoria da Violação Produtiva:
    Avalia se o uso da geometria 'violation' (distorted) gerou valor real.
    """
    def __init__(self):
        self.violation_history = []
        self.productive_violations = 0
        self.total_violations = 0

    def evaluate(self, reward_gain):
        """Retorna True se a violação foi produtiva"""
        is_productive = reward_gain > 0.1 # Limiar de produtividade (significância)
        self.total_violations += 1
        if is_productive:
            self.productive_violations += 1
        
        self.violation_history.append(1 if is_productive else 0)
        return is_productive

    def success_rate(self):
        return self.productive_violations / max(1, self.total_violations)

# ========== 4. SPHERE AGENT GEN 4.0 ==========

def transfer_knowledge(A, b, from_geom, to_geom, context_dim):
    # Lógica de projeção V3.1 mantida
    if to_geom == "hyperbolic" and from_geom != "hyperbolic":
        n_actions = A.shape[0]
        A_new = np.zeros((n_actions, context_dim + 1, context_dim + 1))
        b_new = np.zeros((n_actions, context_dim + 1))
        for a in range(n_actions):
            A_new[a, 1:, 1:] = A[a]
            A_new[a, 0, 0] = 1.0
            b_new[a, 1:] = b[a]
        return A_new, b_new
    elif to_geom in ["spherical", "euclidean", "violation"] and from_geom == "hyperbolic":
        n_actions = A.shape[0]
        A_new = np.zeros((n_actions, context_dim, context_dim))
        b_new = np.zeros((n_actions, context_dim))
        for a in range(n_actions):
            A_new[a] = A[a, 1:, 1:]
            b_new[a] = b[a, 1:]
        return A_new, b_new
    return A.copy(), b.copy()

class SphereGen4:
    def __init__(self, n_actions, context_dim):
        self.n_actions = n_actions
        self.context_dim = context_dim
        
        # Learning State
        self.A = np.array([np.eye(context_dim) for _ in range(n_actions)])
        self.b = np.zeros((n_actions, context_dim))
        
        # Meta-Modules
        self.meta_learner = MetaGeometryLearner(list(GEOMETRY_SPACES.keys()))
        self.critic = ViolationCritic()
        
        # State Tracking
        self.current_geometry = "euclidean"
        self.geometry_lock = 0
        self.lock_period = 30 # "Stickiness": tempo mínimo em uma geometria
        
        # Performance Baseline (Exponential Moving Average)
        self.avg_reward = 0.0
        self.reward_baseline = 0.0

    def select_action(self, context):
        space = GEOMETRY_SPACES[self.current_geometry]
        ctx = space.transform(context)
        values = []
        for a in range(self.n_actions):
            A_inv = np.linalg.inv(self.A[a] + 1e-5 * np.eye(self.A[a].shape[0]))
            theta = A_inv @ self.b[a]
            mean = space.inner_product(theta, ctx)
            bonus = np.sqrt(max(space.inner_product(ctx, A_inv @ ctx), 1e-8))
            values.append(mean + bonus)
        return int(np.argmax(values))

    def update(self, action, context, reward, t):
        # 1. Update Base Parameters (LinUCB)
        space = GEOMETRY_SPACES[self.current_geometry]
        ctx = space.transform(context)
        self.A[action] += np.outer(ctx, ctx)
        self.b[action] += reward * ctx
        
        # 2. Compute Gain for Meta-Learning
        # Ganho = Performance atual vs Baseline histórica
        if t == 0: self.reward_baseline = reward
        self.reward_baseline = 0.95 * self.reward_baseline + 0.05 * reward
        
        # Gain instantâneo (com suavização)
        gain = reward - (self.reward_baseline - 0.05) # Pequeno bias positivo para encorajar
        
        # 3. Update Meta-Learner (apenas ao final de um período de lock ou periodicamente)
        self.meta_learner.update(self.current_geometry, gain)
        
        # 4. Update Violation Critic (se aplicável)
        if self.current_geometry == "violation":
            self.critic.evaluate(gain)

    def manage_geometry(self, t):
        """Decide se troca de geometria usando o Meta-Learner"""
        if self.geometry_lock > 0:
            self.geometry_lock -= 1
            return
            
        # Pergunta ao "cérebro" (Meta-Learner) qual a melhor geometria agora
        new_geometry = self.meta_learner.select_geometry()
        
        # Se o Crítico de Violação diz que violações são inúteis, vetamos a escolha 'violation'
        # a menos que a incerteza seja muito alta
        if new_geometry == "violation":
            success_rate = self.critic.success_rate()
            # Se taxa de sucesso < 20% e já tentamos bastante, evitamos
            if success_rate < 0.2 and self.critic.total_violations > 10:
                # Fallback para a segunda melhor (ou simplesmente mantém)
                if np.random.random() > 0.1: # 10% chance de tentar mesmo assim (curiosidade)
                    return 

        if new_geometry != self.current_geometry:
            # Transfer Knowledge
            self.A, self.b = transfer_knowledge(
                self.A, self.b, self.current_geometry, new_geometry, self.context_dim
            )
            self.current_geometry = new_geometry
            self.geometry_lock = self.lock_period # Trava por X passos para avaliar

# ========== 5. ENVIRONMENT (SCENARIO EVOLUTION) ==========

class EvolutionEnv:
    def __init__(self, n_actions=8, context_dim=2):
        self.n_actions = n_actions
        self.context_dim = context_dim
        # Pesos latentes
        self.weights_linear = np.random.randn(n_actions, context_dim)
        self.weights_hierarchy = np.random.randn(n_actions, context_dim) * 3.0

    def sample_context(self, t):
        # O ambiente evolui: 
        # Fase 1 (0-600): Problema Linear Simples
        # Fase 2 (600-1200): Expansão Hierárquica (Magnitude aumenta)
        # Fase 3 (1200+): Caos Não-Linear (Violação necessária)
        base_ctx = np.random.randn(self.context_dim)
        
        if t < 600:
            return base_ctx # Padrão
        elif t < 1200:
            return base_ctx * (1 + (t-600)/200) # Expansão
        else:
            return base_ctx # Volta ao normal, mas a recompensa muda

    def reward(self, action, context, t):
        # Recompensa baseada na fase
        if t < 600:
            # Tarefa Euclidiana/Esférica
            return np.cos(np.dot(self.weights_linear[action], context)) + 0.1*np.random.randn()
        elif t < 1200:
            # Tarefa Hiperbólica (depende da magnitude/hierarquia)
            norm = np.linalg.norm(context)
            # Recompensa alta apenas se cobrir grandes volumes
            r = np.dot(self.weights_hierarchy[action], context) / (1 + norm) 
            return np.tanh(r) + 0.1*np.random.randn()
        else:
            # Tarefa 'Impossível' (Requer Violação/Warping)
            # A recompensa segue uma lógica distorcida (tanh) dos pesos
            raw = np.dot(self.weights_linear[action], context)
            # Função de recompensa altamente não-convexa
            return np.sin(raw * 3) * np.tanh(raw) + 0.1*np.random.randn()

# ========== 6. EXECUTION ==========

T = 1800
env = EvolutionEnv()
agent = SphereGen4(env.n_actions, env.context_dim)

history_geo = []
history_rewards = []
prob_history_stack = {g: [] for g in GEOMETRY_SPACES}

print("Iniciando Simulação Evolutiva (Gen 4.0)...")

for t in range(T):
    ctx = env.sample_context(t)
    
    # Select & Act
    action = agent.select_action(ctx)
    reward = env.reward(action, ctx, t)
    
    # Update & Learn
    agent.update(action, ctx, reward, t)
    agent.manage_geometry(t)
    
    history_geo.append(agent.current_geometry)
    history_rewards.append(reward)
    
    # Store Meta-Learner Beliefs
    for g in GEOMETRY_SPACES:
        # Recupera a probabilidade média histórica do learner
        prob_history_stack[g].append(agent.meta_learner.prob_history[g][-1] if agent.meta_learner.prob_history[g] else 0)

# ========== 7. VISUALIZATION ==========

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

# Plot 1: Probabilidade de Crença do Meta-Learner (O "Cérebro")
ax1.set_title("Evolução da Meta-Política: Probabilidade de Escolha de Cada Geometria")
x = np.arange(T)
y_stack = [prob_history_stack[g] for g in GEOMETRY_SPACES.keys()]
labels = list(GEOMETRY_SPACES.keys())
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'] # Euc, Sph, Hyp, Vio

ax1.stackplot(x, y_stack, labels=labels, colors=colors, alpha=0.8)
ax1.axvline(600, color='white', linestyle='--', alpha=0.5, label='Início Fase Hierárquica')
ax1.axvline(1200, color='white', linestyle='--', alpha=0.5, label='Início Fase Caótica')
ax1.legend(loc='upper left')
ax1.set_ylabel("Probabilidade de Adoção P(G)")

# Plot 2: Geometria Ativa e Recompensa
# Mapear geometrias para inteiros
geo_map = {g: i for i, g in enumerate(GEOMETRY_SPACES.keys())}
geo_vals = [geo_map[g] for g in history_geo]

ax2.set_title("Geometria Ativa (Real) e Recompensa Instantânea")
ax2.scatter(x, geo_vals, c=[colors[i] for i in geo_vals], s=5, marker='s', label='Geometria Ativa')
ax2.set_yticks(list(geo_map.values()))
ax2.set_yticklabels(list(geo_map.keys()))

# Overlay Reward (Smoothed)
reward_smooth = np.convolve(history_rewards, np.ones(50)/50, mode='same')
ax2_r = ax2.twinx()
ax2_r.plot(x, reward_smooth, color='black', alpha=0.6, linewidth=1.5, label='Avg Reward')
ax2_r.set_ylabel("Recompensa Média")

plt.tight_layout()
plt.savefig("spherepaths_gen4_auto_evolution.png")
plt.show()

# Report
print("\n" + "="*60)
print("RELATÓRIO DE EVOLUÇÃO (GEN 4.0)")
print("="*60)
print(f"Total Steps: {T}")
print("\nCrença Final do Meta-Learner (Preferência Geométrica):")
total_alpha = sum([agent.meta_learner.beliefs[g]['alpha'] for g in GEOMETRY_SPACES])
for g in GEOMETRY_SPACES:
    prob = agent.meta_learner.beliefs[g]['alpha'] / total_alpha
    print(f"  {g.upper()}: {prob:.2%} (Alpha: {agent.meta_learner.beliefs[g]['alpha']:.1f})")

print("\nAnálise do Crítico de Violação:")
print(f"  Total de Violações Tentadas: {agent.critic.total_violations}")
print(f"  Violações Produtivas: {agent.critic.productive_violations}")
print(f"  Taxa de Sucesso Criativo: {agent.critic.success_rate():.1%}")

print(f"\nGráfico salvo em: spherepaths_gen4_auto_evolution.png")
print("="*60)