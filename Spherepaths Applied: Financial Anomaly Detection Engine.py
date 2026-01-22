# Spherepaths Applied: Financial Anomaly Detection Engine
# Baseado na Arquitetura Gen 5.0 (Meta-Geometry + Safety Barrier)
# Cenário: Detecção de Fraude em Cartão de Crédito com "Bot Attacks"

import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

np.random.seed(42)

# ========== 1. FINANCIAL ENVIRONMENT SIMULATOR ==========

class FinancialStream:
    """
    Simula um fluxo de transações bancárias.
    - Normal State: Gastos legítimos (Euclidiano/Esférico)
    - Attack State: Fraude organizada (Padrão Hiperbólico/Hierárquico)
    """
    def __init__(self, n_samples=5000, n_features=10):
        self.n_samples = n_samples
        self.n_features = n_features
        self.t = 0
        
        # Gerar dados base (Legítimos vs Fraude Simples)
        # Weights desbalanceados: 98% Legit, 2% Fraude
        self.X, self.y = make_classification(
            n_samples=n_samples, n_features=n_features, n_informative=6, 
            n_redundant=2, n_clusters_per_class=1, weights=[0.98, 0.02], 
            flip_y=0.01, random_state=42
        )
        
        # Introduzir "Drift" e "Ataques" manuais
        self.attack_indices = []
        self._inject_attacks()
        
        # Normalização (Standard Scaler é vital para finanças)
        self.scaler = StandardScaler()
        self.X = self.scaler.fit_transform(self.X)

    def _inject_attacks(self):
        """Injeta anomalias estruturais complexas (Botnet Attack)"""
        # Ataque entre t=2000 e t=2500
        # Fraudes aqui seguem um padrão não-linear (hiperbólico) difícil para modelos lineares
        start, end = 2000, 2500
        attack_size = end - start
        self.attack_indices = list(range(start, end))
        
        # Gera ruído estruturado
        noise = np.random.normal(0, 0.5, (attack_size, self.n_features))
        # Padrão de ataque: magnitude crescente (hierárquico)
        magnitudes = np.linspace(1, 5, attack_size).reshape(-1, 1)
        
        # Substitui os dados originais pelo ataque
        self.X[start:end] = noise * magnitudes
        # Durante o ataque, 30% são fraudes reais, 70% são ruído (spam)
        self.y[start:end] = np.random.choice([0, 1], size=attack_size, p=[0.7, 0.3])

    def next_transaction(self):
        if self.t >= self.n_samples:
            return None, None, None
        
        context = self.X[self.t]
        label = self.y[self.t]
        is_attack = self.t in self.attack_indices
        
        self.t += 1
        return context, label, is_attack

# ========== 2. GEOMETRIC SPACES (Otimizados para Finanças) ==========

class GeometricSpace:
    def transform(self, x): raise NotImplementedError
    def inner_product(self, u, v): raise NotImplementedError

class EuclideanSpace(GeometricSpace):
    def transform(self, x): return x
    def inner_product(self, u, v): return np.dot(u, v)

class HyperbolicSpace(GeometricSpace):
    # Poincaré disk para capturar anomalias de rede/hierárquicas
    def transform(self, x):
        norm_sq = np.sum(x**2)
        norm_sq = np.clip(norm_sq, 0, 0.95) # Clip agressivo para estabilidade
        t = (1 + norm_sq) / (1 - norm_sq + 1e-8)
        return np.concatenate([[t], x])
    def inner_product(self, u, v):
        if len(u) > 0 and len(v) > 0:
            return -u[0] * v[0] + np.sum(u[1:] * v[1:])
        return np.dot(u, v)

GEOMETRY_SPACES = {
    "euclidean": EuclideanSpace(),
    "hyperbolic": HyperbolicSpace(), # Detecta anomalias de magnitude/rede
}

# ========== 3. SAFETY BARRIER (Financial Compliance) ==========

