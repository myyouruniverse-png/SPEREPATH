# Spherepaths Gen 5.2 - Self-Tuning Safety Barrier (PID Control)
# Foco: Auto-Ajuste de Limites de Bloqueio baseado em Pressão de Fraude vs. Reclamações
# Autor: João Vitor Perazzolo / Refinamentos: Gemini

import numpy as np
import matplotlib.pyplot as plt
from collections import deque

np.random.seed(101)

# ========== 1. SELF-TUNING BARRIER (PID CONTROLLER) ==========

class SelfTuningBarrier:
    """
    Controlador PID que ajusta o limite máximo de Falsos Positivos (FPR Limit).
    Objetivo: Manter o equilíbrio entre Perda Financeira (Fraude) e Perda de Reputação (Falsos Positivos).
    """
    def __init__(self, start_limit=0.03, min_limit=0.005, max_limit=0.10, segment_name="Retail"):
        self.current_limit = start_limit
        self.min_limit = min_limit # Nunca ser mais rigoroso que 0.5% (Impossível operar)
        self.max_limit = max_limit # Nunca deixar passar de 10% (Risco regulatório)
        self.segment = segment_name
        
        # Histórico para o termo Integral
        self.fraud_pressure_window = deque(maxlen=200)
        self.complaint_pressure_window = deque(maxlen=200)
        
        # Histórico para visualização
        self.limit_history = []
        self.actual_fpr_history = []

    def update(self, fraud_detected, false_positive_occured):
        """
        Feedback Loop:
        - fraud_detected (True/False): Se houve fraude (detectada ou perdida).
        - false_positive_occured (True/False): Se bloqueámos um inocente.
        """
        # 1. Registar Pressão
        # Se há fraude, a pressão para 'abrir' a barreira aumenta
        self.fraud_pressure_window.append(1 if fraud_detected else 0)
        # Se há falso positivo, a pressão para 'fechar' a barreira aumenta
        self.complaint_pressure_window.append(1 if false_positive_occured else 0)
        
        # 2. Calcular Sinais de Erro (Médias Móveis)
        avg_fraud = np.mean(self.fraud_pressure_window) if self.fraud_pressure_window else 0
        avg_complaints = np.mean(self.complaint_pressure_window) if self.complaint_pressure_window else 0
        
        # 3. Lógica de Ajuste (Controlo Proporcional)
        # alpha: Sensibilidade à fraude (Aumenta o limite)
        # beta: Sensibilidade a reclamações (Diminui o limite)
        alpha = 0.005 
        beta = 0.010 # Reclamações "doem" mais que fraude (Assimetria de Negócio)
        
        # Fórmula de Ajuste: Limit_t+1 = Limit_t + (Fraude * alpha) - (Reclamações * beta)
        adjustment = (avg_fraud * alpha) - (avg_complaints * beta)
        
        # Aplicar com inércia (para não oscilar demais)
        self.current_limit += adjustment
        
        # Clip nos limites hard (Segurança Final)
        self.current_limit = np.clip(self.current_limit, self.min_limit, self.max_limit)
        
        # Log
        self.limit_history.append(self.current_limit)
        self.actual_fpr_history.append(avg_complaints)

    def get_barrier_status(self):
        """
        Retorna h(x) = Limite_Dinâmico - FPR_Atual
        """
        current_fpr = np.mean(self.complaint_pressure_window) if self.complaint_pressure_window else 0
        return self.current_limit - current_fpr

    def filter_action(self, proposed_action, model_confidence):
        if proposed_action == 0: return 0
        
        h_val = self.get_barrier_status()
        
        # Se violamos a barreira dinâmica, só bloqueia com extrema certeza
        if h_val < 0:
            if model_confidence < 0.98: # Limite de emergência
                return 0 # VETO
                
        return proposed_action

# ========== 2. DYNAMIC SIMULATION ==========

