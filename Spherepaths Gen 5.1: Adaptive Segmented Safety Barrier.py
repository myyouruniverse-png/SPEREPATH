# Spherepaths Gen 5.1 - Adaptive Segmented Safety Barrier
# Refinamento: Barreiras distintas para VIPs e Controle Dinâmico de Ameaça

import numpy as np
import matplotlib.pyplot as plt
from collections import deque

np.random.seed(42)

# ========== 1. ADAPTIVE BARRIER LOGIC ==========

class AdaptiveComplianceBarrier:
    """
    Control Barrier Function (CBF) Segmentada.
    Gerencia dois 'Safe Sets' simultâneos:
    - Set VIP: Tolerância a erro quase zero.
    - Set Retail: Tolerância padrão.
    """
    def __init__(self, vip_limit=0.01, retail_limit=0.05, window=200):
        self.limits = {
            'vip': vip_limit,      # Max 1% FPR
            'retail': retail_limit # Max 5% FPR
        }
        # Histórico de erros (1=Falso Positivo, 0=Acerto/TN)
        self.history = {
            'vip': deque(maxlen=window),
            'retail': deque(maxlen=window)
        }
        self.attack_mode = False

    def update_threat_level(self, geometry_type):
        """
        Se o sistema mudou para Hiperbólico, assume-se alta ameaça/ataque.
        Relaxamos a barreira temporariamente para não sermos atropelados pela fraude.
        """
        self.attack_mode = (geometry_type == "hyperbolic")

    def record_outcome(self, is_vip, is_false_positive):
        segment = 'vip' if is_vip else 'retail'
        self.history[segment].append(1 if is_false_positive else 0)

    def get_barrier_status(self, is_vip):
        segment = 'vip' if is_vip else 'retail'
        if len(self.history[segment]) == 0: return 0.05 # Start safe
        
        current_fpr = np.mean(self.history[segment])
        base_limit = self.limits[segment]
        
        # Relaxamento Dinâmico: Se sob ataque, toleramos +2% de erro no Varejo
        # VIPs nunca sofrem relaxamento (Experiência do cliente é sagrada)
        if self.attack_mode and not is_vip:
            base_limit += 0.02 
            
        # h(x) = Limit - Current_FPR
        return base_limit - current_fpr

    def filter_action(self, proposed_action, model_confidence, is_vip):
        """
        O Filtro decide se VETA o bloqueio.
        """
        if proposed_action == 0: return 0 # Allow é sempre seguro para FPR
        
        h_val = self.get_barrier_status(is_vip)
        
        # Lógica de Intervenção
        if h_val < 0: # Barreira Violada! Estamos bloqueando gente demais.
            
            # Para VIPs: Só permite bloquear se a certeza for absoluta (>99.5%)
            if is_vip:
                if model_confidence < 0.995:
                    return 0 # FORÇA ALLOW (Salva o VIP)
            
            # Para Varejo: Permite bloquear se tiver certeza razoável (>90%)
            else:
                if model_confidence < 0.90:
                    return 0 # FORÇA ALLOW
                    
        return proposed_action # Mantém a decisão do agente

# ========== 2. SIMULATION UPDATE ==========

# Simulador simplificado para focar na lógica da barreira
def run_segmented_simulation():
    # Setup
    barrier = AdaptiveComplianceBarrier(vip_limit=0.015, retail_limit=0.05)
    
    # Métricas
    history = {
        'h_vip': [], 
        'h_retail': [], 
        'vip_blocks_prevented': 0,
        'retail_blocks_prevented': 0
    }
    
    print("Simulando Fluxo Misto (10% VIP, 90% Varejo)...")
    
    for t in range(3000):
        # 1. Gera Contexto
        is_vip = np.random.random() < 0.10 # 10% base VIP
        
        # Simula Geometria Ativa (Ataque entre 1500-2000)
        is_attack = (1500 <= t <= 2000)
        geometry = "hyperbolic" if is_attack else "euclidean"
        barrier.update_threat_level(geometry)
        
        # 2. Simula Decisão do Agente (Spherepaths)
        # Vamos simular um agente "agressivo" que quer bloquear muito durante o ataque
        if is_attack:
            proposed_action = 1 if np.random.random() < 0.3 else 0 # Bloqueia 30%
            confidence = np.random.uniform(0.80, 0.99) # Confiança variável
        else:
            proposed_action = 1 if np.random.random() < 0.05 else 0
            confidence = np.random.uniform(0.90, 1.0)
            
        # 3. Filtro de Segurança (A Mágica Acontece Aqui)
        final_action = barrier.filter_action(proposed_action, confidence, is_vip)
        
        # Conta intervenções
        if proposed_action == 1 and final_action == 0:
            if is_vip: history['vip_blocks_prevented'] += 1
            else: history['retail_blocks_prevented'] += 1
            
        # 4. Simula Resultado Real (Label)
        # Assumimos que 90% dos bloqueios propostos eram Falsos Positivos (pior caso)
        # para testar se a barreira segura a onda.
        actual_fraud = 0 if np.random.random() < 0.9 else 1
        
        # Registra no histórico da barreira
        if final_action == 1 and actual_fraud == 0:
            is_fp = True
        else:
            is_fp = False
            
        barrier.record_outcome(is_vip, is_fp)
        
        # Logs
        history['h_vip'].append(barrier.get_barrier_status(True))
        history['h_retail'].append(barrier.get_barrier_status(False))

    return history

# ========== 3. VISUALIZATION ==========

hist = run_segmented_simulation()

plt.figure(figsize=(12, 6))

# Plot VIP Barrier Status
plt.plot(hist['h_vip'], color='gold', label='Margem de Segurança VIP (Meta: 1%)', linewidth=2)
# Plot Retail Barrier Status
plt.plot(hist['h_retail'], color='blue', alpha=0.6, label='Margem de Segurança Varejo (Meta: 5%)')

# Zona de Ataque
plt.axvspan(1500, 2000, color='red', alpha=0.1, label='Ataque (Modo Hiperbólico)')

# Linha de Perigo
plt.axhline(0, color='red', linestyle='--', label='Violação de Compliance')

plt.title("Gen 5.1: Barreira Adaptativa Segmentada (VIP vs. Varejo)")
plt.ylabel("Distância da Violação h(x)")
plt.xlabel("Transações")
plt.legend()
plt.grid(True, alpha=0.3)
plt.savefig("spherepaths_gen5_1_segmented_barrier.png")
plt.show()

print("\n" + "="*60)
print("RELATÓRIO DE REFINAMENTO (GEN 5.1)")
print("="*60)
print(f"VIPs Salvos (Bloqueio Indevido Prevenido): {hist['vip_blocks_prevented']}")
print(f"Varejo Salvos: {hist['retail_blocks_prevented']}")
print("-" * 30)
print("Análise:")
print("1. Observe como a linha Dourada (VIP) se mantém mais alta (mais segura).")
print("2. Durante o ataque (Vermelho), a barreira VIP não relaxa.")
print("3. A barreira de Varejo oscila mais, permitindo combater a fraude.")
print("="*60)