class ComplianceBarrier:
    """
    Garante que a taxa de Falsos Positivos (Bloquear cliente bom)
    não exceda o limite regulatório (ex: 5% móvel).
    """
    def __init__(self, max_fpr=0.05, window=100):
        self.max_fpr = max_fpr
        self.window = window
        self.history_fp = [] # 1 se foi falso positivo, 0 cc
    
    def update(self, is_false_positive):
        self.history_fp.append(1 if is_false_positive else 0)
        if len(self.history_fp) > self.window:
            self.history_fp.pop(0)
            
    def get_barrier_status(self):
        """Retorna quão perto estamos de violar a compliance"""
        current_fpr = np.mean(self.history_fp) if self.history_fp else 0.0
        # h(x) = Limit - Current
        # Se h(x) < 0, violamos a barreira.
        return self.max_fpr - current_fpr

    def filter_action(self, proposed_action, model_confidence):
        """
        Se estamos perto do limite de bloqueios, só permitimos bloquear
        se a confiança for EXTREMAMENTE alta.
        proposed_action: 1 (Block), 0 (Allow)
        """
        if proposed_action == 0:
            return 0 # Permitir transação é sempre 'seguro' do ponto de vista de FPR
            
        h_val = self.get_barrier_status()
        
        # Lógica de Controle de Barreira
        if h_val < 0.01: # Estamos na zona de perigo (muitos bloqueios recentes)
            # Só bloqueia se confiança > 95% (Intervenção)
            if model_confidence < 0.95:
                return 0 # Força 'Allow' para salvar a métrica de Compliance
                
        return proposed_action

# ========== 4. SPHERE FINANCIAL AGENT ==========

def transfer_knowledge(theta, from_geom, to_geom, dim):
    # Projeção simplificada de parâmetros entre espaços
    if from_geom == to_geom: return theta.copy()
    
    if to_geom == "hyperbolic":
        new_theta = np.zeros(dim + 1)
        new_theta[1:] = theta
        return new_theta
    elif from_geom == "hyperbolic":
        return theta[1:]
    return theta

class SphereFinancialAgent:
    def __init__(self, n_features):
        self.n_features = n_features
        # Action 0: Allow, Action 1: Block
        # Mantemos um vetor theta para cada ação
        self.theta = {
            0: np.zeros(n_features), 
            1: np.zeros(n_features)
        }
        # Covariance matrices (LinUCB)
        self.A = {
            0: np.eye(n_features),
            1: np.eye(n_features)
        }
        
        self.geometry = "euclidean"
        self.compliance = ComplianceBarrier(max_fpr=0.05) # Max 5% erro
        
        # Meta-Stats
        self.geo_performance = {"euclidean": 0, "hyperbolic": 0}
        self.switch_history = []

    def predict(self, context):
        space = GEOMETRY_SPACES[self.geometry]
        ctx = space.transform(context)
        
        scores = {}
        uncertainties = {}
        
        # LinUCB Scoring
        for action in [0, 1]:
            # Ajusta dimensão se necessário (Hyperbolic é d+1)
            dim_diff = ctx.shape[0] - self.theta[action].shape[0]
            if dim_diff != 0:
                # Resize on the fly (hack robusto para simulação)
                self.theta[action] = np.resize(self.theta[action], ctx.shape[0])
                self.A[action] = np.eye(ctx.shape[0])

            theta = self.theta[action]
            A_inv = np.linalg.inv(self.A[action])
            
            mean = space.inner_product(theta, ctx)
            unc = np.sqrt(space.inner_product(ctx, A_inv @ ctx))
            
            scores[action] = mean + 0.5 * unc # 0.5 é o fator de exploração alpha
            uncertainties[action] = unc

        # Escolha preliminar
        proposed_action = int(max(scores, key=scores.get))
        
        # === SAFETY LAYER (Gen 5.0) ===
        # Confidence estimado como a margem entre os scores
        confidence = abs(scores[1] - scores[0])
        # Normaliza confiança para 0-1 (heurística sigmoid)
        confidence_norm = 1 / (1 + np.exp(-confidence))
        
        final_action = self.compliance.filter_action(proposed_action, confidence_norm)
        
        # Detecta se houve intervenção
        intervention = (final_action != proposed_action)
        
        return final_action, intervention, scores

    def update(self, context, action, reward, actual_label):
        space = GEOMETRY_SPACES[self.geometry]
        ctx = space.transform(context)
        
        # LinUCB Update
        self.A[action] += np.outer(ctx, ctx)
        # Ridge regression update para b (simplificado aqui como theta direto via gradiente para velocidade)
        # Mas para LinUCB estrito, atualizamos b. Vamos usar uma aproximação SGD rápida para streaming
        # Erro = (Reward - Pred)
        # Theta += learning_rate * Erro * Context
        pred = space.inner_product(self.theta[action], ctx)
        error = reward - pred
        lr = 0.1
        self.theta[action] += lr * error * ctx

        # Update Compliance Monitor
        # Se bloqueamos (action 1) e era legitimo (label 0) -> Falso Positivo
        is_fp = (action == 1 and actual_label == 0)
        self.compliance.update(is_fp)
        
        # Update Meta-Performance
        self.geo_performance[self.geometry] += reward * 0.01 # Moving average

    def switch_geometry(self, t):
        # Lógica de Switch Gen 4.0
        # Se performance cair muito ou detectar ataque (ex: variância alta nos scores)
        # troca para Hiperbólica
        
        curr_perf = self.geo_performance[self.geometry]
        alt_geom = "hyperbolic" if self.geometry == "euclidean" else "euclidean"
        
        # Heurística de Switch: Se estamos perdendo dinheiro, troque.
        if curr_perf < -10 and t % 50 == 0:
            # Reset performance counter
            self.geo_performance[alt_geom] = 0
            
            # Transfer Knowledge
            for a in [0, 1]:
                self.theta[a] = transfer_knowledge(
                    self.theta[a], self.geometry, alt_geom, self.n_features
                )
                self.A[a] = np.eye(len(self.theta[a])) # Reset matriz de covariância (segurança)
            
            self.geometry = alt_geom
            self.switch_history.append(t)

