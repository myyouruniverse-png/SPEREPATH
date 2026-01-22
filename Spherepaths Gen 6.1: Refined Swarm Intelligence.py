# Spherepaths Generation 6.1 - Refined Swarm Intelligence
# Status: Code Reviewed & Optimized
# Melhorias: Estabilidade Numérica, Confiabilidade Dinâmica e Votação Softmax

import numpy as np
import matplotlib.pyplot as plt
from scipy.special import softmax

np.random.seed(42)

# ========== 1. GEOMETRIC SPACES ==========

class EuclideanSpace:
    """Espaço Euclidiano Padrão (Baseline)"""
    def transform(self, x): 
        return x
    
    def inner_product(self, u, v): 
        return np.dot(u, v)

class AdaptiveHyperbolicSpace:
    """
    Espaço Hiperbólico com Curvatura 'c' Aprendível.
    Segurança Numérica Reforçada.
    """
    def __init__(self, initial_c=1.0):
        self.c = initial_c
        
    def transform(self, x):
        # Proteção contra overflow de curvatura
        c_safe = max(self.c, 1e-4)
        
        # O raio do disco de Poincaré é 1/sqrt(c)
        limit_r = 1.0 / np.sqrt(c_safe)
        
        norm_sq = np.sum(x**2)
        # Clip agressivo para manter dentro do manifold (99% do raio)
        norm_sq = np.clip(norm_sq, 0, (limit_r**2) * 0.99)
        
        # Lorentz Boost (Embed in R^n+1)
        # t = sqrt(1 + c*r^2) / (1 - c*r^2) -> Aproximação de embedding
        # Fórmula ajustada para estabilidade:
        denom = 1 - c_safe * norm_sq
        denom = max(denom, 1e-6) # Evita divisão por zero
        
        t = (1 + c_safe * norm_sq) / denom
        result = np.concatenate([[t], x])
        
        # Validação de segurança
        result = np.nan_to_num(result, nan=1.0, posinf=100.0, neginf=-100.0)
        result = np.clip(result, -1e6, 1e6)  # Limita valores extremos
        
        return result

    def inner_product(self, u, v):
        # Produto de Minkowski Generalizado: ⟨u,v⟩ = -(1/c)u0v0 + u_i*v_i
        c_safe = max(self.c, 1e-4)
        spatial = np.dot(u[1:], v[1:])
        time = -(1.0/c_safe) * u[0] * v[0]
        result = time + spatial
        
        # Validação de segurança
        result = np.nan_to_num(result, nan=0.0, posinf=100.0, neginf=-100.0)
        result = np.clip(result, -1e6, 1e6)
        
        return result

# ========== 2. SWARM UNIT (SPHERE) ==========

