# Spherepaths Generation 7.0 - Organic Swarm Ecosystem
# Funcionalidades: Economia de Energia, Nascimento/Morte, Comunicação Lateral
# Autor: João Vitor Perazzolo / Desenvolvimento: Gemini

import numpy as np
import matplotlib.pyplot as plt
from scipy.special import softmax

np.random.seed(99)

# ========== 1. GEOMETRIC SPACES (MANTIDO DA GEN 6.1) ==========

class EuclideanSpace:
    def transform(self, x): return x
    def inner_product(self, u, v): return np.dot(u, v)

class AdaptiveHyperbolicSpace:
    def __init__(self, initial_c=1.0):
        self.c = initial_c
    def transform(self, x):
        c_safe = max(self.c, 1e-4)
        limit_r = 1.0 / np.sqrt(c_safe)
        norm_sq = np.sum(x**2)
        norm_sq = np.clip(norm_sq, 0, (limit_r**2) * 0.99)
        denom = max(1 - c_safe * norm_sq, 1e-6)
        t = (1 + c_safe * norm_sq) / denom
        result = np.concatenate([[t], x])
        result = np.nan_to_num(result, nan=1.0, posinf=100.0, neginf=-100.0)
        result = np.clip(result, -1e6, 1e6)
        return result
    def inner_product(self, u, v):
        c_safe = max(self.c, 1e-4)
        result = -(1.0/c_safe) * u[0] * v[0] + np.dot(u[1:], v[1:])
        result = np.nan_to_num(result, nan=0.0, posinf=100.0, neginf=-100.0)
        result = np.clip(result, -1e6, 1e6)
        return result

# ========== 2. ORGANIC SPHERE (WITH SOCIAL SKILLS) ==========

class OrganicSphere:
    def __init__(self, sphere_id, n_actions, dim, geometry_type="euclidean"):
        self.id = sphere_id
        self.geometry_type = geometry_type
        self.input_dim = dim + 1 if geometry_type == "hyperbolic" else dim
        self.n_actions = n_actions
        
        # Cérebro (LinUCB)
        self.thetas = np.zeros((n_actions, self.input_dim))
        self.As = np.array([np.eye(self.input_dim) for _ in range(n_actions)])
        
        # Metabolismo
        self.energy = 1.0          # Combustível vital
        self.age = 0               # Idade em steps
        self.reliability = 0.5     # Reputação

    def propose_vote(self, context, space):
        # Lógica de Voto Gen 6.1
        ctx = space.transform(context)
        if len(ctx) != self.input_dim: return 0, 0.0
        
        scores = []
        for a in range(self.n_actions):
            try:
                A_inv = np.linalg.inv(self.As[a] + 1e-6 * np.eye(self.input_dim))
                mean = space.inner_product(self.thetas[a], ctx)
                var = max(space.inner_product(ctx, A_inv @ ctx), 1e-8)
                score = mean + 0.5 * np.sqrt(var)
                score = np.nan_to_num(score, nan=0.0, posinf=100.0, neginf=-100.0)
                score = np.clip(score, -1e3, 1e3)
                scores.append(score)
            except:
                scores.append(0.0)
                
        if not scores: return 0, 0.0
        
        best_action = np.argmax(scores)
        strength = (max(scores) - min(scores)) * self.energy * self.reliability
        strength = np.nan_to_num(strength, nan=0.0, posinf=1.0, neginf=0.0)
        strength = np.clip(strength, 0.0, 1e3)
        
        return best_action, strength

    def update_metabolism(self, reward):
        self.age += 1
        # Custo metabólico basal: viver custa energia (-0.01)
        # Recompensa traz energia (+0.10)
        metabolic_cost = 0.01
        gain = 0.10 if reward > 0 else 0.0
        
        self.energy = self.energy - metabolic_cost + gain
        
        # Update Reliability
        target = 1.0 if reward > 0 else 0.0
        self.reliability = 0.95 * self.reliability + 0.05 * target

    def learn_from_mentor(self, mentor_sphere):
        """Comunicação Lateral: Copia suavemente parâmetros de um mentor"""
        # Só funciona se tiverem a mesma geometria (dimensões compatíveis)
        if self.geometry_type != mentor_sphere.geometry_type:
            return
            
        # Fator de Aprendizado Social (5%)
        alpha = 0.05 
        self.thetas = (1 - alpha) * self.thetas + alpha * mentor_sphere.thetas
        # Não copiamos a matriz A (incerteza), apenas o conhecimento (theta)

# ========== 3. ECOSYSTEM MANAGER ==========