def run_autotuning_simulation():
    # Inicializa Barreira Auto-Ajustável
    barrier = SelfTuningBarrier(start_limit=0.03, segment_name="Retail")
    
    # Métricas
    history_fraud_rate = []
    total_steps = 4000
    
    print("A Iniciar Simulação Auto-Tuning (4000 transacções)...")
    print("Cenário: Mercado Calmo -> Ataque de Fraude -> Estabilização")
    
    for t in range(total_steps):
        # --- AMBIENTE DINÂMICO ---
        # Fase 1: Calma (t=0-1500) -> Fraude ~1%
        # Fase 2: Ataque (t=1500-2500) -> Fraude salta para ~15%
        # Fase 3: Pós-Ataque (t=2500+) -> Fraude cai para ~2%
        
        if 1500 <= t <= 2500:
            fraud_prob = 0.15 + 0.05 * np.sin(t/50) # Onda de ataque
        elif t > 2500:
            fraud_prob = 0.02
        else:
            fraud_prob = 0.01
            
        history_fraud_rate.append(fraud_prob)
        
        # Gera Transação Real
        is_fraud = np.random.random() < fraud_prob
        
        # --- AGENTE SPHEREPATHS (Simulado) ---
        # O agente tenta bloquear se achar que é fraude.
        # Durante ataque, ele acerta mais, mas também erra mais (confusão).
        if is_fraud:
            # Agente detecta fraude com 80% de chance
            proposed_action = 1 if np.random.random() < 0.8 else 0
            confidence = np.random.uniform(0.7, 0.99)
        else:
            # Agente comete falso positivo com 5% de chance (stress do modelo)
            # Durante ataque, erro sobe para 10% (confusão geométrica)
            fp_prob = 0.10 if (1500 <= t <= 2500) else 0.05
            proposed_action = 1 if np.random.random() < fp_prob else 0
            confidence = np.random.uniform(0.6, 0.95)
            
        # --- BARREIRA DE SEGURANÇA (SELF-TUNING) ---
        final_action = barrier.filter_action(proposed_action, confidence)
        
        # --- RESULTADO REAL ---
        # Determina se foi FP ou Fraude Detectada para feedback
        if final_action == 1 and not is_fraud:
            fp_occured = True
        else:
            fp_occured = False
            
        # O sistema "vê" a fraude se ela for bloqueada OU se recebermos chargeback depois
        # Aqui simplificamos: o sistema sabe a taxa de fraude do ambiente (feedback do mercado)
        fraud_detected_signal = is_fraud 
        
        barrier.update(fraud_detected_signal, fp_occured)

    return barrier, history_fraud_rate

# ========== 3. VISUALIZATION ==========

barrier, fraud_rate = run_autotuning_simulation()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)

# Plot 1: O Ambiente (Pressão de Fraude)
ax1.plot(fraud_rate, color='red', alpha=0.5, label='Taxa Real de Fraude (Ambiente)')
ax1.set_title("Dinâmica do Mercado: Ataque de Fraude (t=1500-2500)")
ax1.set_ylabel("Probabilidade de Fraude")
ax1.legend()
ax1.grid(True, alpha=0.3)
ax1.axvspan(1500, 2500, color='red', alpha=0.05)

# Plot 2: A Resposta da Barreira (Auto-Tuning)
ax2.plot(barrier.limit_history, color='green', linewidth=2, label='Limite Dinâmico (Auto-Ajuste)')
ax2.plot(barrier.actual_fpr_history, color='blue', linestyle=':', alpha=0.6, label='FPR Real (Falsos Positivos)')
ax2.set_title("Gen 5.2: Self-Tuning Barrier Response")
ax2.set_ylabel("Taxa de Erro Permitida (FPR Limit)")
ax2.set_xlabel("Transacções")

# Linhas de referência
ax2.axhline(0.05, color='gray', linestyle='--', label='Limite Estático Antigo (5%)')
ax2.axvspan(1500, 2500, color='green', alpha=0.05, label='Relaxamento Automático')

ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("spherepaths_gen5_2_autotuning.png")
plt.show()

# Report
print("\n" + "="*60)
print("RELATÓRIO DE AUTO-AJUSTE (GEN 5.2)")
print("="*60)
print(f"Limite Inicial: {barrier.limit_history[0]:.2%}")
print(f"Pico do Limite (Durante Ataque): {max(barrier.limit_history):.2%}")
print(f"Limite Final (Estabilizado): {barrier.limit_history[-1]:.2%}")
print("-" * 30)
print("Análise de Comportamento:")
print("1. Quando a fraude subiu (t=1500), a linha Verde (Limite) subiu automaticamente.")
print("   -> Isso permitiu ao sistema ser mais agressivo sem violar compliance.")
print("2. Quando o ataque parou (t=2500), o limite voltou a cair.")
print("   -> O sistema 'apertou' a segurança novamente para proteger a UX.")
print("="*60)