class SwarmSphere:
    def __init__(self, sphere_id, n_actions, dim, geometry_type="euclidean"):
        self.id = sphere_id
        self.geometry_type = geometry_type
        # Dimensão d+1 para hiperbólico, d para euclidiano
        self.input_dim = dim + 1 if geometry_type == "hyperbolic" else dim
        self.n_actions = n_actions
        
        # Parâmetros de Aprendizado (LinUCB Distribuído)
        # Cada ação tem seu próprio vetor theta e matriz A
        self.thetas = np.zeros((n_actions, self.input_dim))
        self.As = np.array([np.eye(self.input_dim) for _ in range(n_actions)])
        
        # Estado do Enxame
        self.energy = 1.0       # "Saúde" da esfera (baseado em rewards recentes)
        self.reliability = 0.5  # "Reputação" no enxame (baseado em precisão)

    def propose_vote(self, context, space):
        """
        A esfera analisa o contexto e propõe um voto ponderado.
        Retorna: (best_action, vote_strength)
        """
        ctx = space.transform(context)
        
        # Validação de segurança do contexto
        ctx = np.nan_to_num(ctx, nan=0.0, posinf=100.0, neginf=-100.0)
        ctx = np.clip(ctx, -1e6, 1e6)
        
        # Verifica integridade dimensional
        if len(ctx) != self.input_dim:
            return 0, 0.0 # Voto nulo em caso de erro de dimensão

        scores = []
        for a in range(self.n_actions):
            try:
                # LinUCB Score
                A_inv = np.linalg.inv(self.As[a] + 1e-6 * np.eye(self.input_dim))
                
                # Produto Interno Geométrico
                mean = space.inner_product(self.thetas[a], ctx)
                
                # Incerteza (Variance)
                # FIX: Clip para evitar raiz de negativo em Minkowski
                variance = space.inner_product(ctx, A_inv @ ctx)
                variance = max(variance, 1e-8) 
                uncertainty = np.sqrt(variance)
                
                score = mean + 0.5 * uncertainty # Alpha=0.5 exploração
                # Validação do score
                score = np.nan_to_num(score, nan=0.0, posinf=100.0, neginf=-100.0)
                score = np.clip(score, -1e3, 1e3)
                scores.append(score)
            except:
                scores.append(0.0)  # Score padrão em caso de erro
            
        if not scores or all(np.isnan(s) for s in scores):
            return 0, 0.0  # Falha crítica
            
        best_action = int(np.argmax(scores))
        
        # A força do voto depende da confiança interna (Scores gap) e da reputação externa
        confidence = max(scores) - min(scores) # Gap entre melhor e pior
        confidence = np.nan_to_num(confidence, nan=0.0, posinf=1.0, neginf=0.0)
        confidence = np.clip(confidence, 0.0, 1e3)
        
        vote_strength = confidence * self.energy * self.reliability
        vote_strength = np.nan_to_num(vote_strength, nan=0.0, posinf=1.0, neginf=0.0)
        vote_strength = np.clip(vote_strength, 0.0, 1e3)
        
        return best_action, vote_strength

    def update(self, context, action, reward, space):
        """Aprendizado Local e Ajuste de Energia"""
        ctx = space.transform(context)
        if len(ctx) != self.input_dim: return
        
        # 1. Update LinUCB parameters
        self.As[action] += np.outer(ctx, ctx)
        
        # Update Theta (Ridge Regression incremental simplificada)
        # theta_new = theta_old + learning_rate * (reward - pred) * ctx
        pred = space.inner_product(self.thetas[action], ctx)
        error = reward - pred
        lr = 0.1 # Taxa de aprendizado rápido para o enxame
        self.thetas[action] += lr * error * ctx
        
        # 2. Update Energia (Sobrevivência)
        # Se reward positivo, ganha energia. Negativo, perde.
        self.energy = 0.95 * self.energy + 0.05 * (1.0 if reward > 0 else 0.0)
        
        # 3. Update Confiabilidade (Reputação)
        # Se a esfera votou na ação vencedora, confiabilidade sobe
        is_correct = (reward > 0)
        target_rel = 1.0 if is_correct else 0.0
        self.reliability = 0.9 * self.reliability + 0.1 * target_rel

# ========== 3. THE SWARM COLLECTIVE ==========

class SphereSwarm:
    def __init__(self, n_spheres=20, n_actions=2, dim=5):
        self.dim = dim
        self.n_actions = n_actions
        self.spheres = []
        
        # Cria população mista (50% Euclidiana, 50% Hiperbólica)
        for i in range(n_spheres):
            g = "hyperbolic" if i % 2 == 0 else "euclidean"
            self.spheres.append(SwarmSphere(i, n_actions, dim, g))
            
        self.hyp_space = AdaptiveHyperbolicSpace(initial_c=1.0)
        self.euc_space = EuclideanSpace()
        
        # Histórico
        self.history_c = []
        self.history_vote_share = [] # % de influência Hiperbólica

    def step(self, context):
        """
        Um passo de simulação do enxame.
        Retorna a ação de consenso e os metadados de votação.
        """
        # Agrega votos
        vote_weights = np.zeros(self.n_actions)
        hyp_influence = 0.0
        total_influence = 0.0
        
        for sphere in self.spheres:
            space = self.hyp_space if sphere.geometry_type == "hyperbolic" else self.euc_space
            
            action, strength = sphere.propose_vote(context, space)
            
            # Acumula votos (com validação)
            action = int(np.clip(action, 0, self.n_actions - 1))
            strength = float(np.nan_to_num(strength, nan=0.0, posinf=1.0, neginf=0.0))
            strength = max(strength, 0.0)  # Garante não-negatividade
            
            vote_weights[action] += strength
            
            # Rastreia influência por geometria
            total_influence += strength
            if sphere.geometry_type == "hyperbolic":
                hyp_influence += strength
        
        # Validação final do vote_weights
        vote_weights = np.nan_to_num(vote_weights, nan=1e-8, posinf=1.0, neginf=1e-8)
        vote_weights = np.clip(vote_weights, 0.0, 1e6)  # Remove negativos
        
        # Se todos os votos forem zero, usa distribuição uniforme
        if np.sum(vote_weights) <= 0:
            vote_weights = np.ones(self.n_actions) / self.n_actions
                
        # Consenso Softmax (Probabilístico para evitar empates duros)
        try:
            probs = softmax(vote_weights)
            # Validação de probabilidades
            probs = np.nan_to_num(probs, nan=1e-8, posinf=1.0, neginf=1e-8)
            probs = np.clip(probs, 1e-8, 1.0)  # Evita prob zero ou > 1
            probs = probs / np.sum(probs)  # Renormaliza
        except:
            probs = np.ones(self.n_actions) / self.n_actions  # Fallback seguro
        
        final_action = np.random.choice(self.n_actions, p=probs)
        
        # Métricas de Influência
        hyp_share = hyp_influence / (total_influence + 1e-8)
        hyp_share = np.nan_to_num(hyp_share, nan=0.5, posinf=1.0, neginf=0.0)
        hyp_share = np.clip(hyp_share, 0.0, 1.0)
        self.history_vote_share.append(hyp_share)
        
        return final_action

    def learn(self, context, action, reward):
        """O enxame aprende coletivamente"""
        
        # 1. Aprendizado Individual das Esferas
        for sphere in self.spheres:
            space = self.hyp_space if sphere.geometry_type == "hyperbolic" else self.euc_space
            # Todas aprendem com o resultado, mesmo as que votaram contra
            # (Counterfactual learning)
            sphere.update(context, action, reward, space)
            
        # 2. Aprendizado de Métrica (Curvatura)
        self._evolve_curvature()
        
    def _evolve_curvature(self):
        """
        Ajusta a curvatura 'c' baseada na performance relativa.
        Se as esferas Hiperbólicas têm mais Energia média, o espaço curva-se mais.
        """
        hyp_energy = np.mean([s.energy for s in self.spheres if s.geometry_type == "hyperbolic"])
        euc_energy = np.mean([s.energy for s in self.spheres if s.geometry_type == "euclidean"])
        
        # Diferencial de Performance
        delta = hyp_energy - euc_energy
        
        # Taxa de aprendizado da métrica
        metric_lr = 0.05
        
        # Update
        self.hyp_space.c += metric_lr * delta
        
        # Termo de Relaxamento (Evita extremos se a vantagem for pequena)
        if abs(delta) < 0.05:
            self.hyp_space.c *= 0.995 # Decai suavemente para 0 se neutro
            
        # Limites físicos de estabilidade
        self.hyp_space.c = np.clip(self.hyp_space.c, 0.1, 8.0)
        self.history_c.append(self.hyp_space.c)