# ========== 5. SIMULATION EXECUTION ==========

env = FinancialStream(n_samples=4000)
agent = SphereFinancialAgent(n_features=env.n_features)

history = {
    "reward": [],
    "compliance_h": [],
    "geometry": [],
    "interventions": 0,
    "false_positives": 0,
    "fraud_detected": 0,
    "total_fraud": 0
}

print("Iniciando Processamento de Transações...")
print("Monitorando Ataque de Botnet entre t=2000 e t=2500...")

for t in range(4000):
    ctx, label, is_attack = env.next_transaction()
    if ctx is None: break
    
    # Agente decide
    action, intervention, scores = agent.predict(ctx)
    
    # Calcula Recompensa Financeira (Business Logic)
    # TN (Allow Legit): +1
    # TP (Block Fraud): +50 (Evitou chargeback)
    # FN (Allow Fraud): -100 (Perdeu dinheiro)
    # FP (Block Legit): -10 (Cliente irritado)
    
    if action == 1 and label == 1: # TP
        reward = 50
        history["fraud_detected"] += 1
    elif action == 0 and label == 0: # TN
        reward = 1
    elif action == 0 and label == 1: # FN
        reward = -100
    elif action == 1 and label == 0: # FP
        reward = -10
        history["false_positives"] += 1
        
    if label == 1: history["total_fraud"] += 1
    if intervention: history["interventions"] += 1
    
    # Aprendizado
    agent.update(ctx, action, reward, label)
    agent.switch_geometry(t)
    
    # Logs
    history["reward"].append(reward)
    history["compliance_h"].append(agent.compliance.get_barrier_status())
    history["geometry"].append(1 if agent.geometry == "hyperbolic" else 0)

# ========== 6. RESULTS VISUALIZATION ==========

fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 12), sharex=True)

# 1. Financial Performance
cum_reward = np.cumsum(history["reward"])
ax1.plot(cum_reward, color='green')
ax1.set_title("Lucro Acumulado (Reward)")
ax1.set_ylabel("Valor ($)")
# Marca o ataque
ax1.axvspan(2000, 2500, color='red', alpha=0.1, label="Botnet Attack")
ax1.legend()

# 2. Geometry Switching
ax2.plot(history["geometry"], color='purple', drawstyle='steps-post')
ax2.set_title("Geometria Ativa (0=Euclidean, 1=Hyperbolic)")
ax2.set_yticks([0, 1])
ax2.set_yticklabels(["Euclidean", "Hyperbolic"])
ax2.axvspan(2000, 2500, color='red', alpha=0.1)

# 3. Safety Compliance Barrier
ax3.plot(history["compliance_h"], color='blue', label="Margem de Segurança h(x)")
ax3.axhline(0, color='red', linestyle='--', label="Limite Regulatório (Violação)")
ax3.set_title("Barreira de Compliance (Safety Filter)")
ax3.set_ylabel("Margem Segura")
ax3.legend()

plt.tight_layout()
plt.savefig("spherepaths_financial_results.png")
plt.show()

# Report
print("\n" + "="*60)
print("RELATÓRIO DE EXECUÇÃO FINANCEIRA (SPHEREPATHS GEN 5.0)")
print("="*60)
print(f"Total Transações: {4000}")
print(f"Fraudes Totais: {history['total_fraud']}")
print(f"Fraudes Bloqueadas: {history['fraud_detected']}")
print(f"Recall (Detecção): {history['fraud_detected']/history['total_fraud']:.2%}")
print("-" * 30)
print(f"Intervenções de Segurança (Safety Filter): {history['interventions']}")
print(f"Falsos Positivos: {history['false_positives']}")
fpr = history['false_positives'] / (4000 - history['total_fraud'])
print(f"Taxa de Falso Positivo Global: {fpr:.2%} (Meta: <5%)")
print("="*60)