class SwarmEcosystem:
    def __init__(self, n_spheres=20, n_actions=2, dim=5):
        self.dim = dim
        self.n_actions = n_actions
        self.spheres = []
        self.next_id = 0
        
        # Estatísticas do Ecossistema (ANTES de spawn_sphere!)
        self.stats = {
            'pop_euclidean': [],
            'pop_hyperbolic': [],
            'deaths': 0,
            'births': 0,
            'total_energy': []
        }
        
        self.hyp_space = AdaptiveHyperbolicSpace(initial_c=1.0)
        self.euc_space = EuclideanSpace()
        
        # População Inicial Mista
        for i in range(n_spheres):
            self.spawn_sphere()

    def spawn_sphere(self, preferred_geometry=None):
        """Nasce uma nova esfera. Se preferred_geometry for None, é aleatório."""
        if preferred_geometry is None:
            geom = "hyperbolic" if np.random.random() < 0.5 else "euclidean"
        else:
            # Mutação: 10% de chance de nascer diferente dos pais
            if np.random.random() < 0.10:
                geom = "euclidean" if preferred_geometry == "hyperbolic" else "hyperbolic"
            else:
                geom = preferred_geometry
                
        new_sphere = OrganicSphere(self.next_id, self.n_actions, self.dim, geom)
        self.spheres.append(new_sphere)
        self.next_id += 1
        self.stats['births'] += 1

    def step_economy(self):
        """Economia: Taxar os Ricos, Subsidiar os Pobres"""
        tax_pool = 0.0
        rich_spheres = [s for s in self.spheres if s.energy > 1.5]
        
        # Coleta Impostos (10% do excedente)
        for s in rich_spheres:
            tax = (s.energy - 1.5) * 0.10
            s.energy -= tax
            tax_pool += tax
            
        # Distribui Subsídio (Universal Basic Energy)
        if self.spheres and tax_pool > 0:
            subsidy = tax_pool / len(self.spheres)
            for s in self.spheres:
                s.energy += subsidy

    def step_lifecycle(self):
        """Pruning: Morte por falta de energia e Reposição"""
        # Identifica Mortos (Energia < 0.1)
        survivors = [s for s in self.spheres if s.energy > 0.1]
        deaths = len(self.spheres) - len(survivors)
        self.stats['deaths'] += deaths
        self.spheres = survivors
        
        # Reposição Populacional (Manter tamanho mínimo de 20)
        target_pop = 20
        if len(self.spheres) < target_pop:
            # Seleção Natural: Qual a geometria dominante entre os sobreviventes ricos?
            rich_hyp = sum(1 for s in self.spheres if s.geometry_type == "hyperbolic" and s.energy > 1.0)
            rich_euc = sum(1 for s in self.spheres if s.geometry_type == "euclidean" and s.energy > 1.0)
            
            dominant = "hyperbolic" if rich_hyp > rich_euc else "euclidean"
            if rich_hyp == rich_euc: dominant = None # Empate -> Aleatório
            
            while len(self.spheres) < target_pop:
                self.spawn_sphere(preferred_geometry=dominant)

    def step_social_learning(self):
        """Comunicação Lateral"""
        # Ordena por energia (Ranking Social)
        sorted_spheres = sorted(self.spheres, key=lambda s: s.energy, reverse=True)
        top_10_percent = sorted_spheres[:max(1, len(sorted_spheres)//10)]
        
        for s in self.spheres:
            # Só aprende se estiver mal (Energia < 0.8)
            if s.energy < 0.8:
                # Escolhe um mentor aleatório do Top 10%
                mentor = np.random.choice(top_10_percent)
                s.learn_from_mentor(mentor)

    def run_step(self, context, reward_oracle_func):
        # 1. Votação e Ação Coletiva (Mantido da Gen 6.1)
        vote_weights = np.zeros(self.n_actions)
        for s in self.spheres:
            space = self.hyp_space if s.geometry_type == "hyperbolic" else self.euc_space
            a, strg = s.propose_vote(context, space)
            a = int(np.clip(a, 0, self.n_actions - 1))
            strg = float(np.nan_to_num(strg, nan=0.0, posinf=1.0, neginf=0.0))
            strg = max(strg, 0.0)
            vote_weights[a] += strg
        
        # Validação de vote_weights
        vote_weights = np.nan_to_num(vote_weights, nan=1e-8, posinf=1.0, neginf=1e-8)
        vote_weights = np.clip(vote_weights, 0.0, 1e6)
        
        if np.sum(vote_weights) <= 0:
            vote_weights = np.ones(self.n_actions) / self.n_actions
            
        try:
            probs = softmax(vote_weights)
            probs = np.nan_to_num(probs, nan=1e-8, posinf=1.0, neginf=1e-8)
            probs = np.clip(probs, 1e-8, 1.0)
            probs = probs / np.sum(probs)
        except:
            probs = np.ones(self.n_actions) / self.n_actions
            
        collective_action = np.random.choice(self.n_actions, p=probs)
        
        # 2. Recompensa Real
        reward = reward_oracle_func(collective_action)
        
        # 3. Atualização Individual (Cada esfera aprende localmente)
        for s in self.spheres:
            space = self.hyp_space if s.geometry_type == "hyperbolic" else self.euc_space
            
            # Update Theta
            try:
                ctx = space.transform(context)
                pred = space.inner_product(s.thetas[collective_action], ctx)
                err = reward - pred
                s.thetas[collective_action] += 0.05 * err * ctx
                s.As[collective_action] += np.outer(ctx, ctx)
            except:
                pass  # Skip update se houver erro numérico
            
            # Metabolismo responde à recompensa global
            s.update_metabolism(reward)

        # 4. Dinâmicas Orgânicas
        self.step_economy()      # Redistribui riqueza
        self.step_social_learning() # Pobres aprendem com ricos
        self.step_lifecycle()    # Mortes e Nascimentos
        
        # 5. Aprendizado de Métrica (Curvatura)
        hyp_energies = [s.energy for s in self.spheres if s.geometry_type == "hyperbolic"]
        euc_energies = [s.energy for s in self.spheres if s.geometry_type == "euclidean"]
        
        hyp_e = np.mean(hyp_energies) if hyp_energies else 0
        euc_e = np.mean(euc_energies) if euc_energies else 0
        
        if hyp_e > euc_e: 
            self.hyp_space.c += 0.01
        else: 
            self.hyp_space.c -= 0.01
        self.hyp_space.c = np.clip(self.hyp_space.c, 0.1, 5.0)

        # Logs
        self.stats['pop_euclidean'].append(sum(1 for s in self.spheres if s.geometry_type == "euclidean"))
        self.stats['pop_hyperbolic'].append(sum(1 for s in self.spheres if s.geometry_type == "hyperbolic"))
        self.stats['total_energy'].append(sum(s.energy for s in self.spheres))

# ========== 4. SIMULATION RUNNER ==========

def run_ecosystem():
    eco = SwarmEcosystem(n_spheres=20)
    T = 3000
    
    print("Iniciando Ecossistema Gen 7.0...")
    print("Fase 1 (0-1000): Ambiente Linear (Euclidiano Favorecido)")
    print("Fase 2 (1000-3000): Ambiente Hierárquico (Hiperbólico Favorecido)")
    
    for t in range(T):
        ctx = np.random.randn(5)
        
        # Cenário Evolutivo:
        # 0-1000: Linear (Fácil para Euclidiano)
        # 1000-3000: Hierárquico Extremo (Exige Hiperbólico)
        if t < 1000:
            label = 1 if ctx[0] > 0 else 0
        else:
            label = 1 if np.linalg.norm(ctx) > 1.5 else 0
            
        def oracle(action): 
            return 1.0 if action == label else -1.0
        
        eco.run_step(ctx, oracle)
        
        if (t + 1) % 500 == 0:
            print(f"  Step {t+1}: Pop={len(eco.spheres)}, Energy={sum(s.energy for s in eco.spheres):.1f}")

    # Plotting
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
    
    # 1. Dinâmica Populacional
    x = np.arange(len(eco.stats['pop_euclidean']))
    ax1.stackplot(x, 
                  eco.stats['pop_euclidean'], 
                  eco.stats['pop_hyperbolic'], 
                  labels=['Euclidean', 'Hyperbolic'],
                  colors=['#1f77b4', '#2ca02c'], alpha=0.8)
    ax1.set_title("Dinâmica Populacional (Evolução Darwiniana)")
    ax1.set_ylabel("Número de Esferas")
    ax1.legend(loc='upper left')
    ax1.axvline(1000, color='white', linestyle='--', linewidth=2, label='Mudança de Ambiente')
    ax1.grid(True, alpha=0.3)
    
    # 2. Energia Total do Sistema
    ax2.plot(eco.stats['total_energy'], color='gold', linewidth=1.5)
    ax2.set_title("Energia Total do Ecossistema")
    ax2.set_ylabel("Energia Acumulada")
    ax2.set_xlabel("Gerações (Steps)")
    ax2.axvline(1000, color='red', linestyle='--', linewidth=2)
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig("spherepaths_gen7_ecosystem.png", dpi=150)
    plt.show()
    
    print("\n" + "="*60)
    print("RELATÓRIO DO ECOSSISTEMA (GEN 7.0)")
    print("="*60)
    print(f"População Final: {len(eco.spheres)} esferas")
    print(f"  - Euclidean: {eco.stats['pop_euclidean'][-1]}")
    print(f"  - Hyperbolic: {eco.stats['pop_hyperbolic'][-1]}")
    print("-" * 30)
    print(f"Total de Mortes (Seleção Natural): {eco.stats['deaths']}")
    print(f"Total de Nascimentos: {eco.stats['births']}")
    print("-" * 30)
    print("Análise:")
    print("Se o gráfico de população mudou de cor (Azul -> Verde) após t=1000,")
    print("a Seleção Natural funcionou: Euclidianos morreram de fome,")
    print("e Hiperbólicos prosperaram e reproduziram-se.")
    print("="*60)

run_ecosystem()