# ========== 4. TEST RUNNER ==========

def run_perfect_swarm():
    # Configuração
    swarm = SphereSwarm(n_spheres=30, n_actions=2, dim=5)
    T = 2500
    
    rewards = []
    
    print("Spherepaths V6.1: Executando Enxame Refinado...")
    
    for t in range(T):
        # Gera Contexto
        raw_ctx = np.random.randn(5)
        
        # --- CENÁRIO DE TESTE DINÂMICO ---
        # t 0-1000: Linear (Euclidiano ganha)
        # t 1000-2500: Hierárquico/Norma (Hiperbólico deve ganhar)
        if t < 1000:
            # Separação simples no eixo 0
            label = 1 if raw_ctx[0] > 0.2 else 0
        else:
            # Separação por magnitude (Norma) - Difícil para linear
            norm = np.linalg.norm(raw_ctx)
            label = 1 if norm > 1.8 else 0
            
        # Agente Atua
        action = swarm.step(raw_ctx)
        
        # Recompensa
        r = 1 if action == label else -1
        rewards.append(r)
        
        # Agente Aprende
        swarm.learn(raw_ctx, action, r)

    # Visualization
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 12), sharex=True)
    
    # 1. Performance
    smooth_r = np.convolve(rewards, np.ones(100)/100, mode='same')
    ax1.plot(smooth_r, color='black', label='Média Móvel de Recompensa')
    ax1.set_title("Performance de Decisão Coletiva")
    ax1.set_ylabel("Reward Médio")
    ax1.axvline(1000, color='r', linestyle='--', label='Mudança de Cenário')
    ax1.legend()
    
    # 2. Curvatura
    ax2.plot(swarm.history_c, color='purple', linewidth=2)
    ax2.set_title("Curvatura Hiperbólica Aprendida (c)")
    ax2.set_ylabel("Valor c")
    ax2.axvline(1000, color='r', linestyle='--')
    
    # 3. Influência do Voto
    ax3.plot(swarm.history_vote_share, color='green', alpha=0.7)
    ax3.set_title("Influência do Voto Hiperbólico (% do Total)")
    ax3.set_ylabel("Share de Influência")
    ax3.set_xlabel("Steps")
    ax3.axvline(1000, color='r', linestyle='--')
    ax3.axhline(0.5, color='gray', linestyle=':')
    
    plt.tight_layout()
    plt.savefig("spherepaths_gen6_1_perfect.png")
    plt.show()

run_perfect_swarm()
